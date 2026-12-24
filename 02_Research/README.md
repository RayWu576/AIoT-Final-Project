# 研究方法與實驗資料

[上一層](../README.md)　·　[離線導覽](../START_HERE.html)　·　[研究摘要](../AI_CONTEXT.md)

先看 [數據導讀](DATA_GUIDE.md)，再按工作分配讀取下列資料。`competition_auto` 保存實驗，`project` 保存正式模型訓練會載入的共用程式。這 2 層請保持並列。

| 主題 | 先讀 | 接著對照 |
| --- | --- | --- |
| 模型 | [1 秒配時訓練](competition_auto/timing_sensitivity/README.md) | [實驗採用的權重與決策樹](competition_auto/short_lead_20261213/frozen/submission_study/inputs/README.md) |
| SUMO | [路口、偵測器、配時策略](competition_auto/short_lead_20261213/README.md) | [同組車流的 8 個觀測截點](competition_auto/lead_sweep_20261213/control/README.md) |
| KV260 | [量測設計](competition_auto/kv_e2e_20261213/README.md) | [逐筆量測](competition_auto/kv_e2e_20261213/board/README.md) |
| 實驗結果 | [配時、成本及延誤](competition_auto/lead_sweep_20261213/results/README.md) | [簡報與圖表用資料](competition_auto/writing_20261213/plots/data/README.md) |
| 文章與圖表 | [寫作來源](competition_auto/writing_20261213/README.md) | [頁碼與證據對照](competition_auto/writing_20261213/Evidence.md) |

各檔案名稱中的日期用來識別本次實驗依賴的版本。同名 CSV 留在不同實驗目錄，以便組員個別重跑。若要找相同來源的副本，可用 [檔案清單](../03_Check/FILES.csv) 對照。

## 往下查找

| 資料夾 | 用途 |
| --- | --- |
| [competition_auto/](competition_auto/README.md) | 依序查訓練、路口、板上計時、跨情境比較與圖稿。 |
| [project/](project/README.md) | 交通規則與模擬需求的底層程式。 |

## 本層檔案

- [DATA_GUIDE.md](DATA_GUIDE.md)
