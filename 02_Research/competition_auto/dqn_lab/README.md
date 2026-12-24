# Double DQN 訓練函式

[上一層](../README.md)　·　[離線導覽](../../../START_HERE.html)　·　[研究摘要](../../../AI_CONTEXT.md)

先看 `train.py` 的 `GAMMA` 與 `forward`，再對照 `paired.py` 如何建立訓練資料。正式模型由 [train_grid.py](../timing_sensitivity/train_grid.py) 呼叫這些函式。請用 [重訓入口](../../../03_Check/retrain.py) 產生 1 秒間距的模型。

## 本層檔案

- [paired.py](paired.py)
- [train.py](train.py)
