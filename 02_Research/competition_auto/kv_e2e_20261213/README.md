# KV260 板上延遲實驗

[上一層](../README.md)　·　[離線導覽](../../../START_HERE.html)　·　[研究摘要](../../../AI_CONTEXT.md)

**簡報的 KV260 延遲實驗從這裡開始。** 先開 `board/summary.csv` 比較 3 種方法的逾時筆數，再用 `board/trials.csv` 和 `data/order.csv` 追溯同一筆輸入。測試選取 28 筆偵測值改變和 228 筆維持原值的車流，讓每種方法都跑相同的 256 筆。這組測資與完整的 7,296 次車流決策用途不同。

MicroBlaze 在 KV260 的 FPGA 邏輯內執行配時計算，電路在最後輸入可讀時開始計時，到配時寫入板上暫存器為止。流程不需 ARM 或 Linux。先讀 `rtl/measure.sv` 掌握計時邊界，再讀 `firmware/src` 和 `rtl/engine.sv` 對照軟硬體分工。`analyze.py` 依原始量測紀錄和映像檔驗證資料來源，研讀結果可直接使用 CSV。

`KV260_Pilot.pdf` 補充量測設計。保留 `analyze.py` 供研讀封包規格，完整硬體連線日誌留在實驗室。組員可用 [離線核對程式](../../../03_Check/verify.py) 直接解析 `board/measurements.txt`。

## 往下查找

| 資料夾 | 用途 |
| --- | --- |
| [board/](board/README.md) | 計時封包、768 筆量測、依推論路徑分類及時脈校準。 |
| [data/](data/README.md) | 將 7,296 筆來源狀態對應到實際測試順序。 |
| [firmware/](firmware/README.md) | 追蹤處理器如何讀資料、推論、備表。 |
| [host/](host/README.md) | 讀取板上計數器和校準時脈的 Tcl 程式片段。 |
| [images/](images/README.md) | 對應板測版本的位元流和探針配置，研讀時無需下載到板子。 |
| [reports/](reports/README.md) | 查資源、時序、布線與設計檢查結果。 |
| [rtl/](rtl/README.md) | 從 top.sv 看到 measure.sv，確認計時起點及寫入條件。 |
| [sim/](sim/README.md) | 以模擬驗證電路行為，計時資料另見 board。 |

## 本層檔案

- [analyze.py](analyze.py)
- [build.tcl](build.tcl)
- [by_path.py](by_path.py)
- [KV260_Pilot.pdf](KV260_Pilot.pdf)
- [pilot_report.py](pilot_report.py)
- [test_analyze.py](test_analyze.py)
