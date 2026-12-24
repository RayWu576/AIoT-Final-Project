"""Recheck original PL evidence, run the timing sweep, compare independent RTL traces.
Python 3.10+ standard library only. No connections, device access or mutable inputs."""
from pathlib import Path
import csv,re,hashlib,math,statistics,collections,sys,json
if not __debug__:raise RuntimeError("Run with assertions enabled")
D=Path(__file__).resolve().parent
R=D/'results'
R.mkdir(exist_ok=True)
def load(x):
    with (D/x).open(encoding='utf-8-sig') as stream:return list(csv.DictReader(stream))
def save(x,head,rows):
    with (R/(x+'.csv')).open('w',newline='',encoding='utf-8') as out:
        w=csv.writer(out,lineterminator='\n');w.writerow(head.split());w.writerows(rows)
def sha(f):return hashlib.sha256((D/f).read_bytes()).hexdigest()
def q(v,p):return sorted(v)[math.ceil(len(v)*p)-1]
def ns(t,f):return t*1.e9/f
def tick(ms,f):return round(ms*f/1000)
def col(k,ls):return [int(t[k]) for t in ls]
def iv(x):return int(x)
methods=['direct','validate','four']
g=[12,16,8,14,10,13,11,15,9]
order=load('data/order.csv');raw=load('data/inputs.csv')
cases=[int(x,16) for x in (D/'data/cases.mem').read_text().splitlines()]
assert len(order)==len(raw)==len(cases)==7296
assert sorted(col('source_row',order))==list(range(7296))
assert sha('data/result.log')=='b370d13c349aa6576b2e8f49aeea1c9dd2d8534124a81dbeb91b72118ce405e9'
assert sha('data/cases.mem')=='2cea0c949d5a5a68b38b8ebcedc23d86e4ceeb12be30cd5bfb657695604d6e33'
log=(D/'data/result.log').read_text(encoding='utf-8',errors='replace').splitlines()
assert log[-3:]==['E2E_REMOTE_OK mode=pilot trials=768','SSH_EXIT=0','E2E_INCOMPLETE'] # archived LF/CRLF false negative only
assert log.count('E2E_COMPLETE trials=768')==1 and any(x.startswith('E2E_PL_PROGRAMMED ') for x in log)
hh=[];limits=[]
for tag in ('start','end'):
    row,=[l for l in log if l.startswith('CLOCK '+tag+' ')]
    diff,lo,hi=map(int,re.findall(r'=(\d+)',row)[:3])
    hh.append(2e6*diff/(lo+hi));limits.extend([1e6*diff/hi,1e6*diff/lo])
f=statistics.mean(hh);low=min(limits);high=max(limits);gap=tick(10,hh[0])
cal=load('data/calibration.csv')[0]
assert list(map(float,cal.values()))==hh+[f,low,high,gap]
lines=[x.split() for x in log if x.startswith('E2E_ROW ')]
tr=load('data/trials.csv')
assert len(tr)==768 and len(lines)==256
for i,o in enumerate(order):
    r=raw[int(o['source_row'])]
    flag=(r['b10'],r['m10'])!=(r['b20'],r['m20'])
    tag=cases[i]>>96
    assert i==int(o['slot']) and (tag&15)==4*int(r['m10'])+int(r['b10'])
    assert ((tag>>4)&15)==int(o['id'])==g.index(int(r['y10']))
    assert tag>>8==int(flag)+2*int(r['y10']!=r['y20'])
    assert flag==int(o['recheck']) and (r['y10']!=r['y20'])==int(o['changed'])
    if i>=256:continue
    a=lines[i];assert int(a[1])==i and len(a)==5
    for j,z in enumerate(a[2:]):
        assert re.fullmatch('[0-9A-Fa-f]{24}',z)
        h,t,u=[int(z[k:k+8],16) for k in [0,8,16]]
        seq=i*3+1+(j-i)%3
        assert h==((seq<<16)|((tag>>8)<<10)|(j<<8)|(int(o['id'])*17))
        b=tr[i*3+j]
        assert b['method']==methods[j] and b['source_row']==o['source_row']
        assert [int(b[k]) for k in ['slot','seq','plan_id','pre_ticks','post_ticks']]==[i,seq,int(o['id']),t,u]
        assert (t==0)==(j==0) and u>0 and (j!=2 or u==1)
        assert int(b['response_late'])==(u>gap)
assert sum(col('recheck',order))==sum(col('recheck',order[:256]))==28
assert sum(col('changed',order))==11
mt=[]
for j,name in enumerate(methods):
    aa=tr[j::3];t=col('pre_ticks',aa);u=col('post_ticks',aa)
    mm=[name,len(t),*[round(1000*v/f,8) for v in [q(t,.50),q(t,.95),q(t,.99),max(t),q(u,.5),q(u,.99),max(u)]],sum(b>gap for b in u)]
    mt.append(mm)
