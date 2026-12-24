"""Instrument the frozen run to expose the partial bit masks at the true 10 ms ticks.
No clock or policy changes. verify.py compares each active trajectory and every row."""
import sys
from pathlib import Path
EXP=Path(__file__).resolve().parent
sys.path.insert(0,str(EXP.parent/'short_lead_20261213'))
import study
from study import *
study.D=EXP
from pathlib import Path
# Record additional passive snapshots with no change to the active policy.
s=(D/'micro.py').read_text(encoding='utf-8-sig')
assert s.count('stages.append(row)')==1
s=s.replace('stages.append(row)','stages.append(row+[v for hh,c,m in reversed(candidates) for v in (c,m)])')
assert s.count('leads=(0,10,20,50,100,500)')==1
assert s.count('tick in (49,89,94,97,98)')==1
s=s.replace('leads=(0,10,20,50,100,500)','leads=(0,10,20,50,100,250,280,300,500)')
s=s.replace('tick in (49,89,94,97,98)','tick in (49,69,71,74,89,94,97,98)')
exec(compile(s,str(D/'micro.py'),'exec'),dm.__dict__)
it.execute=dm.execute
def job(args):
    r=run(*args,0)
    return [[*args,0,*r1] for r1 in r['stages']], [*args,r['route_sha'],r['obs_sha'],r['plans'],r['delay']]
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--workers',type=int,default=5)
    ap.add_argument('--out',default="control")
    aa=ap.parse_args();assert 1<=aa.workers<=6
    (EXP/'runs').mkdir(exist_ok=True)
    des=EXP/aa.out;des.mkdir(exist_ok=False)
    seeds=json.loads((D/'design50.json').read_bytes())['seed']
    tasks=[(s,p,t) for s in seeds for p in dm.P for t in (0,1)]
    start=time.time()
    with (des/'inputs.csv').open('x',newline='') as f,(des/'proof.csv').open('x',newline='') as g,ProcessPoolExecutor(max_workers=aa.workers) as pool:
        w=csv.writer(f,lineterminator='\n');q=csv.writer(g,lineterminator='\n')
        w.writerow('seed profile turn h cycle n00 n01 n10 n11 bits mask spec y0 y10 y20 y50 y100 y250 y280 y300 y500 selected x0 x1 x2 x3 x4 x5 x6 x7 premask b10 m10 b20 m20 b50 m50 b100 m100 b250 m250 b280 m280 b300 m300 b500 m500'.split())
        q.writerow('seed profile turn route_sha obs_sha plans delay'.split())
        for i,(r,e) in enumerate(pool.map(job,tasks),1):
            w.writerows(r);q.writerow(e)
            if i%48==0 or i==1:
                print(i,time.time()-start,flush=True);f.flush();g.flush()
    assert i==384

