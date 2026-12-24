"""Paired closed-loop 300 and 10 ms. Reuse the full-reference path only when all 19 choices agree."""
import controls as co
import argparse,csv,time
from concurrent.futures import ProcessPoolExecutor
from collections import defaultdict
D=co.EXP
def read(path):
    with (D/path).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def tag(r):return (int(r['seed']),r['profile'],int(r['turn']))
def active(task):
    key,h,vids=task
    r=co.run(*key,h)
    pick=9+[10,20,50,100,250,280,300,500].index(h)
    assert all(a[pick]==a[17] for a in r['stages'])
    assert list(map(int,r['plans'].split()[1:]))==[a[pick] for a in r['stages']]
    return [*key,h,h,*[r[k] for k in ('n','delay','stopped','insertion','finished600','warnings','collisions','teleports','route_sha','obs_sha','plans')]],{v:r['individual'][v] for v in vids},r['braking'],r['stages']
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--workers',type=int,default=5);parser.add_argument('--out',default='closed')
    a=parser.parse_args();assert 1<=a.workers<=6
    out=D/a.out;out.mkdir(exist_ok=False);(D/'runs').mkdir(exist_ok=True)
    orig={tag(r):r for r in read('data/prior_runs.csv') if r['h']=='0'}
    rows=defaultdict(list);targets=defaultdict(dict)
    for r in read('control/inputs.csv'):rows[tag(r)].append(r)
    for r in read('data/prior_targets.csv'):targets[tag(r)][int(r['v'])]=r
    assert len(rows)==len(orig)==384
    tasks=[];t0=time.time()
    with (out/'runs.csv').open('x',newline='') as f,(out/'targets.csv').open('x',newline='') as g,(out/'braking.csv').open('x',newline='') as b,(out/'states.csv').open('x',newline='') as c:
        w,q,z,y=[csv.writer(file,lineterminator='\n') for file in (f,g,b,c)]
        w.writerow(next(iter(orig.values())).keys());q.writerow('seed profile turn h v delay'.split());z.writerow('seed profile turn h warning'.split());y.writerow(rows[next(iter(rows))][0].keys())
        for k,v in rows.items():
            assert len(v)==19
            for h in [10,300]:
                if all(r['y'+str(h)]==r['y0'] for r in v):
                    rec=orig[k].copy();rec['h']=h;w.writerow(rec.values())
                    for vid,r in targets[k].items():q.writerow([*k,h,vid,r['w0']])
                else:tasks.append((k,h,list(targets[k])))
        print('Paired arms',768,'rerun',len(tasks),'path reuse',768-len(tasks),flush=True)
        with ProcessPoolExecutor(max_workers=a.workers) as pool:
            for i,(r,veh,alerts,states) in enumerate(pool.map(active,tasks),1):
                w.writerow(r);q.writerows([*r[:4],v,d] for v,d in veh.items());z.writerows([*r[:4],msg] for msg in alerts)
                y.writerows([*r[:4],*s] for s in states)
                if i%32==0 or i==len(tasks):print(i,round(time.time()-t0,2),flush=True);f.flush()


