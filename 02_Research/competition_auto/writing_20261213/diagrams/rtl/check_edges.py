"""Verify every reported clock edge against the figure parameters and RTL traces.
With --work, execute a fresh two-vector XSim run in a new directory before verification.
"""
from pathlib import Path
import csv,hashlib,subprocess as sp,sys,os,argparse,shutil,json
D=Path(__file__).resolve().parent
def check(path):
    assert hashlib.sha256((D/'elastic_selector.sv').read_bytes()).hexdigest()=='ed41a644096e89d365568c82fc97b3b51bb45c2a05a6e66a0bfc4a36efa9d6fe'
    examples=json.loads((D.parent/'parameters.json').read_text(encoding='utf-8-sig'))['directed']
    with path.open() as fp:rows=list(csv.DictReader(fp))
    assert len(rows)==26
    for i,row in enumerate(rows):
        ex=examples[i//13];v={k:int(x) for k,x in row.items()};t=i%13
        S,P,deadline=ex['S'],ex['P'],ex['D'];R=max(P,S)+1
        assert v['tick']==t and v['trial']==ex['trial']
        assert v['sample_valid']==(t==S) and v['table_valid']==(t==P)
        assert v['have_sample']==(t>=S) and v['have_table']==(t>=P)
        assert v['complete']==(t>=max(P,S)) and v['busy']==(t<R)
        assert v['result_valid']==(t==R) and v['eligible']==(t==R and R<=deadline)
        assert v['deadline_miss']==(t==deadline and R>deadline)
        assert v['result_tick']==(R if t>=R else 0)
        assert v['result_plan']==(ex['id'] if t>=R else 0)
    print('Edge verification passed for 2 trials, 26 complete clock edges.')
def simulate(w,amd):
    w.mkdir(exist_ok=False,parents=True)
    for f in ['shim.c','elastic_selector.sv','tb_edges.sv']:shutil.copyfile(D/f,w/f)
    env=dict(os.environ,TMP=str(w),TEMP=str(w),XILINX_LOCAL_USER_DATA=str(w))
    windows=os.name=='nt'
    cc=amd/'tps/mingw/10.0.0/win64.o/nt/bin/gcc.exe'
    def run(exe,*args,**kw):
        binary=cc if exe=='gcc' else amd/'Vivado/bin'/(exe+'.bat' if windows else exe)
        dest=w/(exe+'_stdout.log')
        with dest.open('wb') as f:
            p=sp.run([binary,*args],env={**env,**kw},cwd=w,stdout=f,stderr=sp.STDOUT,timeout=150)
        txt=dest.read_text(errors='replace')
        if p.returncode or 'ERROR:' in txt or 'Fatal:' in txt:raise RuntimeError(txt[-1900:])
        if exe=='xsim':
            print(txt[-580:])
            assert 'EDGE_TRACE_PASS n=26 trials=2' in txt
    extra={}
    if windows:
        overlay=w/'local_cc';(overlay/'data').mkdir(parents=True)
        shim=overlay/'tps/mingw/6.2.0/win64.o/nt/bin/gcc.exe'
        shim.parent.mkdir(parents=True)
        run('gcc','-O2','shim.c','-o',shim)
        extra=dict(XILINX_PATH=str(overlay),TA_LOCAL_GCC=str(cc))
    run('xvlog','--sv','elastic_selector.sv','tb_edges.sv')
    run('xelab','tb_edges','-s','edge_cases','-timescale','1ns/1ps','-override_timeunit','-mt','off','-v','2',**extra)
    run('xsim','edge_cases','-runall')
    return w/'edge_trace.csv'
if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work',type=Path)
    parser.add_argument('--amd',type=Path,default=Path('C:/AMDDesignTools/2025.2'))
    args=parser.parse_args()
    check(simulate(args.work.resolve(),args.amd) if args.work else D/'edge_trace.csv')

