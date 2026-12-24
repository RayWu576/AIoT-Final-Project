# 取樣時機與期限比較

[上一層](../README.md)　·　[離線導覽](../../../START_HERE.html)　·　[研究摘要](../../../AI_CONTEXT.md)

這是報告主要數據的查找入口。先開 `results/`，再依問題查看 `control/` 的固定車流比較、`closed/` 的 SUMO 閉迴路或 `data/` 的 KV260 實測。`rtl/` 是另一項時序模擬，應分開解讀。

倒數到切換的時間分成 2 個量。`L` 決定何時開始準備候選表，`h` 決定何時取最後的偵測值。調小 `h` 能納入較晚進入的車輛，也會縮短最後寫入配時的時間。

[補充實驗報告](KV260_LeadSweep.pdf) 收錄不同提前量的分析。`verify.py` 保留原始硬體日誌查核條件，組員請改從 [離線驗算](../../../03_Check/README.md) 執行。

## 往下查找

| 資料夾 | 用途 |
| --- | --- |
| [closed/](closed/README.md) | 配時實際回饋到 SUMO，逐組比較延誤和警告。 |
| [control/](control/README.md) | 同一筆車流有 8 個取樣時點及完整觀測基準。 |
| [data/](data/README.md) | 查板上配對、前次閉迴路結果與可重用的軌跡。 |
| [figures/](figures/README.md) | 補充觀測截止、提前量與暫存式選擇器的圖。 |
| [firmware_check/](firmware_check/README.md) | 由指令模型核對韌體操作，硬體耗時以實測為準。 |
| [reference/](reference/README.md) | 交叉核對韌體與電路實作。 |
| [results/](results/README.md) | 優先讀 cutoffs、work、measured 和 closed_loop。 |
| [rtl/](rtl/README.md) | 以不同到達時點檢查先收到的資料能否暫存。 |

## 本層檔案

- [closed.py](closed.py)
- [controls.py](controls.py)
- [figures.py](figures.py)
- [goal.json](goal.json)
- [KV260_LeadSweep.pdf](KV260_LeadSweep.pdf)
- [paired.py](paired.py)
- [report.py](report.py)
- [verify.py](verify.py)
