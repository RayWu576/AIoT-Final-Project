"""Paired intervention variant of deadline_sim.py.
One cycle can override the executed action. The policy output and all other decisions stay checked.
Deterministic causal bridge from a loop-equipped SUMO junction to frozen TrafficAgent.
One instance per worker; no network sockets. Time interval [0,600) adaptive, then common drain.
"""
from pathlib import Path
import os,sys,tempfile,hashlib,time,json,csv,xml.etree.ElementTree as ET
for a in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[a]='1'
HERE=Path(__file__).resolve().parent
ROOT=HERE/'frozen'
SCENE=ROOT/'extension_20261212/sumo/scene'
from policy import command,BASE,POL
study=ROOT/'submission_study'
sys.path.insert(0,str(study))
from model import np,check,sha,decide,plan,P
package=HERE.parents[1]/'project/.venv-web/Lib/site-packages/sumo'
local=HERE.parents[2]/'tmp/extension_sumo_backend_128'
if local.exists(): sys.path.insert(0,str(local))
if package.is_dir():os.environ.setdefault('SUMO_HOME',str(package))
if 'SUMO_HOME' in os.environ:sys.path.append(os.path.join(os.environ['SUMO_HOME'],'tools'))
import libsumo as sim
check('1.28.0' in sim.getVersion()[1],'Use the frozen SUMO version 1.28.0')
DIR='nsew'
net=ET.parse(SCENE/'junction.net.xml').getroot()
links={int(s.get('linkIndex')):s.get('from')[0] for s in net.findall('connection') if s.get('tl')=='j'}
check(set(links.values())==set(DIR) and set(links)==set(range(4)),'signal mapping')
states=[''.join((x if links[j] in 'ns' else y) for j in range(4)) for x,y in ['Gr','yr','rr','rG','ry','rr']]
def mkseed(key):
    return int.from_bytes(hashlib.sha256(('TA/sumo128/linear/v1/'+str(key)).encode()).digest()[:4],'big')%2147483646+1
def streams(seed,profile):
    t=np.arange(600)[:,None]
    rates=[(.30,.30),np.where(t<300,[.48,.12],[.12,.48]),np.where(t%120<30,[.70,.10],[.10,.35]),(.65,.65)]
    r=np.random.default_rng(seed)
    arrivals=r.random((600,2))<rates[P.index(profile)]
    draws=r.random((600,2))
    choices=r.integers(0,2,size=(600,2))
    events=[(int(i),DIR[2*a+choices[i,a]]) for i,a in zip(*np.nonzero(arrivals))]
    rng=np.random.default_rng(mkseed('offset/v1/'+str(seed)))
    events=sorted([(round(t+int(dt)/100,2),d) for dt,(t,d) in zip(rng.integers(0,100,size=len(events)),events)],key=lambda pair:pair[0])
    return events,draws
def make_routes(folder,events):
    template=ET.parse(SCENE/'traffic.rou.xml')
    for j,(t,d) in enumerate(events):
        ET.SubElement(template.getroot(),'vehicle',id='v'+str(j),depart=str(t),route=d+'_straight',type='car',departSpeed='max',departLane='0')
    template.write(folder/'demand.xml')
    return sha(folder/'demand.xml')
