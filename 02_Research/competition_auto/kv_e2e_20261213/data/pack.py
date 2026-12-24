"""Create reproducible input order. Labels never appear in the CPU's address range."""
import csv, random, hashlib, sys
from pathlib import Path
D=Path(__file__).resolve().parent
src=D/'inputs.csv'
if not src.exists():
    src.write_bytes((D.parents[1]/'short_lead_20261213/snap10/inputs.csv').read_bytes())
rows=[{k:int(v) if k!='profile' else v for k,v in r.items()} for r in csv.DictReader(src.open())]
assert len(rows)==7296
def retry(r):return (r['b10'],r['m10'])!=(r['b20'],r['m20'])
def changed(r):return r['y10']!=r['y20']
def key(r):return r['m10']!=0
gr=[12,16,8,14,10,13,11,15,9]
re=[i for i,r in enumerate(rows) if retry(r)]
other=[i for i,r in enumerate(rows) if not retry(r)]
rng=random.Random(27131);rng.shuffle(other)
assert len(re)==28 and sum(changed(r) for r in rows)==11
pilot=re+other[:228]
rng.shuffle(pilot)
# First a forced high-occupancy case, then a tree path, then a real corrective update.
for pos,test in enumerate([lambda r:key(r) and r['premask'],lambda r:not retry(r) and not key(r) and max(r['x0'],r['x1'])>=10,lambda r:changed(r)]):
    i=next(i for i in pilot if test(rows[i]))
    pilot.remove(i);pilot.insert(pos,i)
order=pilot+other[228:]
assert sorted(order)==list(range(7296))
with (D/'cases.mem').open('w',newline='\n') as f,(D/'order.csv').open('w',newline='') as t:
    w=csv.writer(t,lineterminator='\n');w.writerow('slot source_row recheck changed id high'.split())
    for j,i in enumerate(order):
        r=rows[i]; a=[r['x'+str(k)] for k in range(8)]
        w0=a[0]+(a[1]<<16)
        w1=sum(a[k+2]<<(8*k) for k in range(4))
        w2=a[6]+(a[7]<<8)+((r['cycle']==1)<<16)+(r['premask']<<17)+(r['b20']<<19)+(r['m20']<<21)
        assert w2<2**23 and w0<2**32 and w1<2**32
        y=gr.index(r['y10'])
        tag=r['b10']+(r['m10']<<2)+(y<<4)+(retry(r)<<8)+(changed(r)<<9)
        f.write(f'{tag:03x}{w2:08x}{w1:08x}{w0:08x}\n')
        w.writerow([j,i,int(retry(r)),int(changed(r)),y,r['m10']])
print('Cases',len(order),'pilot rechecks',sum(retry(rows[i]) for i in pilot),'sha256',hashlib.sha256((D/'cases.mem').read_bytes()).hexdigest())

