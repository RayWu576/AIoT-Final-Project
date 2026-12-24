"""Compose an offline visual talk. Python 3.10+ with standard library only.
  python build.py                             # use the included checked snapshot
  python build.py --refresh ../.../lead_sweep_20261213  # rebuild data from experiment
"""
import argparse,csv,json,hashlib,re
from pathlib import Path
D=Path(__file__).resolve().parent
def collect(root):
    def read(p):
        with (root/p).open(encoding="utf-8-sig") as f:return list(csv.DictReader(f))
    flags=json.loads((root/'results/verified.json').read_text(encoding="utf-8-sig"))
    assert flags['passed'] and hashlib.sha256((root/'control/inputs.csv').read_bytes()).hexdigest()==flags['control_sha256']
    row=4715
    m=read('control/inputs.csv')[row]
    def matched(x):return all(x[t]==m[t] for t in ('seed','profile','turn'))
    p=next(x for x in read('control/proof.csv') if matched(x))
    car=next(x for x in read('data/prior_targets.csv') if matched(x) and x['cycle']==m['cycle'])
    b=[x for x in read('data/trials.csv') if int(x['source_row'])==row]
    # Route regenerated from the frozen stream and matched to the original SHA-256.
    assert p['route_sha']=='d0d692120fd138b3746a222c2d40d3240c96ff380edfeec3b3df93a53e5b18aa'
    assert (car['v'],car['axis'])==('62','0') and abs(float(car['lead_ms'])-17.0446653)<1e-6
    assert [int(m[k]) for k in ('n00','n01','n10','n11')]==[11,9,13,12]
    assert [int(m[k]) for k in ('b300','b20','b10','bits','m300','m20','m10','mask')]==[0,0,2,2,0,0,0,0]
    assert all(x['slot']=='224' for x in b) and len(b)==3
    ex={'lead':float(car['lead_ms']),'plans':[int(m['n'+format(j,'02b')]) for j in range(4)],'samples':[],'prep':float(b[2]['pre_us'])/1000,'post':[float(x['post_us'])/1000 for x in b]}
    for t in (300,20,10,0):
        value=int(m['b'+str(t)] if t else m['bits']);g=int(m['y'+str(t)])
        assert g==ex['plans'][value]
        ex['samples'].append([t,format(value,'02b'),g])
    def columns(x,keys):return [float(x[k]) for k in keys.split()]
    cc=[columns(x,'early_ms different_from_full different_pct') for x in read('results/cutoffs.csv')]
    mm=[columns(x,'pre_max_ms post_p99_ms above_gap') for x in read('results/measured.csv')]
    sw={x['lead_ms']:x for x in read('results/sweep.csv')}
    rtl=[]
    for r in read('rtl/evidence/rtl_summary.csv'):
        k=r['lead_ms']
        vals=columns(r,'not_staged_by_sample recovered deadline_misses')
        assert vals==columns(sw[k],'not_ready recovered buffered_miss')
        rtl.append([int(k)]+vals+columns(sw[k],'min_ready_slack_ms min_buffered_slack_ms'))
    cl=[columns(x,'vehicles mean300_s mean10_s delta_s lower_s upper_s') for x in read('results/closed_loop.csv')]
    assert len(cc)==8 and len(rtl)==11 and len(cl)==4 and len(mm)==3
    network=read('results/closed_loop.csv')[0]
    assert network['sample']=='all' and network['metric']=='network'
    totals=[int(network[k]) for k in ('improved_at_10','worsened_at_10','unchanged')]
    assert sum(totals)==int(network['pairs'])==384
    drivers=[z for z in read('closed/targets.csv') if matched(z) and z['v']==car['v']]
    runs=[z for z in read('closed/runs.csv') if matched(z)]
    assert len(drivers)==len(runs)==2 and all(z['route_sha']==p['route_sha'] for z in runs)
    ex['vehicleDelay']=[float(next(z['delay'] for z in drivers if int(z['h'])==h)) for h in (300,10)]
    ex['replayGreen']=[int(next(z['plans'] for z in runs if int(z['h'])==h).split()[int(m['cycle'])]) for h in (300,10)]
    assert ex['vehicleDelay']==[0,0] and ex['replayGreen']==[11,13]
    trials=read('data/trials.csv')
    sets={z['slot'] for z in trials}
    assert len(trials)==768 and len(sets)==256
    for slot in sets:
        group=[z for z in trials if z['slot']==slot]
        assert {z['method'] for z in group}=={'direct','validate','four'} and len({z['plan_id'] for z in group})==1
    work=read('results/work.csv')
    assert [[int(x[k]) for k in ('n','skip_by_mask','full_scorings')] for x in work]==[[7296,1553,22972],[256,60,784]]
    return {'decisions':int(work[0]['n']),'skip':int(work[0]['skip_by_mask']),'batchSkip':int(work[1]['skip_by_mask']),'example':ex,'cutoffs':cc,'bench':mm,'rtl':rtl,'delay':cl,'scenarioCounts':totals,'batchSize':len(sets)}
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--refresh',type=Path);ap.add_argument('--out',type=Path,default=D/'TrafficAgent_Studio.html');a=ap.parse_args()
    if a.refresh:(D/'snapshot.json').write_text(json.dumps(collect(a.refresh),indent=2),encoding='utf8')
    if not (D/'studio.html.in').exists():raise SystemExit()
    s=(D/'studio.html.in').read_text(encoding='utf-8-sig')
    for key,name in [('CONTENT','narration.json'),('DATA','snapshot.json')]:
        obj=json.loads((D/name).read_text(encoding='utf-8-sig'))
        if key=='CONTENT':
            assert len(obj)==9 and sum(x['seconds'] for x in obj)==615
            first=obj[0]
            assert first['group']==13 and len(first['authors'])==3 and first['paperTitle'].strip()
            assert all(a['name'].strip() and re.fullmatch(r'[0-9]{10}',a['studentId']) for a in first['authors'])
            assert len(set(a['studentId'] for a in first['authors']))==3
            assert first['marks']==[0,15,29,40] and first['seconds']==57
            for c in obj:
                marks=c['marks']
                assert c['section'] and c['label'] and c['title']
                assert marks[0]==0 and marks[-1]<c['seconds'] and marks==sorted(set(marks))
                assert len(marks)==len(re.split(r'\n\s*\n', c['script']))
        if key=='DATA':
            obj={k:v for k,v in obj.items() if k!='rtl'}
            obj['example']={k:v for k,v in obj['example'].items() if k not in ('row','slot','seed','route_sha256')}
        token='@@'+key+'@@'
        assert s.count(token)==1
        s=s.replace(token,json.dumps(obj,ensure_ascii=False,separators=(',',':')).replace('</','<\\/'))
    assert not re.search(r'(?i)\b(?:src|href)\s*=\s*["\x27](?:https?:|//)',s)
    a.out.write_text(s,encoding='utf-8',newline='\n')
    print('Saved',a.out.name,'bytes',a.out.stat().st_size)

