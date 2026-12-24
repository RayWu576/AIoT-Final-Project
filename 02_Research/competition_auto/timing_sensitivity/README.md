# CART 和 Double DQN 訓練

[上一層](../README.md)　·　[離線導覽](../../../START_HERE.html)　·　[研究摘要](../../../AI_CONTEXT.md)

`tree_grid.py` 用簡化的排隊模擬器，在 80,000 個隨機狀態與 2,595 個軌跡狀態上試算各選項，以未來 30 秒累積排隊量最低者作標籤。CART 用 4 個特徵快速提出配時，成品有 621 個節點。

`train_grid.py` 的 `fit` 訓練 3 個 Double DQN。每個網路有 8 個輸入、32 和 16 個隱藏單元及 9 個輸出，折扣係數為 0.90。線上網路挑動作，目標網路評估它。每個網路用 60,800 個狀態，更新 3,738 次。3 個種子的紀錄在 `models`。正式權重在 [固定推論參數](../short_lead_20261213/frozen/submission_study/inputs/README.md)。

本研究採 1 秒間距。`README.source.md` 記載原始訓練工作區的設定，以供核對來源指紋。使用研讀包重訓請執行 `03_Check/retrain.py`。

## 往下查找

| 資料夾 | 用途 |
| --- | --- |
| [models/](models/README.md) | 3 個固定種子的訓練資訊。 |

## 本層檔案

- [README.source.md](README.source.md)
- [train_grid.py](train_grid.py)
- [tree_grid.py](tree_grid.py)
