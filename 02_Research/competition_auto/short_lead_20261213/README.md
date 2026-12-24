# SUMO 場景與固定策略

[上一層](../README.md)　·　[離線導覽](../../../START_HERE.html)　·　[研究摘要](../../../AI_CONTEXT.md)

`micro.py` 控制路口並產生 4 個偵測組合。`events10.py` 依車輛進出時間更新偵測器。`study.py` 設計閉迴路測試。`design50.json` 沿用種子清單，正式模擬步長為 10 ms。

`snap10` 是板上重播的來源。`final10` 是先前建立、在正式研究中重用的基準與軌跡。比較 300 ms 和 10 ms 時，請讀 [完整 8 個截點](../lead_sweep_20261213/control/README.md) 和 [最新閉迴路結果](../lead_sweep_20261213/closed/README.md)。`cpu` 只保留開發主機的規格紀錄。

## 往下查找

| 資料夾 | 用途 |
| --- | --- |
| [cpu/](cpu/README.md) | 第 13 頁 CPU 型號的來源。 |
| [final10/](final10/README.md) | 前期同批軌跡為正式比較提供基準及重播對照。 |
| [frozen/](frozen/README.md) | 重跑本研究時要保留的路口、配時規則和訓練參數。 |
| [snap10/](snap10/README.md) | 檢視偵測值或配時在取樣前後的變化。 |

## 本層檔案

- [capture.py](capture.py)
- [design50.json](design50.json)
- [events10.py](events10.py)
- [micro.py](micro.py)
- [study.py](study.py)
