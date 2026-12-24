"""Descriptive paired traffic results. Standard library. Seed is the resampling unit."""
import csv,random,collections,math,sys
from pathlib import Path
D=Path(__file__).resolve().parent
def read(path):
    with (D/path).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def tag(r):return (r['seed'],r['profile'],r['turn'])
def run():
    old={(tag(r),r['h']):r for r in read('data/prior_runs.csv')}
    keys=sorted(k for k,h in old if h=='0')
    assert len(old)==1920 and len(keys)==384
    for r in read('control/proof.csv'):
        assert all(old[tag(r),'0'][col]==val for col,val in r.items())
    eq={(tag(r),r['cycle']):r for r in read('control/inputs.csv')}
    prior={(tag(r),r['v']):r for r in read('data/prior_targets.csv')}
    rows=read('closed/runs.csv');vrows=read('closed/targets.csv')
    new={(tag(r),r['h']):r for r in rows}
    cars={(tag(r),r['h'],r['v']):float(r['delay']) for r in vrows}
    assert len(new)==len(rows)==768 and len(vrows)==len(cars)==968 and len(prior)==484
    hist=read('closed/states.csv');states={(tag(r),r['h'],r['cycle']):r for r in hist}
    fresh=sum(r['source']!='0' for r in rows)
    assert len(hist)==len(states)==fresh*19
    warn=collections.Counter((tag(r),r['h']) for r in read('closed/braking.csv'))
    basewarn=collections.Counter(tag(r) for r in read('data/prior_braking.csv') if r['source']=='0')
    for (k,h),r in new.items():
        assert h in ['300','10'] and r['source'] in ['0',h]
        base=old[k,'0']
        assert r['route_sha']==base['route_sha'] and r['n']==base['n']
        assert abs(float(r['delay'])-float(r['stopped'])-float(r['insertion']))<1e-6
        assert r['collisions']==r['teleports']=='0'
        assert int(r['warnings'])==(warn[k,h] if r['source']!='0' else basewarn[k])
        reused=all(eq[k,str(i)]['y'+h]==eq[k,str(i)]['y0'] for i in range(1,20))
        assert reused==(r['source']=='0')
        if reused:assert all(r[j]==v for j,v in base.items() if j!='h')
        if h=='10':assert all(r[j]==v for j,v in old[k,h].items() if j!='source')
        plan=r['plans'].split();assert plan[0]=='12' and len(plan)==20
        for i in range(1,20):
            z=eq[k,str(i)] if reused else states[k,h,str(i)]
            assert z['selected']==plan[i]==z['y'+h]
            assert int(plan[i])==[int(z['n'+format(int(z['b'+h]),'02b')]),8,16,12][int(z['m'+h])]
    assert all(abs(cars[k,'10',v]-float(z['w10']))<1e-7 for (k,v),z in prior.items())
    seeds=sorted(set(k[0] for k in keys));assert len(seeds)==48
    rng=random.Random(20261213)
    reps=[[rng.randrange(48) for j in range(48)] for i in range(10000)]
    records=[]
    for sub in ['all','no_braking_either']:
        take={k for k in keys if sub=='all' or all(new[k,h]['warnings']=='0' for h in ('300','10'))}
        for metric in ['network','first']:
            if metric=='network':
                pairs=[(k[0],int(new[k,'300']['n']),float(new[k,'300']['delay']),float(new[k,'10']['delay'])) for k in sorted(take)]
            else:
                pairs=[(k[0],1,cars[k,'300',v],cars[k,'10',v]) for k,v in prior if k in take]
            d=[round(a-b,8) for _,n,a,b in pairs];n=sum(y[1] for y in pairs)
            numer=[sum(t for y,t in zip(pairs,d) if y[0]==s) for s in seeds];denom=[sum(y[1] for y in pairs if y[0]==s) for s in seeds]
            vals=sorted(sum(numer[i] for i in row)/den for row in reps if (den:=sum(denom[i] for i in row)))
            records.append([sub,metric,len(pairs),n,*(round(x,8) for x in [sum(y[2] for y in pairs)/n,sum(y[3] for y in pairs)/n,sum(d)/n,vals[math.ceil(.025*len(vals))-1],vals[math.ceil(.975*len(vals))-1]]),sum(t>0 for t in d),sum(t<0 for t in d),sum(t==0 for t in d)])
    with (D/'results/closed_loop.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('sample metric pairs vehicles mean300_s mean10_s delta_s lower_s upper_s improved_at_10 worsened_at_10 unchanged'.split());w.writerows(records)
    print('CLOSED LOOP: fresh runs',fresh,'verified path reuses',768-fresh)
    for z in records:print(z)
    return len(keys),fresh
if __name__=='__main__':run()

