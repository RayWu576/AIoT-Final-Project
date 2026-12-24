"""Frozen inference only. No training or device access. All timings in seconds."""
from pathlib import Path
import os, json, hashlib
for key in ('MKL_NUM_THREADS','OMP_NUM_THREADS','OPENBLAS_NUM_THREADS'):
    os.environ[key]='1'
import numpy as np
BASE=Path(__file__).resolve().parent
I=BASE/'inputs'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
lock=json.loads((I/'development_lock.json').read_bytes())
def check(x,msg):
    if not x: raise ValueError(msg)
def filecheck(path,ref):
    check(sha(path)==ref,'unexpected file: '+str(path))
filecheck(I/'tree_step1.json',lock['fingerprints']['sources']['timing_sensitivity/results/tree_step1.json'])
tree=json.loads((I/'tree_step1.json').read_bytes())
G=np.asarray(tree['greens'])
C=np.asarray([[n[v] for v in ('feature','threshold','left','right','prediction')] for n in tree['nodes']]).T
nets=[]
for name,digest in sorted(lock['fingerprints']['nets'].items()):
    filecheck(I/name,digest)
    with np.load(I/name,allow_pickle=False) as f:nets.append([f['arr_'+str(i)] for i in range(6)])
P=('balanced','direction_switch','bursty','overload')
def forecast(x,h=1):
    # Exact integer units of 1/(30 h) vehicles. Arrival rate averaged over h windows.
    scale=30*h
    q=x[:,:2]*scale
    a=x[:,2:2+2*h].reshape(-1,h,2).sum(axis=1)
    n,e=q[:,0:1],q[:,1:2]
    area=0
    for t in range(30):
        n=np.maximum(0,n+a[:,0:1]-scale*(t<G))
        e=np.maximum(0,e+a[:,1:2]-scale*((t>=G+3)&(t<27)))
        area=area+n+e
    return area
def cart(x):
    out=np.any(x[:,:4]>[120,120,30,30],axis=1)
    f,b,l,r,y=C
    ix=np.zeros(len(x),dtype=int)
    while True:
        ii=np.flatnonzero(f[ix]!=255)
        if not len(ii):break
        j=ix[ii]
        ix[ii]=np.where(x[ii,f[j]]<=b[j],l[j],r[j])
    act=y[ix]
    if out.any():act[out]=forecast(x[out]).argmin(1)
    return act,out
def Q(x):
    z=x/[16,16,15,15,15,15,15,15]
    return np.stack([np.maximum(0,np.maximum(0,z@a+b)@c+d)@e+f for a,b,c,d,e,f in nets])
def decide(x,name):
    if name=='fixed':return np.full(len(x),12)
    if name.startswith('F'):return G[forecast(x,int(name[1])).argmin(1)]
    if name=='raw':return G[Q(x).sum(0).argmax(1)]
    b,out=cart(x)
    if name=='tree':return G[b]
    if name=='cartclip':
        return G[cart(np.minimum(x,[120,120,30,30,30,30,30,30]))[0]]
    # In persistent directional demand use the exact fluid teacher. Otherwise use the local policy.
    if name.startswith(("V","W")):
        k,m,alt=map(int,name[1:].split("x"))
        diff=x[:,2::2]-x[:,3::2]
        same=(diff[:,0]*diff[:,1]>0)
        persist=same & (abs(diff.sum(axis=1))>=m) & (diff.sum(axis=1)*diff[:,0]>0)
        if name.startswith("W"):persist &= diff[:,0]*diff[:,2]>0
        if alt==0:other=decide(x,"R2K"+str(k))
        elif alt==1:other=G[b]
        elif alt==2:other=decide(x,"R8K"+str(k))
        elif alt==3:other=decide(x,"raw")
        else:raise ValueError(name)
        if persist.any():other[persist]=G[forecast(x[persist]).argmin(1)]
        return other
    # R{radius}K{threshold}. K0 bypasses the disagreement threshold, retaining the original guard.
    spec,*part=name.split('_')
    r,k=map(int,(spec[1],spec[3]))
    counts=x[:,2:].reshape(-1,3,2)
    d=counts[:,:,0]-counts[:,:,1]
    same=d[:,0]*d[:,1]>0
    guard=(x[:,:2].max(1)>=10)|(same&(counts.sum(1).max(1)>=39))
    q=Q(x)
    a=np.where(abs(G[None,:]-G[b,None])<=r,q.sum(0),-np.inf).argmax(1)
    row=np.arange(len(b))
    adv=q[:,row,a]-q[:,row,b]
    allow=~guard
    if k: allow &= adv.mean(0)>k*adv.std(0)
    if part:
        # Restrict interventions when two consecutive windows indicate sustained imbalance.
        extra=part[0]; m=int(extra[1:])
        if extra[0]=='S': protect=same & (np.minimum(abs(d[:,0]),abs(d[:,1]))>=m)
        elif extra[0]=='E': protect=(d[:,:2]<=-m).all(1)
        elif extra[0]=='D': protect=same & (np.minimum(abs(d[:,0]),abs(d[:,1]))>=m) & ((G[a]-G[b])*d[:,0]<0)
        else:raise ValueError(name)
        allow &= ~protect
    return G[np.where(allow,a,b)]
