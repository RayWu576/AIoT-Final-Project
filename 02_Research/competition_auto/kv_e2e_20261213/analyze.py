"""Validate a complete KV260 USB/JTAG result and reconstruct timing. No simulator logs accepted."""
import argparse,hashlib,csv,math,statistics,re
from pathlib import Path
D=Path(__file__).resolve().parent
METHODS=('direct','validate','four')
def demand(q,msg):
    if not q:raise ValueError(msg)
def unique(lines,pat):
    found=[m.groups() for s in lines if (m:=re.fullmatch(pat,s))]
    demand(len(found)==1,'Expected one record '+pat)
    return found[0]
def parse(log,folder=D):
    lines=[s.strip() for s in log.read_text(encoding='utf-8',errors='replace').splitlines()]
    mode,=unique(lines,r'E2E_ACTION=(pilot|full)')
    n={'pilot':256,'full':7296}[mode]
    # An exact byte-identified archived pilot failed FINDSTR /X on the LF-only Linux line.
    # Never relabel the original log. Keep requiring the end markers, data and checksums.
    if lines[-1:] == ['E2E_INCOMPLETE']:
        demand(hashlib.sha256(log.read_bytes()).hexdigest()=='b370d13c349aa6576b2e8f49aeea1c9dd2d8534124a81dbeb91b72118ce405e9','unexpected incomplete log')
        demand(mode=='pilot' and lines[-3:]==['E2E_REMOTE_OK mode=pilot trials=768','SSH_EXIT=0','E2E_INCOMPLETE'],'unexpected pilot tail')
        demand(b'E2E_REMOTE_OK mode=pilot trials=768\nSSH_EXIT=0\r\n' in log.read_bytes(),'not the verified LF issue')
        demand(lines.count('E2E_SHA256=26B5A3D574EC4F9565AF9915217241F272C3C9ACA2A427A8DA0EE14B7E7D9A75')==1,'delivery hash')
        print('Original pilot has verified LF/CRLF FINDSTR false negative. Rechecking original device data.')
    else:
        demand(lines[-1:]==['E2E_LOCAL_COMPLETE'] and lines.count('E2E_LOCAL_COMPLETE')==1 and 'E2E_INCOMPLETE' not in lines,'missing local completion')
    for key in ['E2E_ALIAS_OK' ,'E2E_COMPLETE trials='+str(n*3),'E2E_REMOTE_OK mode='+mode+' trials='+str(n*3),
                'SSH_EXIT=0']:
        demand(lines.count(key)==1,'Missing complete run: '+key)
    unique(lines,'E2E_PREFLIGHT_OK hw_server=[0-9]+ no_clients serial_required=REDACTED_DEVICE_ID')
    unique(lines,r'JTAG_TARGET .*/REDACTED_DEVICE_ID')
    dev,=unique(lines,r'JTAG_DEVICE (\S+) part=(?i:xck26(?:-sfvc784-2lv-c)?)')
    for k in ['E2E_PL_LOADING','E2E_PL_PROGRAMMED']: demand(lines.count(k+' '+dev)==1,'board programming')
    demand(not any(s.startswith(('E2E_STOP','E2E_FAIL','ERROR:','CRITICAL WARNING:')) for s in lines),'Hardware log contains warnings or errors')
    for name in ['host/measure.tcl','host/controller.tcl','images/e2e.bit','images/e2e.ltx']:
        raw=(folder/name).read_bytes()
        demand(lines.count(f'E2E_FILE {name} {len(raw)} {hashlib.sha256(raw).hexdigest()}')==1,'payload mismatch '+name)
    gap=int(unique(lines,'E2E_START mode='+mode+' rows='+str(n)+r' gap_ticks=(\d+)')[0])
    hz=[];rates=[]
    for tag in ['start','end']:
        delta,lo,hi,est=unique(lines,'CLOCK '+tag+r' delta=(\d+) min_us=(\d+) max_us=(\d+) estimated_hz=([0-9.]+)')
        delta,lo,hi=int(delta),int(lo),int(hi)
        demand(2000000<=lo<=hi<=6000000 and hi/lo<=1.03,'calibration interval')
        rates.extend([1e6*delta/hi,1e6*delta/lo])
        hz.append(2e6*delta/(lo+hi))
        demand(abs(hz[-1]-float(est))<.001,'calibration mismatch')
    demand(abs(gap-hz[0]/100)<=.501 and abs(hz[1]/hz[0]-1)<=.03 and min(rates)>=5000000 and max(rates)<=100000000,'gap or drift')
    f=statistics.mean(hz);flo=min(rates);fhi=max(rates)
    order=list(csv.DictReader((folder/'data/order.csv').open()))
    cases=[int(s,16) for s in (folder/'data/cases.mem').read_text().splitlines()]
    raw=[s.split() for s in lines if s.startswith('E2E_ROW ')]
    demand(len(raw)==n,'incomplete row count')
    res=[]
    for i,words in enumerate(raw):
        demand(len(words)==5 and int(words[1])==i,'wrong slot')
        o=order[i]; ref=cases[i]>>100
        demand(int(o['slot'])==i and int(o['id'])==ref%16,'manifest error')
        for j,s in enumerate(words[2:]):
            demand(re.fullmatch('[0-9a-fA-F]{24}',s),'invalid word')
            h,a,b=[int(s[k:k+8],16) for k in (0,8,16)]
            seq=3*i+1+(j-i)%3
            head=(seq<<16)|((ref>>4)<<10)|(j<<8)|((ref%16)*17)
            demand(head==h and (a==0)==(j==0) and 0<b<2**30 and a<2**30 and (j!=2 or b==1),'invalid record or mismatch '+str(i))
            if j==1:demand(a<gap+b,'unexpected ordering')
            # Table was pre-staged then released after compressed idle. Check if staging was feasible.
            prep_limit=(0,gap,.990*f)[j]
            under=(j!=2 or a<=.990*f)
            over=int(b>gap or not under)
            res.append(dict(slot=i,source_row=int(o['source_row']),seq=seq,method=METHODS[j],
                    recheck=int(o['recheck']),changed=int(o['changed']),plan_id=ref%16,
                    pre_ticks=a,post_ticks=b,pre_us=round(a*1e6/f,6),post_us=round(b*1e6/f,6),
                    post_fast_us=round(b*1e6/fhi,6),post_slow_us=round(b*1e6/flo,6),
                    pre_late=int(a>prep_limit),response_late=int(b>gap),schedule_miss=over,
                    outside_nominal_10ms=int(b>.01*f),threshold_uncertain=int(.01*flo<=b<=.01*fhi)))
    demand(sum(r['recheck'] for r in res)==84 and sum(r['changed'] for r in res)==33,'wrong update coverage')
    return mode,res,dict(hz_start=hz[0],hz_end=hz[1],hz_est=f,low=flo,high=fhi,gap=gap)
