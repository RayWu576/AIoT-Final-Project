"""Matched counterfactual action replay for one isolated two-axis queue.
The same simulated exogenous arrivals are replayed for three first actions.
Only the chosen trajectory propagates to the next decision. No future samples
are used as network inputs. See README for scope and split definitions.
"""
from pathlib import Path
import json, hashlib, argparse
if __package__:
    from .train import SEEDS, np, step, forward, SCALE, GAMMA
else:
    from train import SEEDS, np, step, forward, SCALE, GAMMA
HERE=Path(__file__).resolve().parent
FOLDER=HERE/'paired_models'
VARIANTS={'paired':4,'history':8}
ENV=32
CAP=16384
BATCH=96
BLOCKS=100

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def observe(q, counts, j, dim):
    # Last completed cycle first. Repeat the earliest observation on cold start.
    cols=[q/16,counts[:,j]/15]
    if dim==8:
        cols.extend([counts[:,max(0,j-k)]/15 for k in (1,2)])
    return np.concatenate(cols,axis=1)

def train(seed, dim, blocks=BLOCKS):
    # Traffic is independent of actions, NN shape and minibatch draws.
    traffic=np.random.default_rng(seed+40000)
    rng=np.random.default_rng(seed)
    p=[]
    for i,j in ((dim,32),(32,16),(16,3)):
        p.extend([rng.normal(0,(2/i)**.5,(i,j)),np.zeros(j)])
    target=[a.copy() for a in p]
    m=[np.zeros_like(a) for a in p];v=[a.copy() for a in m]
    xbuf=np.empty((CAP,dim));ybuf=np.empty((CAP,3,dim))
    rbuf=np.empty((CAP,3));discount=np.empty((CAP,1))
    history=[];n=u=0
    for block in range(blocks):
        rates=np.empty((ENV,20,2));rates[::4]=(.3,.3)
        rates[1::4,:10]=(.48,.12);rates[1::4,10:]=(.12,.48)
        rates[2::4]=(.1,.35);rates[2::4,::4]=(.70,.1);rates[3::4]=(.65,.65)
        arrivals=traffic.random((ENV,20,30,2))<rates[:,:,None,:]
        counts=arrivals.sum(axis=2)
        q,_=step(np.zeros((ENV,2),dtype=np.int64),arrivals[:,0],np.zeros(ENV,int))
        eps=max(.05,1-.95*block/(blocks*.8))
        total=0
        for t in range(1,20):
            x=observe(q,counts,t-1,dim)
            act=np.where(rng.random(ENV)<eps,rng.integers(3,size=ENV),forward(p,x)[2].argmax(1))
            after,area=step(np.repeat(q,3,0),np.repeat(arrivals[:,t],3,0),np.tile(np.arange(3),ENV))
            branch=after.reshape(ENV,3,2)
            k=(np.arange(ENV)+n)%CAP
            xbuf[k]=x
            for a in range(3):
                ybuf[k,a]=observe(branch[:,a],counts,t,dim)
            rbuf[k]=-area.reshape(ENV,3)/600
            discount[k]=GAMMA if t<19 else 0
            q=branch[np.arange(ENV),act]
            total+=int(area.reshape(ENV,3)[np.arange(ENV),act].sum())
            n+=ENV
            if n<1024:continue
            for _ in range(2):
                u+=1; ids=rng.integers(min(n,CAP),size=BATCH)
                obs=xbuf[ids];nxt=ybuf[ids].reshape(-1,dim)
                action=forward(p,nxt)[2].argmax(1)
                future=forward(target,nxt)[2][np.arange(len(action)),action].reshape(BATCH,3)
                goal=rbuf[ids]+discount[ids]*future
                a,b,est=forward(p,obs)
                # Huber on Q plus Huber on within-state, mean-centred action
                # differences, so large shared congestion costs do not drown
                # out the signal distinguishing the three splits.
                err=est-goal
                rel=np.clip(err-err.mean(1,keepdims=True),-1,1)
                d=(np.clip(err,-1,1)+2*(rel-rel.mean(1,keepdims=True)))/(3*BATCH)
                db=(d@p[4].T)*(b>0); da=(db@p[2].T)*(a>0)
                grads=[obs.T@da,da.sum(0),a.T@db,db.sum(0),b.T@d,d.sum(0)]
                for j,g in enumerate(grads):
                    m[j]=.9*m[j]+.1*g;v[j]=.999*v[j]+.001*g*g
                    p[j]-=.001*(m[j]/(1-.9**u))/(np.sqrt(v[j]/(1-.999**u))+1e-8)
                if u%100==0:target=[a.copy() for a in p]
        history.append([block+1,eps,total/ENV])
    if not all(np.isfinite(w).all() for w in p):raise ArithmeticError('unstable model')
    return p,dict(seed=seed,traffic_seed=seed+40000,dim=dim,episodes=ENV*blocks,
                  decisions=n,simulated_branches=3*n,updates=u,history=history)

def save(folder):
    folder.mkdir(parents=True,exist_ok=False)
    meta={}
    for key,dim in VARIANTS.items():
        for seed in SEEDS:
            p,info=train(seed,dim)
            name=f'{key}_{seed}'
            path=folder/(name+'.npz')
            np.savez(path,*p)
            meta[name]=dict(info,sha256=sha(path))
            print(name,info['updates'],flush=True)
    (folder/'training.json').write_text(json.dumps(meta,indent=1))
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',type=Path,required=True)
    save(ap.parse_args().out)
