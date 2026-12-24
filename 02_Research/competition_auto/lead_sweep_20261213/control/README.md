# 固定車流的截點實驗

[上一層](../README.md)　·　[離線導覽](../../../../START_HERE.html)　·　[研究摘要](../../../../AI_CONTEXT.md)

`inputs.csv` 把每次決策的不同取樣時點排在同一列。先比較 `y10` 和 `y0`，就能找出倒數 10 ms 和完整觀測給出不同配時的決策。再回頭看 `b10`、`bits` 和 `n00` 到 `n11`，判斷差異是否來自最後 2 個偵測位元。`proof.csv` 提供輸入對照紀錄。

## 本層檔案

- [inputs.csv](inputs.csv)
- [proof.csv](proof.csv)