assert [x[-1] for x in mt]==[147,150,0]
save('measured','method n pre_p50_ms pre_p95_ms pre_p99_ms pre_max_ms post_p50_ms post_p99_ms post_max_ms above_gap',mt)
p=col('pre_ticks',tr[2::3]);assert max(p)==13393127
def counts(L,hz=f,extra=0):
    due=tick(L,hz);s=due-tick(10,hz)
    t=[v+tick(extra,hz) for v in p]
    late=sum(v>s for v in t);miss=sum(max(v,s)+1>due for v in t)
    return late,late-miss,miss,round((s-max(t))*1000/hz,6),round((due-max(max(t),s)-1)*1000/hz,6)
selected=[1000,500,300,288,287,280,278,277,275,250,100]
out=[]
for L in range(10,1001):
    a,b,c,m,k=counts(L);lo=counts(L,low);hi=counts(L,high)
    out.append([L,a,b,c,m,k,lo[0],lo[2],hi[0],hi[2]])
save('sweep','lead_ms not_ready recovered buffered_miss min_ready_slack_ms min_buffered_slack_ms slow_not_ready slow_miss fast_not_ready fast_miss',out)
save('sensitivity','lead_ms extra_preparation_ms not_ready recovered buffered_miss min_ready_slack_ms min_buffered_slack_ms',[[l,b,*counts(l,f,b)] for l in selected for b in [0,1,2,5,10,12,15,20,25]])
save('thresholds','slot source_row pre_ticks min_staged_lead_ms min_buffered_lead_ms',[[i,order[i]['source_row'],v,round((v+tick(10,f))*1000/f,8),round((v+1)*1000/f,8)] for i,v in enumerate(p)])
sim=load('rtl/evidence/rtl_events.csv')
assert len(sim)==2816 and len(load('rtl/evidence/rtl_summary.csv'))==11
for j,x in enumerate(sim):
    L=selected[j//256];i=j%256;t=p[i];due=tick(L,f);a=due-tick(10,f);z=max(a,t)+1
    assert list(map(int,x.values()))==[L,i,t,a,due,z,int(order[i]['id']),int(z<=due)]
for L,x in zip(selected,load('rtl/evidence/rtl_summary.csv')):
    assert list(map(int,x.values()))==[L,256,*counts(L)[:3]]
assert counts(300)[:3]==(0,0,0) and counts(280)[:3]==(46,46,0)
assert counts(250)[:3]==(138,4,134) and counts(100)[:3]==(150,0,150)
fw=load('results/firmware.csv');assert len(fw)==32
assert sha('firmware_check/firmware.mem')=='b54e3b04d750b7931b0e8b33e0e7b122c06a32568932ebf2c052c42690ff0612'
for i,x in enumerate(fw):
    assert list(map(int,list(x.values())[:6]))==[i,i*228,i*228+227,228,228,228]
    stim=[]
    for v in range(i*228,i*228+228):
        z=cases[v];r=raw[int(order[v]['source_row'])]
        word=0 if int(r['premask']) else sum(g.index(int(r['n'+b]))<<(4*j) for j,b in enumerate(['00','01','10','11']))
        stim.append(' '.join(map(str,[(z>>(32*j))&0xffffffff for j in range(3)]+[z>>96,word]))+'\n')
    assert hashlib.sha256(''.join(stim).encode()).hexdigest()==x['stimulus_sha256']
print('PASS: raw + tags, board 768, simulated selector 2816, firmware functional checks 21888')
print('Measured:',mt,'\nLead / not ready / recover / miss / worst ready margin / worst buffered margin / bounds')
for L in selected:print(*out[L-10])
print('skip',sum(int(x['premask'])!=0 for x in raw),'max prep slot',p.index(max(p)))
if '--timing' in sys.argv:sys.exit()

# Full trajectories and original passive snapshots have to be identical.
import random
eq=load('control/inputs.csv');proof=load('control/proof.csv')
assert proof==load('data/baseline_proof.csv') and len(proof)==384
assert len(eq)==7296 and all(all(s[k]==v for k,v in r.items()) for s,r in zip(eq,raw))
assert len(set((x['seed'],x['profile'],x['turn'],x['cycle']) for x in eq))==7296
assert all(x['y0']==x['selected']==x['spec'] and x['h']=='0' for x in eq)
seeds=sorted({x['seed'] for x in eq});assert len(seeds)==48
ix={s:i for i,s in enumerate(seeds)}
assert all(n==152 for n in collections.Counter(x['seed'] for x in eq).values())
rng=random.Random(20261213)
reps=[[rng.randrange(48) for _ in range(48)] for i in range(10000)]
def plan(x,k):
    code=int(x['b'+k]);m=int(x['m'+k])
    assert int(x['premask'])&m==int(x['premask'])
    return [int(x['n'+format(code,'02b')]),8,16,12][m]
def model_path(r,code):
    v=[int(r['x'+str(i)]) for i in range(8)]
    for i in range(4):v[i]+=(code>>(1-i%2))&1
    if int(r['cycle'])==1:v[4:]=v[2:4]*2
    a,b,c=[v[i]-v[i+1] for i in (2,4,6)]
    if a*b>0 and a*c>0 and abs(a+b+c)>=24:return 0
    if max(v[:2])>=10 or (a*b>0 and max(sum(v[2::2]),sum(v[3::2]))>=39):return 0
    return 1
def ensemble(x,k):return not int(x['m'+k]) and model_path(x,int(x['b'+k]))
def changed(r,k):return (r['b'+k],r['m'+k])!=(r['b10'],r['m10'])
ls=[];stats=[]
for i in range(256):
    x=eq[int(order[i]['source_row'])]
    assert ensemble(x,'10')==(int(tr[3*i]['post_ticks'])>gap)
    assert ensemble(x,'20')==(int(tr[3*i+1]['pre_ticks'])>gap)
for k in ('500','300','280','250','100','50','20','10'):
    per=[0]*48;div=flip=redo=slow=0;pilot_recheck=pilot_slow=0
    for x in eq:
        assert plan(x,k)==int(x['y'+k])
        base=int(x['y0']);early=int(x['y'+k]);final=int(x['y10'])
        recheck=changed(x,k)
        assert (final if recheck else early)==final
        redo+=recheck;slow+=recheck and ensemble(x,'10')
        div+=early!=base;flip+=early!=final
        per[ix[x['seed']]]+=int(early!=base)-int(final!=base)
    for a,o in enumerate(order[:256]):
        x=eq[int(o['source_row'])]
        if changed(x,k):
            pilot_recheck+=1;pilot_slow+=int(tr[3*a]['post_ticks'])>gap
    diff=[100*sum(per[i] for i in b)/7296 for b in reps]
    ls.append([k,len(eq),redo,flip,div,round(100*div/7296,5),slow,7296+redo,pilot_recheck,pilot_slow])
    stats.append([k,round(sum(per)*100/7296,5),round(q(diff,.025),5),round(q(diff,.975),5)])
assert ls[-1][4]==7 and ls[-2][2:4]==[28,11] and ls[4][4]==111
save('cutoffs','early_ms n input_changes_to_10 plan_changes_to_10 different_from_full different_pct rechecks_ensemble_path single_policy_calls pilot_input_changes pilot_changes_with_direct_above_10ms',ls)
save('paired_seed','early_ms excess_disagreement_vs_10_pp lower_025_pp upper_975_pp',stats)
def routing(indices):
    hist=[0]*5;portable=0;regular=0;staged=0;ens=0;actual=0;skipped=0
    for i in indices:
        r=eq[i];bypass=int(r['premask'])!=0
        flags=[model_path(r,j) for j in range(4)] if not bypass else [0]*4
        hist[sum(flags)]+=1;ens+=sum(flags);skipped+=bypass
        regular+=4*(not bypass)
        # Gate only from the known prefix. Defer zero-ensemble cases to final direct selection.
        if any(flags):portable+=4;staged+=1
        else:
            portable+=int(r['m10'])==0
            assert not ensemble(r,'10')
        actual+=ensemble(r,'10')
    return [len(indices),skipped,*hist,regular,staged,portable,ens,actual]
route=[routing(range(7296)),routing(col('source_row',order[:256]))]
save('work','n skip_by_mask cases_0_ensemble cases_1_ensemble cases_2_ensemble cases_3_ensemble cases_4_ensemble full_scorings gated_staged_rows gated_scorings full_ensemble_paths direct_ensemble_paths',route)
print('Replayed trajectories match:',len(proof),'States:',len(eq))
for a,b in zip(ls,stats):print(a,b[1:])
print('WORK',route)
import paired
paired_n,paired_new=paired.run()
goals=json.loads((D/'goal.json').read_text(encoding='utf-8-sig'))
actual=dict(board_records=len(tr),firmware_model_outputs=sum(sum(col(k,fw)) for k in methods),simulated_selector_traces=len(sim),rtl_leads=len(selected),matched_trajectories=len(proof),paired_states=len(eq),passive_cutoffs=len(ls),ms_sweep_points=len(out),closed_loop_pairs=paired_n,new_rollouts=paired_new)
assert actual==goals['targets']
(R/'verified.json').write_text(json.dumps({'passed':True,'counts':actual,'raw_sha256':sha('data/result.log'),'firmware_sha256':sha('firmware_check/firmware.mem'),'control_sha256':sha('control/inputs.csv')},indent=2)+'\n')
print('GOAL VERIFIED. No physical runs added.')



