#!/usr/bin/env python3
# Post-processor for vendor/oplus/ossi/Android.bp
#
# 1) Duplicate module names arise because aospdtgen lists the same basename from
#    multiple partitions (vendor/odm/system[_ext]) and symlink+target paths. We
#    keep the vendor (then odm) occurrence with the plain name and rename the
#    rest, adding `stem` so the installed filename stays identical, and register
#    the renamed modules in PRODUCT_PACKAGES.
# 2) Cross-image `shared_libs`/`static_libs` between prebuilt blobs cause Soong
#    variant-resolution failures (e.g. a system prebuilt depending on a
#    vendor-only prebuilt). These prebuilts are already linked, so the build-time
#    dependency lists are dropped; runtime deps are still installed through
#    PRODUCT_PACKAGES.
import re, os
from collections import defaultdict

ROOT = os.path.dirname(os.path.abspath(__file__))
BP = os.path.normpath(os.path.join(ROOT, "..", "..", "..", "vendor", "oplus", "ossi", "Android.bp"))
MK = os.path.normpath(os.path.join(ROOT, "..", "..", "..", "vendor", "oplus", "ossi", "ossi-vendor.mk"))

lines = open(BP).read().split("\n")
starts = [i for i, l in enumerate(lines) if re.match(r"^\w[\w.]* \{$", l)]
blocks = []
for si, st in enumerate(starts):
    en = starts[si + 1] if si + 1 < len(starts) else len(lines)
    blocks.append((st, en))

def name_of(s, e):
    for l in lines[s:e]:
        m = re.match(r'^    name: "([^"]+)"', l)
        if m:
            return m.group(1)
    return None

def info(s, e):
    body = "\n".join(lines[s:e])
    nm = name_of(s, e)
    srcm = re.search(r'"proprietary/([^/"]+)/', body)
    part = srcm.group(1) if srcm else ""
    ripm = re.search(r'relative_install_path: "([^"]+)"', body)
    rip = ripm.group(1) if ripm else ""
    return nm, part, rip

names = [info(s, e)[0] for s, e in blocks]
by = defaultdict(list)
for i, nm in enumerate(names):
    by[nm].append(i)
used = set(names)
changes = {}
extra = []
for nm, idxs in by.items():
    if len(idxs) < 2:
        continue
    parts = [info(blocks[i][0], blocks[i][1])[1] for i in idxs]
    keep = idxs[0]
    for pref in ("vendor", "odm"):
        if pref in parts:
            keep = idxs[parts.index(pref)]
            break
    for i in idxs:
        if i == keep:
            continue
        _, part, rip = info(blocks[i][0], blocks[i][1])
        tag = rip.replace("/", "_") if rip else part
        if not tag:
            tag = "dup"
        tag = re.sub(r"[^A-Za-z0-9_@.-]", "_", tag)
        new = nm + "_" + tag
        while new in used:
            new += "_x"
        used.add(new)
        changes[i] = (new, nm)
        extra.append(new)

for i in sorted(changes.keys(), reverse=True):
    s, e = blocks[i]
    new, old = changes[i]
    ni = None
    for j in range(s, e):
        if re.match(r'^    name: "', lines[j]):
            ni = j
            break
    lines[ni] = '    name: "%s",' % new
    body = "\n".join(lines[s:e])
    if not re.search(r"^    stem:", body, re.M):
        lines.insert(ni + 1, '    stem: "%s",' % old)

txt = "\n".join(lines)
before = txt.count("shared_libs:") + txt.count("static_libs:")
txt = re.sub(r"\n[ \t]*(shared_libs|static_libs): \[[^\]]*?\]", "", txt, flags=re.S)
txt = txt.replace(",,", ",")
txt = re.sub(r",(\s*\})", r"\1", txt)
txt = re.sub(r"(?m)^[ \t]*check_elf_files: [^\n]*\n", "", txt)
txt = re.sub(r"(?m)^(cc_prebuilt_(?:binary|library_shared) \{\n)", r"\1    check_elf_files: false,\n", txt)
after = txt.count("shared_libs:") + txt.count("static_libs:")
open(BP, "w").write(txt)
print("renamed modules:", len(changes))
print("dep-lists removed:", before - after)

if extra:
    mk = open(MK).read().rstrip("\n")
    add = "\n\nPRODUCT_PACKAGES += \\\n" + " \\\n".join("    " + x for x in extra) + "\n"
    open(MK, "w").write(mk + add)
    print("added to PRODUCT_PACKAGES:", len(extra))
