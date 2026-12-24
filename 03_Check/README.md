# 離線核對、重訓與模擬

[上一層](../README.md)　·　[離線導覽](../START_HERE.html)　·　[研究摘要](../AI_CONTEXT.md)

所有指令都從解壓後的 `TrafficAgent` 根目錄執行。Windows 可將 `python` 換成 `py -3.12`，macOS 或 Linux 可使用 `python3`。先選對應工作，無需一次裝齊全部工具。

## 1　核對交接資料

```sh
python -B 03_Check/verify.py
```

Python 3.10 以上即可。程式核對 SHA-256、來源指紋、KV260 校正和 256 列封包、8 個截點、384 組配對、RTL 重播以及報告用資料。完成時顯示 `PASS`。統計中間檔寫在暫存目錄。請保留斷言檢查，勿加 `-O`。若檔案有修改，請另解壓一份原始包驗算。

## 2　用正式權重推論或重訓

建議 Python 3.12，原實驗的 NumPy 版本為 2.3.5。請在自己的環境中執行。

```sh
python -m pip install numpy==2.3.5
python -B 03_Check/verify.py --model
python -B 03_Check/retrain.py --tree-only
python -B 03_Check/retrain.py
```

`--model` 以 7,296 筆歷史狀態逐一核對 4 組假設輸入，共 29,184 個候選值。正式執行有 1,553 筆可跳過備表，故實際需要 22,972 組。`--tree-only` 只重建 CART。完整重訓另建 3 個 Double DQN。輸出位於新的 `retrain_` 資料夾，檢查 `comparison.json` 的 `all_values_equal` 和各層誤差。不同平台的浮點運算可能有細微差異。原始模型保持不變。

## 3　重跑 SUMO

使用相容的 SUMO、libsumo 1.28.0 和 NumPy 2.3.5。若使用本機 SUMO，讓 `SUMO_HOME` 指向該版本安裝目錄。先測試單一情境，重算 19 次決策，核對車流路線、觀測、配時與延誤。該情境原始記錄含急煞警告，重播結果以最後的比對訊息為準。

```sh
python -m pip install libsumo==1.28.0
python -B 03_Check/sumo_sample.py
```

要重算整批資料時，從根目錄另開工作副本，依序執行下列指令。輸出名稱必須是新目錄。`closed.py` 讀取已核對的 `control/inputs.csv`，請先比對 `control_repeat` 中的內容。閉迴路會沿用決策完全相符的既有軌跡，其餘情境重新模擬。

```sh
cd 02_Research/competition_auto/lead_sweep_20261213
python -B controls.py --workers 2 --out control_repeat
python -B closed.py --workers 2 --out closed_repeat
```

## 4　硬體與報告重建

- [量測紀錄](../02_Research/competition_auto/kv_e2e_20261213/board/README.md) 保留原始封包與校正行。`measurements.txt` 擷取了 256 列 `E2E_ROW` 和 2 列 `CLOCK`。包內不含登入資訊、硬體編號、完整連線日誌與遠端燒錄入口。來源分析程式內的線材編號已移除。
- `lead_sweep_20261213/verify.py` 與 `kv_e2e_20261213/analyze.py` 是實驗室原始日誌分析流程，要求完整 `result.log`。組內驗算請執行上方第 1 項。這裡驗的是封包、校正與資料的一致性。原始日誌 SHA-256 為 `b370d13c349aa6576b2e8f49aeea1c9dd2d8534124a81dbeb91b72118ce405e9`。
- 在 `lead_sweep_20261213` 執行 `python -B rtl/run.py --verify rtl/evidence` 可單獨核對封存波形事件。重新跑 RTL 使用 Vivado XSim。建置 KV260 需對應的 Vivado 2025.2 及 MicroBlaze 工具鏈。板上數據可直接閱讀，組內研讀不需燒錄。
- [報告來源](../02_Research/competition_auto/writing_20261213/README.md) 列出 PDF、圖稿與錄影網頁的個別依賴。`FILES.csv` 是用途和來源索引。`SHA256.csv` 涵蓋除清單本身以外的交付檔案。

## 本層檔案

- [EVIDENCE.csv](EVIDENCE.csv)
- [FILES.csv](FILES.csv)
- [retrain.py](retrain.py)
- [SHA256.csv](SHA256.csv)
- [sumo_sample.py](sumo_sample.py)
- [verify.py](verify.py)
