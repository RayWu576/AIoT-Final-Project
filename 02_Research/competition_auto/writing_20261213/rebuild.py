"""Validate a frozen TrafficAgent writing kit or rebuild its products offline.
Run python rebuild.py --help. No Vivado or board access is needed.
"""
from pathlib import Path
import csv,json,argparse,subprocess,sys,math,re,tempfile
ROOT=Path(__file__).resolve().parent
if not __debug__:raise SystemExit('Run without -O. Assertions are required.')
def load(path):
    return json.loads((ROOT/path).read_text(encoding='utf-8-sig'))
def rows(name):
    with (ROOT/'plots/data'/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
def run(script,*params):
    target=ROOT/script
    subprocess.run([sys.executable,'-B',str(target),*params],cwd=target.parent,check=True)
def tc(s):return f'{s//60:02}:{s%60:02}'
def check_times(data,n,seconds):
    assert len(data)==n
    t=0
    for i,row in enumerate(data,1):
        assert row['seconds']>0 and row['script'].strip()
        if 'i' in row:
            assert row['i']==i and row['start']==tc(t) and row['end']==tc(t+row['seconds'])
        t+=row['seconds']
    assert t==seconds
def proof():
    talk=load('deck/talk.json')
    rec=load('web/narration.json')
    check_times(talk,20,1200)
    check_times(rec,9,615)
    appendix=load('deck/references.json')
    assert appendix['i']==21 and appendix['appendix'] and len(appendix['text'])==12
    assert rec[0]['paperTitle']==talk[0]['text'][1]
    assert [x['name'] for x in rec[0]['authors']]==talk[0]['text'][3:6]
    assert [x['studentId'] for x in rec[0]['authors']]==talk[0]['text'][6:9]
    snap=load('web/snapshot.json')
    opts=load('diagrams/parameters.json')
    cuts={int(a['early_ms']):a for a in rows('cutoffs')}
    assert len(cuts)==len(snap['cutoffs'])==8
    for k,count,rate in snap['cutoffs']:
        z=cuts[k]
        assert int(z['different_from_full'])==count and int(z['n'])==7296
        assert abs(100*count/int(z['n'])-rate)<.000006 and float(z['different_pct'])==rate
    m3,m1=cuts[300],cuts[10]
    p=next(r for r in rows('paired_seed') if r['early_ms']=='300')
    assert abs(float(p['excess_disagreement_vs_10_pp'])-100*(int(m3['different_from_full'])-int(m1['different_from_full']))/7296)<.000006
    trials=rows('trials')
    assert len(trials)==768 and len({r['seq'] for r in trials})==768
    f=float(rows('calibration')[0]['hz_est'])
    assert opts['frequency_hz']==f
    measured={r['method']:r for r in rows('measured')}
    example=snap['example']
    case=load('deck/verifyModel/provenance.json')
    assert (case['slot'],case['source_row_zero_based'])==(224,4715)
    assert [case['ns_seconds_by_code'][code] for code in ('00','01','10','11')]==example['plans']
    assert (case['last_code'],case['last_occupancy_mask'])==('10',0)
    assert example['samples'][2]==[10,case['last_code'],case['ns_seconds_by_code']['10']]
    assert len(snap['bench'])==3 and snap['batchSize']==256
    assert all(len({z['plan_id'] for z in trials if int(z['slot'])==k})==1 for k in range(256))
    replay=rows('vehicle62')
    assert [int(z['h_ms']) for z in replay]==[300,10]
    assert all(int(z['vehicle'])==62 and z['route_sha']=='d0d692120fd138b3746a222c2d40d3240c96ff380edfeec3b3df93a53e5b18aa' for z in replay)
    assert [int(z['ns_next_s']) for z in replay]==example['replayGreen']==[11,13]
    assert [float(z['delay_s']) for z in replay]==example['vehicleDelay']==[0,0]
    assert [int(rows('closed_loop')[0][k]) for k in ('improved_at_10','worsened_at_10','unchanged')]==snap['scenarioCounts']==[118,114,152]
    for j,name in enumerate(['direct','validate','four']):
        group=[r for r in trials if r['method']==name]
        assert len(group)==256 and {int(r['slot']) for r in group}==set(range(256))
        peak=max(float(r['pre_us'])/1000 for r in group)
        times=sorted(float(r['post_us'])/1000 for r in group)
        observed=[peak,times[math.ceil(len(times)*.99)-1],sum(t>10 for t in times)]
        expected=[float(measured[name][k]) for k in ('pre_max_ms','post_p99_ms','above_gap')]
        assert expected==snap['bench'][j]
        assert all(abs(v-w)<.000001 for v,w in zip(observed,expected))
        trial=next(r for r in group if int(r['slot'])==case['slot'])
        assert int(trial['source_row'])==case['source_row_zero_based'] and int(trial['plan_id'])==5
        assert abs(float(trial['post_us'])/1000-example['post'][j])<.000001
        if name=='four':
            assert all(int(r['post_ticks'])==1 for r in group)
            assert abs(float(trial['pre_us'])/1000-example['prep'])<.000001
            ticks={int(r['slot']):int(r['pre_ticks']) for r in group}
    assert ticks=={int(r['slot']):int(r['pre_ticks']) for r in rows('thresholds')}
    assert max(ticks.values())==opts['pre_ticks']
    rtl={int(r['lead_ms']):r for r in rows('rtl_summary')}
    assert len(rtl)==len(snap['rtl'])==11
    for L,late,recovered,miss,a,b in snap['rtl']:
        D=round(L*f/1000)
        S=D-round(.01*f)
        ends=[max(P,S)+1 for P in ticks.values()]
        assert sum(P>S for P in ticks.values())==late and sum(R>D for R in ends)==miss
        assert late-miss==recovered and int(rtl[L]['n'])==256
        assert [int(rtl[L][k]) for k in ['not_staged_by_sample','recovered','deadline_misses']]==[late,recovered,miss]
        assert abs((S-max(ticks.values()))*1000/f-a)<.00001 and abs((D-max(ends))*1000/f-b)<.00001
    closed=rows('closed_loop')
    assert [[float(x[k]) for k in ['vehicles','mean300_s','mean10_s','delta_s','lower_s','upper_s']] for x in closed]==snap['delay']
    delay=next(x for x in closed if x['sample']=='all' and x['metric']=='network')
    assert float(delay['lower_s'])<0<float(delay['upper_s'])
    work,pilot=rows('work')
    for item,n,skip in [(work,'decisions','skip'),(pilot,'batchSize','batchSkip')]:
        assert (int(item['n']),int(item['skip_by_mask']))==(snap[n],snap[skip])
        assert int(item['full_scorings'])==4*(snap[n]-snap[skip])
    # The path labels were reconstructed offline. Check the reported direct
    # path counts against the 256 timed trials, not against all 7,296 states.
    paths={r['group']:r for r in rows('by_path') if r['method']=='direct'}
    labels=['occupancy','persistent','guarded_tree','ensemble']
    assert sum(int(paths[k]['n']) for k in labels)==snap['batchSize']
    assert sum(int(paths[k]['late']) for k in labels)==int(measured['direct']['above_gap'])
    assert int(paths['occupancy']['n'])==snap['batchSkip']
    assert int(paths['ensemble']['n'])==int(pilot['direct_ensemble_paths'])==int(paths['ensemble']['late'])
    macros={
        'TASampleN':f"{int(m3['n']):,}",'TAEarlyCount':m3['different_from_full'],'TALateCount':m1['different_from_full'],
        'TAEarlyRate':f"{float(m3['different_pct']):.3f}",'TALateRate':f"{float(m1['different_pct']):.3f}",
        'TADifference':f"{float(p['excess_disagreement_vs_10_pp']):.2f}",
        'TAPreMax':f"{max(ticks.values())*1000/f:.2f}",'TATickNs':f"{1e9/f:.2f}",
        'TAScores':f"{int(work['full_scorings'])/int(work['n']):.2f}",'TAJourneys':f"{int(delay['vehicles']):,}",
        'TADelay':f"{float(delay['delta_s'])*1000:.1f}",'TALower':f"{float(delay['lower_s'])*1000:.1f}",
        'TAUpper':f"{float(delay['upper_s'])*1000:.1f}"
    }
    tex='% Generated by rebuild.py --paper from plots/data. Rates are percentages without a percent sign.\n'+''.join(
        '\\newcommand{\\'+name+'}{'+v+'}\n' for name,v in macros.items())
    md=['# TrafficAgent 寫作索引','',
        '簡報、錄影和文章共用的數字都能從這裡追溯。路徑以本資料夾為準。逐頁來源保留實驗專案的原始相對路徑。','',
        '| 主題 | 簡報頁碼 | 錄影場次 | 圖檔與資料 |','|---|---:|---:|---|',
        '| 既有的號誌控制研究 | 2 | 1 | [IntelliLight，KDD 2018](https://doi.org/10.1145/3219819.3220096) |',
        '| 北上車與最後取樣 | 3、5–6 | 2–3 | [路口樣本](web/snapshot.json) · [時間軸](diagrams/Cycle_timeline.pdf) |',
        '| 系統架構與軟硬體分工 | 4、13 | — | [可編輯架構圖](deck/TrafficAgent_Framework.drawio) · [實驗環境圖](deck/TrafficAgent_Experiment.drawio) · [架構導讀](deck/README.md) |',
        '| CART、Double DQN 與推論規則 | 7–9 | — | [訓練說明](deck/verifyModel/README.md) · [模型與程式來源](deck/verifyModel/provenance.json) |',
        '| 北上車案例的 Q 值差、方向對調與候選表 | 10–11 | 4 | [8 次單向推論](deck/verifyModel/sample224.csv) · [重算程式](deck/verifyModel/replay.py) |',
        '| 優先規則與備表成本 | 12、20 | 4、7、9 | [決策及候選計算次數](plots/data/work.csv) |',
        '| 末段選取與寫入 | 13、16–17 | 6–7、9 | [板上時脈](plots/data/calibration.csv) · [逐筆計時](plots/data/trials.csv) |',
        '| 取樣時間與配時差異率 | 14 | 5 | [圖](plots/figures/01_cutoff.pdf) · [8 個截點](plots/data/cutoffs.csv) · [區間](plots/data/paired_seed.csv) |',
        '| 3 種方法的板上延遲與推論路徑 | 15–18 | 6–7 | [768 筆量測](plots/data/trials.csv) · [分位數](plots/data/measured.csv) · [按路徑分組](plots/data/by_path.csv) |',
        '| 取樣時間與車輛延誤 | 19 | 8 | [圖](plots/figures/03_delay.pdf) · [閉迴路](plots/data/closed_loop.csv) · [北上車](plots/data/vehicle62.csv) |',
        '| 結論與未來工作 | 20 | 9 | [量測範圍與未來工作](README.md) · [案例與結果彙整](web/snapshot.json) |',
        '','## 補充電路資料','',
        '以下為 RTL 時序模擬，保留供論文查核，與簡報第 13、16–18 頁的 KV260 板上量測分開。','',
        '- [資料路徑](diagrams/Selector_datapath.pdf) · [時脈](diagrams/Clock_edges.pdf) · [逐個 clock cycle 的紀錄](diagrams/rtl/edge_trace.csv)',
        '- [時序重播圖](plots/figures/02_timing.pdf) · [11 組不同的提前量](plots/data/rtl_summary.csv)',
        '','## 可引用的 LaTeX 數字','','在前言放入 '+chr(96)+r'\input{numbers}'+chr(96)+'。百分比只含數值。區間下界帶負號，請放在數學模式內。','',
        '| 指令 | 目前值 |','|---|---:|']
    md+=[f'| {chr(96)}\\{k}{chr(96)} | {v} |' for k,v in macros.items()]
    md+=['','## 逐頁查核','','各頁列出原始實驗名稱及數字來源。寫作包提供報告使用的數表，其餘資料可依原始專案路徑回查。','']
    for a in talk:
        md+=['### %02d　%s–%s　%s'%(a['i'],a['start'],a['end'],a['zh']),'',a['source'],'']
    md+=['### 21　參考文獻（討論用附錄）','','[4 筆研究文獻](deck/references.json) 對應號誌控制、CART、Double DQN 及 SUMO。','']
    return {'numbers.tex':tex,'Evidence.md':'\n'.join(md)}
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for flag in ['paper','all']:
        parser.add_argument('--'+flag,action='store_true',help='Regenerate '+('the LaTeX numbers and evidence index' if flag=='paper' else 'all derivatives except the live deck and the edited paper text'))
    args=parser.parse_args()
    for name,value in proof().items():
        file=ROOT/name
        if args.paper or args.all:file.write_text(value,encoding='utf-8',newline='\n')
        else:assert file.read_text(encoding='utf-8-sig')==value, name+' stale. Use --paper'
    if args.all:
        for script in ['diagrams/build.py','plots/build_plots.py','web/build.py','script/build_scripts.py']:run(script)
    run('deck/verifyModel/replay.py')
    run('diagrams/verify.py')
    with tempfile.TemporaryDirectory() as folder:
        f=Path(folder)/'studio.html'
        run('web/build.py','--out',str(f))
        assert f.read_bytes()==(ROOT/'web/TrafficAgent_Studio.html').read_bytes(),'Run web/build.py to refresh the recording.'
    paper=(ROOT/'TrafficAgent_Draft.tex').read_text(encoding='utf-8-sig')
    for ref in re.findall(r'\\(?:input|includegraphics)(?:\[[^]]*\])?\{([^}]+)\}',paper):
        assert (ROOT/(ref if ref.endswith('.pdf') else ref+'.tex')).is_file(),ref
    assert set(re.findall(r'\\TA[A-Za-z]+',paper))<=set(re.findall(r'\\TA[A-Za-z]+',(ROOT/'numbers.tex').read_text(encoding='utf8')))
    print('PASS. 20 slides + 1 appendix / 1200 s, 9 scenes / 615 s, case 224, 768 pilot rows, 4 direct paths, 8 cutoffs, 2816 RTL replay events, 4 paired summaries.')
if __name__=='__main__':main()