def plan(obs,name):
    # Observe complete past cycles only. First and second decisions use oldest-window padding.
    n=len(obs); s=np.full((n,20),12,dtype=np.int64); q=np.zeros((n,2),dtype=np.int64)
    counts=obs.reshape(n,20,30,2).sum(2)
    for j in range(20):
        if j:
            x=np.column_stack([q]+[counts[:,max(j-i,0)] for i in (1,2,3)])
            s[:,j]=decide(x,name)
        if j<19:
            g=s[:,j]
            for t in range(30):
                q+=obs[:,j*30+t]
                q[:,0]-=(t<g)&(q[:,0]>0)
                q[:,1]-=(t>=g+3)&(t<27)&(q[:,1]>0)
    return s
def score(real,seconds):
    check(bool((seconds[:,0]==12).all() and np.isin(seconds,G).all()),'invalid split')
    off=np.arange(600)%30; g=seconds[:,np.arange(600)//30]
    potential=np.stack([off<g,(off>=g+3)&(off<27)],axis=2)
    walk=(real-potential.astype(np.int16)).cumsum(1)
    return walk-np.minimum(0,np.minimum.accumulate(walk,axis=1))
def scalar(arr,sec):
    q0=q1=tot=0
    for t,(a,b) in enumerate(arr.tolist()):
        g=int(sec[t//30]);u=t%30
        q0=max(0,q0+a-int(u<g));q1=max(0,q1+b-int(g+3<=u<27))
        tot+=q0+q1
    return tot,q0,q1
def demand(seeds):
    first=np.array(seeds,dtype=np.uint32)
    rng=np.column_stack([first,first^0x9e3779b9])
    rng[rng==0]=1
    draws=[]
    for t in range(600):
        rng ^= rng<<13
        rng ^= rng>>17
        rng ^= rng<<5
        draws.append(rng%1000)
    return np.stack(draws,axis=1)
def old(seeds):
    u=demand(seeds); t=np.arange(600)
    rows=[(300,300),np.where(t[:,None]<300,[480,120],[120,480]),np.where((t%120)[:,None]<30,[700,100],[100,350]),(650,650)]
    truth=np.concatenate([u<v for v in rows]).astype(np.int64)
    rd=np.array([int.from_bytes(hashlib.sha256(f'TrafficAgent/stress/sensor/v1/{p}/{s}/{j}/{axis}'.encode()).digest()[:8],'big') for p in P for s in seeds for j in range(600) for axis in (0,1)],dtype=np.uint64).reshape(truth.shape)
    mask=np.where(truth>0,rd<np.uint64(2**64*10//100),rd<np.uint64(2**64*2//100))
    return truth,np.where(mask,1-truth,truth)
if __name__=='__main__':
    t,o=old(lock['seeds']['dev'])
    base=score(t,plan(o,'tree')).sum((1,2)).reshape(4,-1).sum(1)
    for name in ['fixed','F1','F3','raw','R8K3','R8K1','R2K3','R2K1','R2K0','cartclip']+[f'R2K{k}_{kind}{m}' for k in [0,1] for kind in 'SDE' for m in [1,4,7]]:
        w=score(t,plan(o,name)).sum((1,2)).reshape(4,-1).sum(1)
        g=100*(1-w/base)
        print('%12s'%name,'%7.3f'%g.mean(),g.round(3))
