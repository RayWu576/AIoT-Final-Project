# 計時與讀回流程

[上一層](../README.md)　·　[離線導覽](../../../../START_HERE.html)　·　[研究摘要](../../../../AI_CONTEXT.md)

`timing.inc` 定義 VIO 輸入讀取與時脈估算。以 `estimate` 為起點，再對照 `../board/calibration.csv` 的前後校正。這是量測過程的程式片段，供了解時脈校正。遠端登入與 JTAG 部署設定不隨包提供。

## 本層檔案

- [timing.inc](timing.inc)
