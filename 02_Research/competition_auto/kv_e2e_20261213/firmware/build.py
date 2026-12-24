"""Build the 128 KiB little-endian local memory image using classic MicroBlaze GCC."""
from pathlib import Path
import argparse,os,subprocess as sp,hashlib,json,sys,struct,shutil,tempfile
D=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument('--bin',type=Path,default=Path('C:/AMDDesignTools/2025.2/gnu/microblaze/nt/bin') if os.name=='nt' else None)
p.add_argument('--verify',action='store_true')
a=p.parse_args()
if a.bin:os.environ['PATH']=str(a.bin.resolve())+os.pathsep+os.environ['PATH']
src=['crt.S','client.c','steps.c','src/kernel.c','src/ref/occ.c','src/ref/prepare.c']
flags=['-mcpu=v11.0','-mlittle-endian','-mxl-barrel-shift','-mno-xl-soft-mul','-mxl-soft-div','-msoft-float','-G0','-O2','-std=c11','-ffreestanding','-fno-builtin','-ffunction-sections','-fdata-sections','-ffp-contract=off','-fno-fast-math','-fno-lto','-Wall','-Wextra','-Werror','-DFINE_LOCAL_RADIUS2','-DUSE_PROOF=1','-Isrc/ref','-Isrc/ref/model','-nostdlib','-Wl,--gc-sections','-Tram.ld']
digest=lambda data:hashlib.sha256(data).hexdigest()
def run(tool,*args):
    exe=shutil.which('mb-'+tool)
    if not exe:raise RuntimeError('Cannot locate mb-'+tool)
    if a.bin and os.name=='nt' and tool!='gcc':
        native=a.bin.resolve().parent/'x86_64-oesdk-mingw32/usr/bin/microblaze-xilinx-elf'/('microblaze-xilinx-elf-'+tool+'.exe')
        if native.is_file(): exe=native
    return sp.check_output([exe,*args],cwd=D)
with tempfile.TemporaryDirectory(dir=D) as tmp:
    os.environ.update(TEMP=tmp,TMP=tmp,TMPDIR=tmp)
    elf=Path(tmp)/'firmware.elf'
    raw=Path(tmp)/'firmware.bin'
    run('gcc',*flags,*src,'-lgcc','-o',elf)
    summary=run('size',elf).decode().splitlines()
    print(*summary,sep='\n')
    run('objcopy','-O','binary',elf,raw)
    binary=raw.read_bytes()
    if not 0<len(binary)<=0x1c000:raise ValueError(len(binary))
    if run('nm','-u',elf).strip():raise ValueError('Undefined symbols')
    h=run('readelf','-h',elf).decode()
    if 'little endian' not in h or 'Entry point address:               0x0' not in h:raise ValueError(h)
    words=struct.unpack('<32768I',binary.ljust(131072,b'\0'))
    payload=''.join('%08x\n'%w for w in words).encode('ascii')
    dump=run('objdump','-d',elf).replace(str(elf).encode(),b'firmware.elf')
    info=dict(cc=run('gcc','--version').decode().splitlines()[0],flags=flags,
          source={str(f.relative_to(D).as_posix()):digest(f.read_bytes()) for f in [*(D/i for i in src),*(D/'src').rglob('*.h'),D/'ram.ld',D/'build.py']},
          image=digest(payload),raw_bytes=len(binary),size=summary[-1].split()[:5])
    if a.verify:
        if (D/'firmware.mem').read_bytes()!=payload:raise ValueError('Firmware changed')
    else:
        (D/'firmware.mem').write_bytes(payload)
        (D/'firmware.elf').write_bytes(elf.read_bytes())
        (D/'firmware.lst').write_bytes(dump)
        (D/'firmware.json').write_text(json.dumps(info,indent=2)+'\n')
    print('PASS firmware.mem',info['image'])