def readtrips(path,events):
    trips=ET.parse(path).getroot().findall('tripinfo')
    ids=[int(v.attrib['id'][1:]) for v in trips]
    check(sorted(ids)==list(range(len(events))),'dropped or repeated vehicle')
    sch=np.asarray([events[i][0] for i in ids])
    def a(k):return np.asarray([float(v.attrib[k]) for v in trips])
    start,finish,wait,late,loss,duration=map(a,('depart','arrival','waitingTime','departDelay','timeLoss','duration'))
    check(np.allclose(start-sch,late) and np.min(finish)>=0 and np.allclose(finish-start,duration),'incomplete timeline')
    # Offline only. Scheduled, but not yet inserted at a completed cycle boundary.
    axes=np.array([int(events[i][1] in 'ew') for i in ids])
    blocked=[[int(np.sum((sch<t)&(start>=t)&(axes==a))) for a in (0,1)] for t in range(30,601,30)]
    byaxis=[float((wait+late)[axes==a].sum()) for a in (0,1)]
    individual=dict(zip(ids,(wait+late).tolist()))
    return dict(individual=individual,backlog=blocked,first_cost=byaxis[0],second_cost=byaxis[1],n=len(events),stopped=wait.sum(),insertion=late.sum(),delay=(wait+late).sum(),
      total_loss=(loss+late).sum(),journey=(finish-sch).sum(),mean_journey=(finish-sch).mean(),
      p95_delay=np.percentile(wait+late,95),finished600=int(sum(finish<=600)),pending600=int(sum(start>=600)),
      terminal600=int(sum(finish>600)),last_exit=max(finish))
def rotate(events):
    rot=dict(n='e',e='s',s='w',w='n')
    return [(t,rot[d]) for t,d in events]
