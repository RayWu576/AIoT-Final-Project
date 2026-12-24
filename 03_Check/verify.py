"""TrafficAgent 組內資料核對。預設用 Python 3.10+ 標準函式庫。加上 --model 後，使用 NumPy 重算每個狀態的 4 個候選。"""
import argparse, collections, csv, hashlib, json, re, shutil, statistics, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOME = HERE.parent
C = HOME/'02_Research/competition_auto'
S = C/'lead_sweep_20261213'
K = C/'kv_e2e_20261213'
W = C/'writing_20261213'
F = C/'short_lead_20261213/frozen'
if not __debug__:
    raise SystemExit("請使用 python -B verify.py，保留 assert 檢查。")
sys.dont_write_bytecode = True

def data(f):
    with f.open(encoding='utf-8-sig', newline='') as fd:
        return list(csv.DictReader(fd))

def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()

def run(path, *args):
    res = subprocess.run([sys.executable,'-B','-X','utf8',str(path),*args],cwd=path.parent,encoding='utf8',errors='replace',capture_output=True)
    if res.returncode:
        raise SystemExit(res.stdout + '\n' + res.stderr)

def files():
    entries = data(HERE/'SHA256.csv')
    folders = set()
    for entry in entries:
        name=entry['path']
        path=(HOME/name).resolve()
        assert HOME in path.parents and path.is_file(), '缺檔或路徑錯誤 '+name
        assert sha(path)==entry['sha256'], '檔案內容變動 '+name
        folders.update([a for a in path.parents if a==HOME or HOME in a.parents])
    assert all((dir/'README.md').is_file() for dir in folders)
    print(f'通過　{len(entries)} 個檔案的 SHA-256 與 {len(folders)} 層目錄的 README。')
    source=json.loads((W/'deck/verifyModel/provenance.json').read_bytes())
    for name,val in source['source_sha256'].items():
        path=C/name
        if name=='timing_sensitivity/README.md':
            path=path.with_name('README.source.md')
        assert sha(path)==val,name
    assert sha(K/'firmware/firmware.mem')==source['firmware_image_sha256']
    assert sha(W/'deck/verifyModel/weights.json')==source['weights_sha256']
    print('通過　正式權重、韌體映像與案例來源指紋。')

def timing():
    # 直接解析 256 列原始 16 進位封包，每列包含 3 種排程的輸出與計時。
    raw=(K/'board/measurements.txt').read_text(encoding='ascii').splitlines()
    cal=data(K/'board/calibration.csv')[0]
    frequencies=[]
    for tag in ('start','end'):
        line,=[z for z in raw if z.startswith('CLOCK '+tag+' ')]
        diff,lo,hi=map(int,re.findall(r'=(\d+)',line)[:3])
        f=2e6*diff/(lo+hi)
        assert f==float(cal['hz_'+tag])
        frequencies.append(f)
    hz=statistics.mean(frequencies)
    gap=round(frequencies[0]/100)
    assert float(cal['hz_est'])==hz and gap==int(cal['gap'])
    rows=[x.split() for x in raw if x.startswith('E2E_ROW ')]
    tr=data(K/'board/trials.csv')
    order=data(K/'data/order.csv')
    inputs=data(K/'data/inputs.csv')
    assert len(order)==len(inputs)==7296 and len(rows)==256 and len(tr)==768
    assert sorted(int(q['source_row']) for q in order)==list(range(7296))
    assert tr==data(S/'data/trials.csv')==data(W/'plots/data/trials.csv')
    assert order==data(S/'data/order.csv') and inputs==data(S/'data/inputs.csv')
    methods=['direct','validate','four']
    late=[0,0,0]
    for i,row in enumerate(rows):
        _,idx,*parts=row
        assert int(idx)==i and len(parts)==3 and int(order[i]['slot'])==i
        inp=inputs[int(order[i]['source_row'])]
        for j,z in enumerate(parts):
            assert re.fullmatch(r'[A-Fa-f0-9]{24}',z)
            h,t,u=[int(z[k:k+8],16) for k in (0,8,16)]
            r=tr[i*3+j]
            seq=i*3+1+(j-i)%3
            tag=int(order[i]['recheck'])+2*int(order[i]['changed'])
            plan=int(order[i]['id'])
            assert [12,16,8,14,10,13,11,15,9][plan]==int(inp['y10'])
            assert h==((seq<<16)|(tag<<10)|(j<<8)|plan*17)
            assert r['method']==methods[j] and r['source_row']==order[i]['source_row']
            assert [int(r[k]) for k in ('slot','seq','plan_id','pre_ticks','post_ticks')]==[i,seq,plan,t,u]
            assert (j!=2 or u==1) and int(r['response_late'])==(u>gap)
            late[j]+=int(u>gap)
    assert late==[147,150,0]
    prep=max(int(q['pre_ticks']) for q in tr if q['method']=='four')*1000/hz
    assert round(prep,2)==277.58
    print(f'通過　KV260 共 768 次量測。3 組逾時 {late}。最長備表 {prep:.2f} ms。')

