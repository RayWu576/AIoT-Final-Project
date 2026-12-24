# 硬體重播輸入

[上一層](../README.md)　·　[離線導覽](../../../../START_HERE.html)　·　[研究摘要](../../../../AI_CONTEXT.md)

`inputs.csv` 是車流輸入，`order.csv` 記錄實驗順序和對應關係。先選 1 筆輸入，再依順序表去 `board/trials.csv` 對照 3 種方法。`pack.py` 把資料轉成電路可載入的 `cases.mem`，修改輸入後須一併更新記憶體資料與索引。

## 本層檔案

- [cases.mem](cases.mem)
- [inputs.csv](inputs.csv)
- [order.csv](order.csv)
- [pack.py](pack.py)
