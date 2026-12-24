"""CPU Double DQN. The learner receives no tree actions, future rates or test data."""
import os
for key in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[key]="1"
import numpy as np
from pathlib import Path
import json,hashlib
HERE=Path(__file__).resolve().parent
SEEDS=(70701,70702,70703)
WIDTH=32
BATCH=128
GAMMA=.90
BLOCKS=100
N=32
REPLAY=32768
SCALE=np.array([16,16,15,15],float)
def forward(p,x):
    a=np.maximum(0,x@p[0]+p[1])
    b=np.maximum(0,a@p[2]+p[3])
    return a,b,b@p[4]+p[5]

def step(q,arr,action):
    g=np.array([12,16,8])[action]
    q=q.copy()
    area=np.zeros(len(q),dtype=np.int64)
    for t in range(30):
        q+=arr[:,t]
        q[:,0]-=(q[:,0]>0)&(t<g)
        q[:,1]-=(q[:,1]>0)&(t>=g+3)&(t<27)
        area+=q.sum(axis=1)
    return q,area

def train(seed,blocks=BLOCKS):
    rng=np.random.default_rng(seed)
    params=[]
    for i,j in ((4,WIDTH),(WIDTH,16),(16,3)):
        params.extend([rng.normal(0,(2/i)**.5,(i,j)),np.zeros(j)])
    target=[p.copy() for p in params]
    m=[np.zeros_like(p) for p in params];v=[p.copy() for p in m]
    memory=np.zeros((REPLAY,11));n=u=0; history=[]
    for block in range(blocks):
        # Equal numbers of balanced, switching, bursty and overloaded episodes.
        rates=np.empty((N,20,2)); rates[::4]=(.3,.3)
        rates[1::4,:10]=(.48,.12);rates[1::4,10:]=(.12,.48)
        rates[2::4]=(.1,.35);rates[2::4,::4]=(.70,.1);rates[3::4]=(.65,.65)
        arrivals=rng.random((N,20,30,2))<rates[:,:,None,:]
        q,_=step(np.zeros((N,2),dtype=np.int64),arrivals[:,0],np.zeros(N,int))
        x=np.c_[q,arrivals[:,0].sum(axis=1)]/SCALE
        eps=max(.05,1-.95*block/(blocks*.8))
        total=0
        for t in range(1,20):
            act=np.where(rng.random(N)<eps,rng.integers(3,size=N),forward(params,x)[2].argmax(1))
            q,area=step(q,arrivals[:,t],act)
            total+=int(area.sum())
            y=np.c_[q,arrivals[:,t].sum(axis=1)]/SCALE
            memory[(np.arange(N)+n)%REPLAY]=np.c_[x,act,-area/600,y,np.full(N,t==19)]
            x=y;n+=N
            if n<1024: continue
            for _ in range(2):
                u+=1
                z=memory[rng.integers(min(n,REPLAY),size=BATCH)]
                obs=z[:,:4]; nxt=z[:,6:10]; idx=np.arange(BATCH)
                greedy=forward(params,nxt)[2].argmax(1)
                goal=z[:,5]+GAMMA*(1-z[:,10])*forward(target,nxt)[2][idx,greedy]
                a,b,est=forward(params,obs)
                where=(idx,z[:,4].astype(int))
                d=np.zeros_like(est);d[where]=np.clip(est[where]-goal,-1,1)/BATCH
                db=(d@params[4].T)*(b>0)
                da=(db@params[2].T)*(a>0)
                grads=[obs.T@da,da.sum(0),a.T@db,db.sum(0),b.T@d,d.sum(0)]
                for j,g in enumerate(grads):
                    m[j]=.9*m[j]+.1*g;v[j]=.999*v[j]+.001*g*g
                    params[j]-=.001*(m[j]/(1-.9**u))/(np.sqrt(v[j]/(1-.999**u))+1e-8)
                if u%100==0:target=[p.copy() for p in params]
        history.append([block+1,eps,total/N])
    if not all(np.isfinite(p).all() for p in params):raise ValueError('nonfinite weights')
    return params,dict(seed=seed,episodes=blocks*N,transitions=n,updates=u,discount=GAMMA,
                replay_capacity=REPLAY,batch=BATCH,target_period=100,training_history=history,
                history_columns=['block','epsilon','mean_area_excluding_fixed_first_cycle'])
def save_models(folder):
    folder.mkdir(exist_ok=True,parents=True)
    log=[]
    for seed in SEEDS:
        p,info=train(seed)
        path=folder/f'ddqn_{seed}.npz'
        np.savez(path,*p)
        info['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
        log.append(info);print('trained',seed,info['transitions'],info['updates'],flush=True)
    (folder/'training.json').write_text(json.dumps(log,indent=2))
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    if a.out.exists():p.error('use a new output directory')
    save_models(a.out)
