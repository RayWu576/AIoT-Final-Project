"""Causal correction: use E1 crossing timestamps. No future exit times enter a decision."""
from micro import *
class Loops:
    def __init__(self,src,details=False):
        self.src=src
        self.steps={d:0 for d in DIR}
        self.cover={d:[] for d in DIR}
        self.seen={d:{} for d in DIR}
        self.details=details;self.examples=[]
    def __getattr__(self,n):return getattr(self.src,n)
    def getLastStepOccupancy(self,d):
        self.steps[d]+=1
        t=self.steps[d]*0.01
        v=self.src.getVehicleData(d)
        elapsed=0.
        for car,length,a,b,kind in v:
            exit_t=t if b<0 else min(t,b)
            elapsed+=max(0.,exit_t-max(a,t-.01))
            self.seen[d][car]=(a,exit_t)
        check(0<=elapsed<=0.010001,'E1 overlap')
        self.cover[d].append(elapsed)
        if self.details and v:
            old=self.src.getLastStepOccupancy(d)
            self.examples.append((t,d,v[0][0],v[0][2],v[0][3],old,200*elapsed))
        return 10000*elapsed
    def verify(self):
        # After execution only. Construct a separate per-vehicle 30 s overlap, not per-step.
        arr=[]
        for d in DIR:
            check(self.steps[d]==60000,'bad clock')
            u=np.array(list(self.seen[d].values())).reshape(-1,2)
            left=np.arange(20).reshape(-1,1)*30
            exact=np.maximum(0,np.minimum(u[:,1],left+30)-np.maximum(u[:,0],left)).sum(1)
            got=np.array(self.cover[d]).reshape(20,3000).sum(1)
            check(np.allclose(exact,got,atol=1e-6,rtol=0),'offline event integral')
            arr.append(exact*100/30)
        return np.array(arr).T
def corrected(*args,detail_steps=False,**kw):
    prev=sim.inductionloop;rec=Loops(prev,detail_steps);sim.inductionloop=rec
    try:r=execute(*args,**kw)
    finally:sim.inductionloop=prev
    actual=rec.verify()
    if r['fault']=='blind':actual[8:12,:]=0
    if r['fault']=='stuck':actual[8:12,2 if r['turn'] else 0]=100
    check(np.allclose(actual,r['occupancy'],rtol=0,atol=1e-6),'incorrect 30s occupancy')
    if detail_steps:return r,rec.examples
    return r
