# 實驗程式與報告來源

[上一層](../README.md)　·　[離線導覽](../../START_HERE.html)　·　[研究摘要](../../AI_CONTEXT.md)

初讀先進 `lead_sweep_20261213/results` 查結論。追查配時時，從 `short_lead_20261213` 進入模擬與推論。追查計時時，從 `kv_e2e_20261213` 進入硬體。`timing_sensitivity` 和 `dqn_lab` 是正式模型訓練用程式。`writing_20261213` 保存最終圖稿、口白和證據索引。

本層對應研究中的 `TrafficAgent/competition_auto`。舊說明裡以此為起點的路徑，可從這裡開始找。

## 往下查找

| 資料夾 | 用途 |
| --- | --- |
| [dqn_lab/](dqn_lab/README.md) | 網路前向運算、折扣係數與訓練情境。 |
| [holdout/](holdout/README.md) | 第 13 頁的 RTX 3060 Ti 用途，與號誌計時分開。 |
| [kv_e2e_20261213/](kv_e2e_20261213/README.md) | 用 256 筆相同輸入比較 3 種排程，先看 board，再讀 rtl 與 firmware。 |
| [lead_sweep_20261213/](lead_sweep_20261213/README.md) | 正式結果集中在 results，另外分開保存固定車流、閉迴路與選擇電路模擬。 |
| [short_lead_20261213/](short_lead_20261213/README.md) | 本次評估的基礎路口、決策資料、模型及偵測流程。 |
| [timing_sensitivity/](timing_sensitivity/README.md) | 主機 CPU 以 Python 和 NumPy 訓練。南北綠燈有 8 到 16 秒共 9 個選項。 |
| [writing_20261213/](writing_20261213/README.md) | 結論、圖稿、講稿和資料出處。 |
