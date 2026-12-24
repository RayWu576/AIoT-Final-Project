"""重跑 1 個 SUMO 情境，並比對完整觀測軌跡下的 19 筆控制輸入。"""
from pathlib import Path
import csv, sys, tempfile
if not __debug__:
    raise SystemExit('請保留 Python 斷言檢查。')
sys.dont_write_bytecode = True
AUTO=Path(__file__).resolve().parents[1]/'02_Research/competition_auto'
sweep=AUTO/'lead_sweep_20261213'
sys.path.insert(0,str(sweep))
try:
    import controls
except ModuleNotFoundError as err:
    raise SystemExit('缺少模組 '+str(err.name)+'。請參閱 03_Check/README.md 的 SUMO 環境說明。') from err
with (sweep/'control/inputs.csv').open(encoding='utf-8-sig',newline='') as fd:
    table=csv.reader(fd)
    header=next(table)
    orig=[next(table) for _ in range(19)]
seed,profile,turn=orig[0][:3]
print(f'重新模擬 1 個情境。seed={seed}, profile={profile}, turn={turn}')
with tempfile.TemporaryDirectory() as temp:
    # 同時讀取原始場景和權重，需求檔寫到臨時目錄。
    controls.study.D=Path(temp)
    (Path(temp)/'runs').mkdir()
    rows,summary=controls.job((int(seed),profile,int(turn)))
assert len(rows)==19
for n,(row,expected) in enumerate(zip(rows,orig),1):
    assert len(row)==len(header)
    for key,x,y in zip(header,row,expected):
        if str(x)!=y:
            raise SystemExit(f'第 {n} 次決策欄位 {key} 差異。重算 {x}，參考 {y}。')
with (sweep/'control/proof.csv').open(encoding='utf-8-sig',newline='') as fd:
    proof=csv.reader(fd)
    next(proof)
    ref=next(proof)
assert list(map(str,summary[:6]))==ref[:6] and abs(float(summary[6])-float(ref[6]))<1e-6
print('PASS　19 筆決策全部符合。路線、觀測雜湊、配時和延誤一致。')

