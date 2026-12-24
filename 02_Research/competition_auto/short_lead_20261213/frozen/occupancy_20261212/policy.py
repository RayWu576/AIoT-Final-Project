"""Causal count/occupancy policies. Occupancy is last complete cycle, in percent."""
from pathlib import Path
import os,sys
for a in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[a]='1'
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'submission_study'))
from model import np,decide,plan,check
W='W1x24x0'
BASE=['fixed','tree','F1','F3','R2K1',W]
POL=BASE+['S','O','OS','O12','H','H12']
SWAP=[1,0,3,2,5,4,7,6]
LIMIT=50.
def command(x,occ,method):
    # occ.shape=(n,4), colors refer to first axis on green first.
    check(x.shape[1]==8 and occ.shape==(len(x),4),'bad observation')
    if method in BASE:return decide(x,method)
    check(method in POL,'bad method')
    if method in ('O12','H12'):res=np.full(len(x),12)
    elif method=='O':res=decide(x,W)
    else:
        a,b=np.split(decide(np.concatenate((x,x[:,SWAP])),W),2)
        # average a and 24-b, with half ties toward 12; this commutes with swapping
        d=a-b
        res=12+np.sign(d)*(abs(d)//2)
    if method=='S':return res
    high=np.max(occ.reshape(-1,2,2),axis=2)>=LIMIT
    # both: equal split. one: priority. neither: base policy.
    return np.where(high.any(1),12+4*(high[:,0].astype(int)-high[:,1].astype(int)),res)
def test():
    r=np.random.default_rng(837)
    x=r.integers(0,31,size=(2000,8))
    o=r.uniform(0,65,(len(x),4));o[:4]=[[50,0,0,0],[0,0,0,50],[50,0,50,0],[0,0,0,0]]
    for m in POL:
        val=command(x,o,m);assert np.isin(val,range(8,17)).all()
        if m in ['S','O12','OS','H','H12']:assert np.all(val+command(x[:,SWAP],o[:,[2,3,0,1]],m)==24)
        if m in ['O','O12','OS','H','H12']:assert list(val[:3])==[16,8,12]
        if m in BASE:assert np.array_equal(val,decide(x,m))
    print('OK 2000 states, thresholds, range, conditional symmetry and frozen references')
if __name__=='__main__':test()