def samples(reinfer):
    q=data(S/'control/inputs.csv')
    assert len(set((x['seed'],x['profile'],x['turn'],x['cycle']) for x in q))==len(q)==7296
    assert len(data(S/'control/proof.csv'))==384
    summary=data(S/'results/cutoffs.csv')
    assert summary==data(W/'plots/data/cutoffs.csv') and len(summary)==8
    assert all(x['y0']==x['selected']==x['spec'] for x in q)
    diff={}
    for row in summary:
        k=row['early_ms']
        for x in q:
            mask=int(x['m'+k])
            candidate=int(x['n'+format(int(x['b'+k]),'02b')])
            assert int(x['y'+k])==[candidate,8,16,12][mask]
        diff[k]=sum(x['y'+k]!=x['y0'] for x in q)
        assert diff[k]==int(row['different_from_full'])
        assert abs(diff[k]*100/len(q)-float(row['different_pct']))<0.000006
    assert [diff[t] for t in ('300','100','10')]==[335,111,7]
    skip=sum(int(x['premask'])!=0 for x in q)
    assert skip==1553 and (len(q)-skip)*4==22972
    assert int(data(S/'results/work.csv')[0]['full_scorings'])==22972
    print('通過　7,296 筆決策的 8 個截點與占用規則。300、100、10 ms 的差異筆數為 335、111、7。')
    if reinfer:
        sys.path.insert(0,str(F/'occupancy_20261212'))
        from policy import np,command
        base=np.array([[int(x['x'+str(i)]) for i in range(8)] for x in q],dtype=int)
        first=np.array([x['cycle']=='1' for x in q])
        for bits in ('00','01','10','11'):
            X=base.copy()
            X[:,:4]+=np.array([int(v) for v in bits*2])
            X[first,4:]=np.tile(X[first,2:4],(1,2))
            actual=command(X,np.zeros((len(q),4)),'H')
            assert np.array_equal(actual,[int(x['n'+bits]) for x in q]),bits
        print('通過　以正式 CART 與 3 組 Double DQN 重算 7,296 × 4 個候選值，全部相符。')

def replay():
    # 重算閉迴路統計時只寫入作業系統的臨時目錄。
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        (d/'results').mkdir()
        shutil.copyfile(S/'paired.py',d/'paired.py')
        for place in ('control','data','closed'):
            (d/place).mkdir()
            for f in (S/place).glob('*.csv'):
                shutil.copyfile(f,d/place/f.name)
        run(d/'paired.py')
        assert data(d/'results/closed_loop.csv')==data(S/'results/closed_loop.csv')==data(W/'plots/data/closed_loop.csv')
    print('通過　384 組閉迴路配對、車均延誤及依種子重抽樣的區間。')
    run(S/'rtl/run.py','--verify','evidence')
    run(W/'rebuild.py')
    print('通過　2,816 筆 RTL 重播紀錄、北上車案例、報告數表、20 頁主講、1 頁附錄和 9 幕錄影網頁。')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--model',action='store_true',help='加做 NumPy 全資料候選推論')
    opts=ap.parse_args()
    files()
    timing()
    samples(opts.model)
    replay()
    print('PASS')

