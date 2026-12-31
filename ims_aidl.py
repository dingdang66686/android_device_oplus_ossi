#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Rebuild the unsigned OSSI IMS interface jar from a stock framework, offline."""
from hashlib import sha1, sha256
from io import BytesIO
from pathlib import Path
from struct import pack_into, unpack_from
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from zlib import adler32
import subprocess

FRAMEWORK = 'system/framework/oplus-framework.jar'
MEMBER = 'SYSTEM/framework/oplus-ims-aidl.jar'
STOCK = 'b355650d68a71ea87ec66057dd2fee7620e7134cf46f5097917afe86b7bc96d2'
R8 = '49a6139b96a272482570cb8f32685cc89c27f2457e5d0ec9f447689e52ec9779'
MERGED = '7d822c50a1a74a38138d7eb356277d47909a3d0707dc16914efb8b2eafe085fa'
DEX = '3174fb7d7dc2c4ef2ae4574127210fc321fb6d5ba136588fb9572a36a0c3dd7e'
TARGET = '1f8718e7b63b204ae9dca6fa4f540a48dd9b4b25663c751f21fbbc2dc29b25c2'
AIDL = ['android/telephony/ims/aidl/IImsRil' + suffix for suffix in ('', 'Ind')]
CLASSES = AIDL + [name + part for name in AIDL for part in ('$Default', '$Stub$Proxy', '$Stub')]


def checked(data, digest):
    if sha256(data).hexdigest() != digest:
        raise ValueError('Unexpected input or tool output, expected SHA-256 ' + digest)
    return data


def canonical_dex(data):
    """Restore first-use order of annotation items in the pinned D8 output."""
    checked(data, MERGED)
    # DEX map entries are type, unused, count, offset.
    map_off, = unpack_from('<I', data, 52)
    count, = unpack_from('<I', data, map_off)
    sections = {}
    for i in range(count):
        kind, n, pos = unpack_from('<H2xII', data, map_off + 4 + 12*i)
        sections[kind] = n, pos
    count, pos = sections[0x1003]  # annotation_set_item
    refs = {}
    for _ in range(count):
        size, = unpack_from('<I', data, pos)
        pos += 4
        for _ in range(size):
            refs[pos], = unpack_from('<I', data, pos)
            pos += 4
    items, start = sections[0x2004]  # annotation_item
    end = sections[0x2000][1]  # class_data_item follows without padding
    order = list(dict.fromkeys(refs.values()))
    start_offsets = sorted(order)
    if len(order) != items or min(order) != start or max(order) >= end:
        raise ValueError('Unexpected DEX annotation layout')
    limits = dict(zip(start_offsets, start_offsets[1:] + [end]))
    result = bytearray(data)
    remap = {}
    pos = start
    for offset in order:
        remap[offset] = pos
        chunk = data[offset:limits[offset]]
        result[pos:pos+len(chunk)] = chunk
        pos += len(chunk)
    for loc, offset in refs.items():
        pack_into('<I', result, loc, remap[offset])
    # Standard content digest and file checksum of the new, unsigned DEX.
    result[12:32] = sha1(result[32:], usedforsecurity=False).digest()
    pack_into('<I', result, 8, adler32(result[12:]))
    return checked(bytes(result), DEX)


def rebuild(stock, r8, workdir=None):
    checked(stock, STOCK)
    checked(r8.read_bytes(), R8)
    with TemporaryDirectory(dir=workdir) as tmp:
        work = Path(tmp)
        (work/'oplus-framework.jar').write_bytes(stock)
        cmd = ['java', '-XX:ActiveProcessorCount=1', '-Xmx160m', '-XX:-UsePerfData',
               '-Dcom.android.tools.r8.startup.layout=false', '-cp', r8.resolve(),
               'com.android.tools.r8.D8', '--debug', '--min-api', '33', '--no-desugaring']
        subprocess.run([*cmd, '--file-per-class', '--output', 'split.zip', 'oplus-framework.jar'],
                       cwd=work, check=True, timeout=180)
        parts = []
        with ZipFile(work/'split.zip') as z:
            for name in CLASSES:
                path = work/(name.split('/')[-1] + '.dex')
                path.write_bytes(z.read(name + '.dex'))
                parts.append(path)
        (work/'classes.txt').write_text(''.join('L' + x + ';\n' for x in CLASSES), encoding='ascii')
        subprocess.run([*cmd, '--startup-profile', 'classes.txt', '--output', 'merged.zip', *parts],
                       cwd=work, check=True, timeout=60)
        with ZipFile(work/'merged.zip') as z:
            data = canonical_dex(z.read('classes.dex'))
    return checked(pack_dex(data), TARGET)


def pack_dex(data):
    """Match the historical unsigned build input for both supported sources."""
    jar = BytesIO()
    with ZipFile(jar, 'w') as z:
        info = ZipInfo('classes.dex', (2026, 10, 6, 1, 0, 12))
        info.external_attr = 0o100644 << 16
        info.create_system = 3
        z.writestr(info, data, compress_type=ZIP_DEFLATED)
    return jar.getvalue()
