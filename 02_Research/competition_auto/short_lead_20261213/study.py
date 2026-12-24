"""Continuous commitment at 10, 20, 50, 100 ms vs full. Same seeds, new 10 ms dynamics."""
from pathlib import Path
import sys,csv,time
from concurrent.futures import ProcessPoolExecutor
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
sys.path.insert(1,str(D/'frozen/occupancy_20261212'))
import micro as dm
import events10 as it
assert Path(dm.__file__).resolve()==D/'micro.py' and it.execute is dm.execute
class Tape(it.Loops):
    latest=None
    def verify(self):
        Tape.latest=self
        return super().verify()
it.Loops=Tape
if not __debug__:raise RuntimeError('Enable checks')
import json,argparse,math,hashlib,bisect
np=dm.np
def run(seed,p,t,h):
    r=it.corrected(p,seed,'H',turn=t,horizon=h,workdir=D/'runs')
    assert not any(r[k] for k in ['collisions','teleports'])
    assert len(r['stages'])==19 and len(r['individual'])==r['n']
    assert abs(sum(r['individual'].values())-r['delay'])<1e-6
    ev=[sorted((a,int(v[1:])) for d in dr for v,(a,b) in Tape.latest.seen[d].items()) for dr in ['ns','ew']]
    r['ev']=ev
    return r
def onset(ev):
    for c in range(1,20):
        end=30*c
        cand=[]
        for ax,events in enumerate(ev):
            i=bisect.bisect_right(events,(end-1,math.inf))
            if i<len(events) and events[i][0]<=end and (i==0 or events[i-1][0]<=end-6):
                a,v=events[i];cand.append((a,ax,v))
        if cand:
            a,ax,v=min(cand)
            yield c,v,ax,round(1000*(end-a),7)

hs=(0,10,20,50,100,500)
arms=hs[:-1]
def task(key):
    seed,p,t=key
    pack={};actual=[];a_log=[];vehicles=[];id_map=[]
    for idx,h in enumerate(arms):
        # Exact trajectory reuse. Only reuse a prior trajectory if the new
        # policy would select the same signal on ALL 19 of its states.
        src=next((k for k,rr in pack.items() if all(s[8+idx]==s[14] for s in rr['stages'])),None)
        if src is None:
            r=run(seed,p,t,h)
            pack[h]=r;src=h
            a_log.extend([[*key,h,*s] for s in r['stages']])
        r=pack[src];id_map.append(r)
        if not h:
            first=list(onset(r['ev']))
            assert len({v for _,v,_,_ in first})==len(first)
        assert all(row[8+idx]==row[14] for row in r['stages'])
        assert r['route_sha']==pack[0]['route_sha'] and r['n']==pack[0]['n']
        actual.append([*key,h,src,*[r[k] for k in ('n','delay','stopped','insertion','finished600','warnings','collisions','teleports','route_sha','obs_sha','plans')]])
    for c,v,axis,lead in first:vehicles.append([*key,c,v,axis,lead,*[r['individual'][v] for r in id_map]])
    return actual,a_log,vehicles,[[*key,src,msg] for src,r in pack.items() for msg in r['braking']]
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',default='final10')
    ap.add_argument('--workers',default=5,type=int)
    args=ap.parse_args();assert 1<=args.workers<=6
    (D/'runs').mkdir(exist_ok=True)
    dest=D/args.out;dest.mkdir(exist_ok=False)
    seeds=json.loads((D/'design50.json').read_bytes())['seed']
    assert len(set(seeds))==48
    tasks=[(s,p,t) for s in seeds for p in dm.P for t in (0,1)]
    start=time.time()
    m=dict(seed=seeds,rollout=arms,shadow=hs,step_ms=10,primary=[100,10],comparator=[100,50,20,10,0],sim=dm.sim.getVersion(),numpy=np.__version__,python=sys.version,start=start,sources={f:dm.sha(D/f) for f in ('micro.py','events10.py','study.py')})
    (dest/'design.json').write_text(json.dumps(m,indent=2))
    count=0
    with (dest/'runs.csv').open('x',newline='') as f,(dest/'actions.csv').open('x',newline='') as g,(dest/'targets.csv').open('x',newline='') as j,(dest/'braking.csv').open('x',newline='') as bfile,ProcessPoolExecutor(max_workers=args.workers) as pool:
        wr=[csv.writer(x,lineterminator='\n') for x in (f,g,j,bfile)]
        for w,head in zip(wr,['seed profile turn h source n delay stopped insertion finished600 warnings collisions teleports route_sha obs_sha plans','seed profile turn h cycle n00 n01 n10 n11 bits mask spec y0 y10 y20 y50 y100 y500 selected x0 x1 x2 x3 x4 x5 x6 x7 premask','seed profile turn cycle v axis lead_ms w0 w10 w20 w50 w100','seed profile turn source message']):
            w.writerow(head.split())
        for i,b in enumerate(pool.map(task,tasks),1):
            for w,rows in zip(wr,b):w.writerows(rows)
            count+=len(b[1])//19
            if i%32==0 or i==1:
                for ff in (f,g,j,bfile):ff.flush()
                print(i,count,round(time.time()-start,1),flush=True)
    m.update(end=time.time(),simulations=count,sha={p.name:dm.sha(p) for p in dest.glob('*.csv')})
    (dest/'done.json').write_text(json.dumps(m,indent=2))
    print("FULL_PASS")



