"""Replay measured preparation times in a standalone selector. Board access is not used."""
import argparse,csv,os,shutil,subprocess as sp
from pathlib import Path
D=Path(__file__).resolve().parent
P=D.parents[1]/'kv_e2e_20261213'
LEADS=[1000,500,300,288,287,280,278,277,275,250,100]
FREQ=48249884.87421182
IDS=[12,16,8,14,10,13,11,15,9]
def read(f):
    with f.open(encoding='utf-8-sig') as stream:return list(csv.DictReader(stream))
def words(base):
    order=read(base/'data/order.csv')
    inputs=read(base/'data/inputs.csv')
    timing=[r for r in read(base/'board/trials.csv') if r['method']=='four']
    assert len(timing)==256 and round(.01*FREQ)==482499
    for lead in LEADS:
        due=round(lead*FREQ/1000)
        for slot,t in enumerate(timing):
            idx=int(order[slot]['source_row'])
            assert int(t['slot'])==slot and int(t['source_row'])==idx
            r=inputs[idx]
            assert 0<=int(r['b10'])<4 and 0<=int(r['m10'])<4
            obs=int(r['b10'])|int(r['m10'])<<2
            assert (int(r['premask'])&int(r['m10']))==int(r['premask'])
            word=0 if int(r['premask']) else sum(IDS.index(int(r[k]))<<(4*j) for j,k in enumerate(['n00','n01','n10','n11']))
            y=IDS.index(int(r['y10']))
            assert int(t['plan_id'])==y and int(t['post_ticks'])==1
            pre=int(t['pre_ticks'])
            yield f'00{lead:04x}{slot:04x}{pre:08x}{due:08x}{word:04x}{obs:01x}{y:01x}'
def validate(w):
    rows=read(w/'rtl_events.csv');sums=read(w/'rtl_summary.csv')
    assert len(rows)==len(LEADS)*256 and len(sums)==len(LEADS)
    vectors=(w/'events.mem').read_text().splitlines()
    assert len(vectors)==len(rows)
    for j,h in enumerate(LEADS):
        fail=miss=catch=0
        for i in range(256):
            z=j*256+i; v=vectors[z];a=int(v[10:18],16);d=round(FREQ*h/1000)
            assert len(v)==32 and v[:10]==f'00{h:04x}{i:04x}' and int(v[18:26],16)==d
            e=d-round(.01*FREQ)
            obs=int(v[-2],16)
            selected=(None,2,1,0)[obs>>2] if obs>>2 else (int(v[26:30],16)>>(4*(obs&3)))&15
            assert selected==int(v[-1],16)
            done=max(a,e)+1
            assert tuple(map(int,rows[z].values()))==(h,i,a,e,d,done,int(v[-1],16),int(done<=d))
            fail+=a>e;miss+=done>d;catch+=a>e and done<=d
        assert tuple(map(int,sums[j].values()))==(h,256,fail,catch,miss)
    log=(w/'xsim_stdout.log').read_text(errors='replace')
    assert 'SELECTOR_PASS traces=2816' in log and 'DIRECTED_PASS' in log and '$finish called' in log
    print('Independent timing and plan checks passed.')
def main():
    if not __debug__:raise RuntimeError('Use Python without -O')
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,default=P)
    p.add_argument('--work',type=Path)
    p.add_argument('--amd',type=Path,default=Path('C:/AMDDesignTools/2025.2'))
    p.add_argument('--export',type=Path)
    p.add_argument('--verify',type=Path)
    opt=p.parse_args()
    if opt.verify:
        validate(opt.verify)
        if opt.input.is_dir():assert list(words(opt.input))==(opt.verify/'events.mem').read_text().splitlines()
        return
    if not opt.work:p.error('Specify --work for a new simulation, or --verify for existing output.')
    w=opt.work.resolve();w.mkdir(exist_ok=False,parents=True)
    amd=opt.amd;windows=os.name=='nt'
    if opt.input.is_dir():
        (w/'events.mem').write_text('\n'.join(words(opt.input))+'\n',encoding='ascii')
    else:shutil.copyfile(D/'evidence/events.mem',w/'events.mem')
    names=['shim.c','tb.sv','elastic_selector.sv']
    for f in names:shutil.copyfile(D/f,w/f)
    env=dict(os.environ,TMP=str(w),TEMP=str(w),XILINX_LOCAL_USER_DATA=str(w))
    cc=amd/'tps/mingw/10.0.0/win64.o/nt/bin/gcc.exe'
    def run(exe,*args,**kw):
        binary=cc if exe=='gcc' else amd/'Vivado/bin'/(exe+'.bat' if windows else exe)
        dest=w/(exe+'_stdout.log')
        with dest.open('wb') as f:
            p=sp.run([binary,*args],env={**env,**kw},cwd=w,stdout=f,stderr=sp.STDOUT,timeout=150)
        txt=dest.read_text(errors='replace')
        if p.returncode or 'ERROR:' in txt or 'Fatal:' in txt:raise RuntimeError(txt[-2200:])
        if exe=='xsim':print(txt[-1100:])
    extra={}
    if windows:
        overlay=w/'local_cc';(overlay/'data').mkdir(parents=True)
        shim=overlay/'tps/mingw/6.2.0/win64.o/nt/bin/gcc.exe'
        shim.parent.mkdir(parents=True)
        run('gcc','-O2','shim.c','-o',shim)
        extra=dict(XILINX_PATH=str(overlay),TA_LOCAL_GCC=str(cc))
    run('xvlog','--sv','elastic_selector.sv','tb.sv')
    run('xelab','tb','-s','sweep','-timescale','1ns/1ps','-override_timeunit','-mt','off','-v','2',**extra)
    run('xsim','sweep','-runall')
    validate(w)
    if opt.export:
        opt.export.mkdir(exist_ok=False,parents=True)
        for name in ['events.mem','rtl_summary.csv','rtl_events.csv','xsim_stdout.log']:shutil.copyfile(w/name,opt.export/name)
if __name__=='__main__':main()
