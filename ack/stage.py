#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Stage signed kernel modules and the MediaTek DTB table for Android."""
import os, struct, subprocess, tempfile
from pathlib import Path

board = Path(__file__).resolve().parent
los = board.parents[3]
root = los.parents[1]
kernel = root/'kernel_ossi_mainline'
strip = kernel/'prebuilts/clang/host/linux-x86/clang-r614150/bin/llvm-strip'
def run(*args, **kw):
    subprocess.run(args,check=True,**kw)

def out(*args):
    return subprocess.check_output(args,text=True).strip()

def require(cond,msg):
    if not cond:
        raise SystemExit(msg)

def symbols(path,flag):
    p=subprocess.run(['modprobe',flag,path],capture_output=True,text=True)
    if p.returncode and not (flag=='--show-exports' and 'No data available' in p.stderr):
        raise SystemExit(p.stderr)
    for line in p.stdout.splitlines():
        crc,sym=line.split()
        yield sym,int(crc,16)

def modules(obj,work,gpu):
    abi={}
    for line in (obj/'Module.symvers').read_text().splitlines():
        crc,sym,provider,*_=line.split()
        if provider=='vmlinux':
            abi[sym]=int(crc,16)
    listed=[]
    signer=out('openssl','x509','-inform','DER','-in',obj/'certs/signing_key.x509',
               '-serial','-noout').split('=')[1].lstrip('0')
    release=(obj/'include/config/kernel.release').read_text().strip()
    for row in (board/'modules.list').read_text().splitlines():
        name,path=row.split()
        if gpu=='mali' and name in ('gpu-sched.ko','panfrost.ko'):
            continue
        if path=='kbase':
            if gpu!='mali':
                continue
            path='ossi-kbase/midgard/mali_kbase.ko'
        ko=work/name
        require(not ko.exists(),f'{name}: duplicate module')
        run(strip,'--strip-debug','-o',ko,obj/path)
        run(obj/'scripts/sign-file','sha256',obj/'certs/signing_key.pem',
            obj/'certs/signing_key.x509',ko)
        sig=out('modinfo','-F','sig_key',ko).replace(':','').lstrip('0')
        require(sig==signer, f'{name}: unexpected signing key {sig}')
        require(out('modinfo','-F','vermagic',ko)==release+
                ' SMP preempt mod_unload modversions aarch64',f'{name}: vermagic')
        for sym,crc in symbols(ko,'--show-exports'):
            require(sym not in abi,f'{name}: duplicate {sym}')
            abi[sym]=crc
        listed.append(ko)
    total=0
    for ko in listed:
        for sym,crc in symbols(ko,'--show-modversions'):
            require(abi.get(sym)==crc,f'{ko.name}: unresolved {sym} or CRC mismatch')
            total+=1
    print(f'{gpu}: {len(listed)} signed modules, {total} imports checked')
    return listed


if __name__ == '__main__':
    import sys
    gpu, dest, dtb = sys.argv[1:]
    obj = Path(os.environ['OSSI_ACK_OBJECTS'])
    work = Path(dest)
    work.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        for ko in modules(obj,Path(tmp),gpu):
            ko.replace(work/ko.name)
    dtc=obj/'scripts/dtc/dtc'
    src=board/'board/mt6893-ossi.dts'
    dt=work/'base.dtb'
    run(dtc,'-q','-I','dts','-O','dtb','-o',dt,src)
    # MediaTek uses one entry with no id, revision or custom fields.
    data=dt.read_bytes()
    header=struct.pack('>16I',0xd7b7ab1e,64+len(data),32,32,1,32,2048,0,
                       len(data),64,0,0,0,0,0,0)
    Path(dtb).write_bytes(header+data)