def execute(profile,seed,method,horizon=0,events=None,observed_noise=True,detail=None,turn=0,fault='normal',forced=None,workdir=None):
    start=time.monotonic()
    leads=(0,10,20,50,100,500)
    stages=[];choices=[];bits4=np.array([[0,0],[0,1],[1,0],[1,1]])
    assert forced is None or (1<=forced[0]<=19 and 8<=forced[1]<=16)
    assert horizon in leads and method=='H' and events is None and observed_noise and fault=='normal'
    lock=[]; shadows=[]; x_locked=[]; occ_locked=[]
    # Only the h=0 run collects counterfactual decisions on the identical state.
    probes=leads if horizon==0 else (horizon,)
    if events is None:events,draw=streams(seed,profile)
    else:draw=np.ones((600,2))
    if not observed_noise:draw=np.ones_like(draw)
    if turn:events,draw=rotate(events),draw[:,::-1]
    occ=np.zeros((20,4),dtype=float)
    peak=zero=0.
    xx=[]
    raw=np.zeros((600,2),dtype=np.int32); sensed=raw.copy()
    q=np.zeros(2,dtype=np.int64)
    cyclelog=[];seen=set();cross=[];per=[0,0];hist=[];splits=[]
    collision=tele=0
    with tempfile.TemporaryDirectory(prefix='libsim_',dir=workdir) as d:
        wd=Path(d)
        route_hash=make_routes(wd,events)
        args=['sumo','-n',str(SCENE/'junction.net.xml'),'-r',str(wd/'demand.xml'),'-a',str(SCENE/'loops.add.xml'),
          '--step-length','0.01','--seed',str(seed),'--time-to-teleport','-1','--collision.action','warn',
          '--tripinfo-output',str(wd/'trips.xml'),'--no-step-log','true','--duration-log.disable','true',
          '--no-warnings','false','--error-log',str(wd/'error.log'),'--xml-validation','never']
        sim.start(args)
        try:
            check(set(sim.inductionloop.getIDList())==set(DIR),'detectors not loaded')
            for cycle in range(100):
                if cycle and cycle<20:
                    s=np.concatenate([q]+[hist[max(cycle-1-i,0)] for i in range(3)])[None,:]
                    xx.append(s[0].tolist())
                    u=occ[max(0,cycle-3):cycle].max(0,keepdims=True) if method in ('H','H12') else occ[cycle-1:cycle]
                    assert len(lock)==cycle
                    g=lock[-1]
                    assert int(command(s,u,method)[0])==g
                    g=choices[-1]
                    if forced and cycle==forced[0]:g=forced[1]
                else:g=12
                if cycle<20:
                    splits.append(g)
                    cyclelog.append([cycle,cycle*30,g,24-g,*map(int,q),*(hist[-1] if hist else [0,0])])
                timeline=([0]*g+[1,1,2]+[3]*(24-g)+[4,4,5])
                for offset,phase in enumerate(timeline):
                    t=cycle*30+offset
                    if not offset or phase!=timeline[offset-1]:
                        sim.trafficlight.setRedYellowGreenState('j',states[phase])
                        check(sim.trafficlight.getRedYellowGreenState('j')==states[phase],'wrong signal')
                    pair=[0,0]
                    if cycle<19 and offset==29:
                        assert phase==5 and len(choices)==cycle
                        def make_inputs(bits):
                            cc=sensed[cycle*30:t].sum(0)+bits
                            prev=np.broadcast_to(hist[-1],cc.shape) if hist else cc
                            before=np.broadcast_to(hist[-2],cc.shape) if len(hist)>1 else prev
                            return np.concatenate([q+bits,cc,prev,before],axis=1)
                        # Four hypothetical inputs before the final observation.
                        lut=command(make_inputs(bits4),np.zeros((4,4)),method)
                        early={}
                        basevec=make_inputs(bits4[:1])[0].tolist()
                        preocc=np.round(occ[max(0,cycle-2):cycle+1].max(0),6)
                        premask=int(preocc[:2].max()>=50)*2+int(preocc[2:].max()>=50)
                        candidates=[]

                    for tick in range(100):
                        sim.simulationStep()
                        collision+=sim.simulation.getCollidingVehiclesNumber()
                        tele+=sim.simulation.getStartingTeleportNumber()
                        for j,direction in enumerate(DIR):
                            if t<600:
                                val=sim.inductionloop.getLastStepOccupancy(direction)
                                check(-1e-6<=val<=100.00001,'invalid E1 occupancy '+str(val))
                                peak=max(peak,val)
                                if fault=='blind' and 240<=t<360:val=0.
                                if fault=='stuck' and 240<=t<360 and j==(2 if turn else 0):val=100.
                                occ[cycle,j]+=val/3000
                            for veh in sim.inductionloop.getLastStepVehicleIDs(direction):
                                if veh in seen:continue
                                check(events[int(veh[1:])][1]==direction,'loop lane mismatch')
                                seen.add(veh)
                                axis=int(direction in 'ew')
                                pair[axis]+=1
                                per[axis]+=1
                                if detail is not None:cross.append([t,tick,veh,direction])
                        if cycle<19 and offset==29 and tick in (49,89,94,97,98):
                            elapsed=(tick+1)/100
                            hh=1000-(tick+1)*10
                            obs=np.where(np.array(pair)>0,draw[t]>=.10,draw[t]<.02*elapsed).astype(int)
                            hhocc=np.round(occ[max(0,cycle-2):cycle+1].max(0,keepdims=True),6)
                            assert abs(sim.simulation.getTime()-(30*(cycle+1)-hh/1000))<1e-6
                            early[hh]=int(command(make_inputs(obs[None,:]),hhocc,method)[0])
                            candidates.append([hh,2*int(obs[0])+int(obs[1]),int(hhocc[0,:2].max()>=50)*2+int(hhocc[0,2:].max()>=50)])
                    if t<600:
                        raw[t]=pair
                        for a in (0,1):
                            arrived=pair[a]>0
                            z=int(arrived) ^ int(draw[t,a]<(.10 if arrived else .02))
                            sensed[t,a]=z
                            q[a]=max(0,q[a]+z-int(phase==3*a))
                        remaining=29-offset
                        if cycle<19 and remaining==0:
                            # All 100 steps have arrived. No future detection / occupancy is added.
                            # Only known scheduled service can change q in this zero-arrival projection.
                            future=timeline[offset+1:]
                            future_service=[future.count(0),future.count(3)]
                            assert future_service==[0,max(0,remaining-3)]
                            projected=np.maximum(0,q-future_service)
                            count=sensed[30*cycle:t+1].sum(0)
                            prev=hist[-1] if hist else count
                            before=hist[-2] if len(hist)>1 else prev
                            features=np.concatenate([projected,count,prev,before])[None,:]
                            occupancy=np.round(occ[max(0,cycle-2):cycle+1].max(0,keepdims=True),6)
                            decision=int(command(features,occupancy,method)[0])
                            mask=int(occupancy[0,:2].max()>=50)*2+int(occupancy[0,2:].max()>=50)
                            bitid=2*int(sensed[t,0])+int(sensed[t,1])
                            spec=int(lut[bitid]) if not mask else (0,8,16,12)[mask]
                            assert spec==decision and set(early)==set(leads[1:])
                            choices.append(spec if horizon==0 else early[horizon])
                            assert premask&mask==premask
                            for hh,code,hi in candidates:
                                assert (int(lut[code]) if not hi else (0,8,16,12)[hi])==early[hh]
                            row=[cycle+1,*map(int,lut),bitid,mask,spec,decision,*[early[h] for h in leads[1:]],choices[-1],*basevec,premask]
                            stages.append(row)
                            lock.append(decision);x_locked.append(features[0].tolist());occ_locked.append(occupancy[0].tolist())
                if cycle<20:occ[cycle]=np.round(occ[cycle],6)
                if cycle<20:hist.append(sensed[30*cycle:30*cycle+30].sum(0))
                if cycle>=19 and sim.simulation.getMinExpectedNumber()==0:break
            check(sim.simulation.getMinExpectedNumber()==0,'did not clear by 3000 s')
        finally:sim.close()
        check(len(seen)==len(events),'not every vehicle crossed a unique detector')
        check(not collision and not tele,'collision or teleport')
        totals=readtrips(wd/'trips.xml',events)
        warnings=(wd/'error.log').read_text(encoding='utf8',errors='replace') if (wd/'error.log').exists() else ''
        check(all('performs emergency braking' in r for r in warnings.splitlines()),'Unexpected SUMO warning '+warnings[:300])
        if detail is not None:
            import shutil
            detail=Path(detail);detail.mkdir(exist_ok=True,parents=True)
            for fname in ('demand.xml','trips.xml'):shutil.copy2(wd/fname,detail/fname)
            for k,head,rows in [('cycles','cycle,t,start_green,second_green,estimated_first,estimated_second,last_first,last_second',cyclelog),('crossings','s,half_step,veh,lane',cross),('sensor','t,raw1,raw2,obs1,obs2',[[t,*raw[t],*sensed[t]] for t in range(600)])]:
                with (detail/(k+'.csv')).open('w',newline='') as f:
                    w=csv.writer(f);w.writerow(head.split(','));w.writerows(rows)
    if method in BASE:check(np.array_equal(plan(sensed[None,:,:],method)[0],splits),'frozen parity')
    check(len(lock)==19 and np.array_equal(command(np.asarray(x_locked),np.asarray(occ_locked),method),lock),'early batch parity')
    expected=choices.copy()
    if forced:expected[forced[0]-1]=forced[1]
    check(splits[1:]==expected,'invalid forced action sequence')
    check(np.array_equal(command(np.asarray(xx),np.array([occ[max(0,t-2):t+1].max(0) for t in range(19)]) if method in ('H','H12') else occ[:-1],method),lock),'batch parity')
    check(len(splits)==20 and splits[0]==12 and min(splits)>=8 and max(splits)<=16,'bad action')
    check(peak>0,'E1 occupancy missing')
    if detail is not None:
        (detail/'occupancy.json').write_text(json.dumps(dict(states=xx,occupancy=occ.tolist(),splits=splits,backlog=totals['backlog'])))

    raw_present=raw>0
    return dict(stages=stages,profile=profile,seed=int(seed),method=method,turn=turn,fault=fault,occupancy=occ.tolist(),x=xx,**totals,collisions=collision,teleports=tele,
      crossings600=int(raw.sum()),hidden600=int(raw.sum()-raw_present.sum()),missed=int((raw_present&(sensed==0)).sum()),
      extra=int((~raw_present&(sensed>0)).sum()),at_least_one=int(raw_present.sum()),
      braking=warnings.splitlines(),warnings=len(warnings.splitlines()),route_sha=route_hash,obs_sha=hashlib.sha256(sensed.tobytes()).hexdigest(),
      plans=' '.join(map(str,splits)),runtime_s=round(time.monotonic()-start,4))


