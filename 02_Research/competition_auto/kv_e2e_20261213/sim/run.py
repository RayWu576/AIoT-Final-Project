"""Run mixed-language XSim. CPU VHDL wrapper supplied by Vivado IP generation."""
from pathlib import Path
import argparse,sys,subprocess as sp,os,shutil
s=Path(__file__).resolve().parent
d=s.parent
ap=argparse.ArgumentParser()
ap.add_argument('work',type=Path)
ap.add_argument('--long',action='store_true')
ap.add_argument("cpu_vhd",type=Path)
ap.add_argument("--amd",type=Path,default=Path("C:/AMDDesignTools/2025.2"))
opt=ap.parse_args()
w=opt.work.resolve();w.mkdir(exist_ok=False,parents=True)
amd=opt.amd
cc=amd/'tps/mingw/10.0.0/win64.o/nt/bin/gcc.exe'
overlay=w/'local_cc';(overlay/'data').mkdir(parents=True)
shim=overlay/'tps/mingw/6.2.0/win64.o/nt/bin/gcc.exe'
shim.parent.mkdir(parents=True)
for p in (s/'shim.c',s/'tb.sv',d/'rtl/measure.sv',d/'rtl/engine.sv',opt.cpu_vhd,d/'firmware/firmware.mem',d/'data/cases.mem'):shutil.copyfile(p,w/p.name)
if not opt.long:
    tb=w/'tb.sv'
    tb.write_text(tb.read_text().replace('PILOT(3)','PILOT(2)').replace('e2140009','e2140006').replace('j<3','j<2').replace('trials=9','trials=6'),encoding='ascii')
env=dict(os.environ,TMP=str(w),TEMP=str(w),XILINX_LOCAL_USER_DATA=str(w),APPDATA=str(w),LOCALAPPDATA=str(w))
def run(exe,*args,**kw):
    binary=cc if exe=='gcc' else amd/'Vivado/bin'/(exe+'.bat')
    with (w/(exe+'_stdout.log')).open('wb') as f:
        p=sp.run([binary,*args],env={**env,**kw},cwd=w,stdout=f,stderr=sp.STDOUT,timeout=3600 if opt.long else 150)
    txt=(w/(exe+'_stdout.log')).read_text(errors='replace')
    print(exe,txt[-1600:],flush=True)
    assert p.returncode==0 and 'ERROR:' not in txt and 'Fatal:' not in txt
    return txt
run('gcc','-O2','shim.c','-o',shim)
run('xvhdl','cpu.vhd')
run('xvlog','--sv','measure.sv','engine.sv','tb.sv')
run('xelab','tb','-s','e2e_model','-timescale','1ns/1ps','-override_timeunit','-mt','off','-v','2',XILINX_PATH=str(overlay),TA_LOCAL_GCC=str(cc))
assert ('CPU_SIM_PASS trials=9' if opt.long else 'CPU_SIM_PASS trials=6') in run('xsim','e2e_model','-runall')


