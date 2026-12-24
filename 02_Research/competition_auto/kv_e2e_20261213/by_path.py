"""Stratify measured trials by the actual policy's route conditions. No timing model."""
from pathlib import Path
import csv,statistics,json,sys,math
D=Path(__file__).resolve().parent
R=Path(sys.argv[1])
def read(p):
    with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
x=read(D/'data/inputs.csv');o=read(D/'data/order.csv')
T=read(R/'trials.csv')
def path(r,g,swap=False):
    if int(r['m'+g]):return 'occupancy'
    b=int(r['b'+g])
    v=[int(r['x'+str(i)]) for i in range(8)]
    for j in range(4):v[j]+=b>>(1-j%2)&1
    if r['cycle']=='1':v[4:]=v[2:4]*2
    if swap:v=[v[i^1] for i in range(8)]
    a,b,c=[v[k]-v[k+1] for k in (2,4,6)]
    if a*b>0 and a*c>0 and abs(a+b+c)>=24:return 'persistent'
    if max(v[0:2])>=10 or (a*b>0 and max(sum(v[2::2]),sum(v[3::2]))>=39):return 'guarded_tree'
    return 'ensemble'
for r in T:
    v=x[int(r['source_row'])]
    for g in ('10','20'):
        p=path(v,g)
        assert path(v,g,True)==p
        r['route'+g]=p
    assert v['y10']==str((12,16,8,14,10,13,11,15,9)[int(r['plan_id'])])
def q(rs,k,p):return sorted(float(r[k]) for r in rs)[math.ceil(p*len(rs))-1]
rows=[]
for label,fn in [('all',lambda r:True),('update',lambda r:r['recheck']=='1'),('reuse',lambda r:r['recheck']=='0')]+[(k,lambda r,k=k:r['route10']==k) for k in sorted(set(r['route10'] for r in T))]:
    for method in ('direct','validate','four'):
        rs=[r for r in T if r['method']==method and fn(r)]
        a=dict(group=label,method=method,n=len(rs),pre_miss=sum(int(r['pre_late']) for r in rs),
               late=sum(int(r['schedule_miss']) for r in rs),pre_p50_us=q(rs,'pre_us',.5),pre_max_us=q(rs,'pre_us',1),
               post_p50_us=q(rs,'post_us',.5),post_p99_us=q(rs,'post_us',.99),post_max_us=q(rs,'post_us',1))
        rows.append(a)
        print(*a.values())
with (R/'by_path.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
print('Crossings',[(r['slot'],r['route20'],r['route10']) for r in T if r['method']=='validate' and r['route20']!=r['route10']])

