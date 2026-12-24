"""Re-execute the actual image on a restricted integer instruction model.
One shard per 228 rows, 32 fresh state initializations. Only correctness, never cycle counts.
The tested firmware and emulator are unchanged, including the aggregate assertion for n>=256.
"""
import os,csv,sys,hashlib,subprocess as sp,shutil,tempfile,re,argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
if not __debug__:raise ValueError('verify with Python assertions enabled')
D=Path(__file__).resolve().parent
ap=argparse.ArgumentParser()
ap.add_argument('--cc',default=os.environ.get('CC','gcc'))
ap.add_argument('--jobs',type=int,default=4)
ap.add_argument('--out',type=Path,default=D.parent/'results/firmware.csv')
a=ap.parse_args()
assert 1<=a.jobs<=6 and not a.out.exists()
cc=shutil.which(a.cc)
def sha(x):return hashlib.sha256(x.read_bytes()).hexdigest()
assert sha(D/'firmware.mem')=='b54e3b04d750b7931b0e8b33e0e7b122c06a32568932ebf2c052c42690ff0612'
dd=D.parent/'data'
cases=[int(x,16) for x in (dd/'cases.mem').read_text().splitlines()]
assert sha(dd/'cases.mem')=='2cea0c949d5a5a68b38b8ebcedc23d86e4ceeb12be30cd5bfb657695604d6e33'
samples=list(csv.DictReader((dd/'inputs.csv').open()))
order=list(csv.DictReader((dd/'order.csv').open()))
g=[12,16,8,14,10,13,11,15,9]
stream=[]
for i,(r,z) in enumerate(zip(order,cases)):
    y=samples[int(r['source_row'])]
    tag=z>>96
    assert int(r['slot'])==i and (tag>>4)&15==g.index(int(y['y10']))
    assert tag&15==int(y['b10'])+4*int(y['m10'])
    table=0 if int(y['premask']) else sum(g.index(int(y['n'+b]))<<(4*j) for j,b in enumerate(['00','01','10','11']))
    stream.append(' '.join(map(str,[(z>>(32*j))&0xffffffff for j in range(3)]+[tag,table]))+'\n')
assert len(stream)==7296 and sorted(int(r['source_row']) for r in order)==list(range(7296))
with tempfile.TemporaryDirectory(dir=D) as temp:
    env=dict(os.environ,TMP=temp,TEMP=temp,TMPDIR=temp,PATH=str(Path(cc).parent)+os.pathsep+os.environ['PATH'])
    exe=Path(temp)/('model.exe' if os.name=='nt' else 'model')
    sp.run([cc,'-O3','-std=c11','-Wall','-Wextra','-Werror','-DIMAGE_CHECK','-DLIMIT=228','mock.c','mb_check.c','-o',exe],env=env,cwd=D,check=True)
    def one(k):
        i=k*228
        data=''.join(stream[i:i+228]).encode()
        out=sp.check_output([exe],input=data,cwd=D,env=env,timeout=300).decode().strip()
        r=re.fullmatch(r'MB_SUBSET_FUNCTIONAL_ONLY instructions=(\d+) max_to_pre=(\d+) max_to_response_or_prep=(\d+) stack_bytes=(\d+)\s+MB_SUBSET_MOCK_PASS direct=228 validate=228 four=228 changed_inputs=(\d+) changed_plans=(\d+)',out)
        assert r,out
        t=list(map(int,r.groups()))
        assert t[-2:]==[sum(int(b[n]) for b in order[i:i+228]) for n in ('recheck','changed')]
        return [k,i,i+227,228,228,228,*t,hashlib.sha256(data).hexdigest()]
    with a.out.open('x',newline='') as f,ThreadPoolExecutor(max_workers=a.jobs) as pool:
        w=csv.writer(f,lineterminator='\n');w.writerow('block first last direct validate four instructions max_pre_instructions max_to_last_write stack_bytes updated changed stimulus_sha256'.split())
        for row in pool.map(one,range(32)):
            w.writerow(row);f.flush();print('shard',row[0]+1,'/32',flush=True)
print('MB_BINARY_CORRECTNESS_PASS n=7296 arms=3 observations=21888')