def summary(res):
    def pct(x,p):return sorted(x)[math.ceil(p*len(x))-1]
    rr=[]
    for name in METHODS:
        for label,fn in [('all',lambda r:True),('reuse',lambda r:not r['recheck']),('recheck',lambda r:r['recheck']),('changed',lambda r:r['changed'])]:
            data=[r for r in res if r['method']==name and fn(r)]
            ticks=[r['post_ticks'] for r in data];times=[r['post_us'] for r in data]
            rr.append(dict(method=name,group=label,n=len(data),p50_ticks=pct(ticks,.5),p99_ticks=pct(ticks,.99),max_ticks=max(ticks),
              p50_us=pct(times,.5),p99_us=pct(times,.99),max_us=max(times),p99_pre_us=pct([r['pre_us'] for r in data],.99),
              **{k:sum(r[k] for r in data) for k in ('pre_late','response_late','schedule_miss','outside_nominal_10ms','threshold_uncertain')}))
    return rr
def write(path,rr):
    with path.open('x',newline='') as t:
        w=csv.DictWriter(t,fieldnames=list(rr[0]),lineterminator='\n');w.writeheader();w.writerows(rr)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('log',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    mode,res,f=parse(a.log)
    rows=summary(res);a.out.mkdir(parents=True,exist_ok=False)
    for k,rr in [('trials',res),('summary',rows),('calibration',[f])]:write(a.out/(k+'.csv'),rr)
    print(mode,len(res),f)
    if mode=='pilot': print('Enriched sample. Do not report pilot rates as population estimates.')
    for r in rows:print(r)


