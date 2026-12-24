# 板上控制與選取電路

[上一層](../README.md)　·　[離線導覽](../../../../START_HERE.html)　·　[研究摘要](../../../../AI_CONTEXT.md)

從 `top.sv` 的模組連接開始。`engine.sv` 處理處理器與本地記憶體的介面，`measure.sv` 控制資料送出、時間計數和配時寫入。特別對照最後輸入何時可讀及暫存器何時更新，這 2 個事件界定簡報所稱的末段延遲。

## 本層檔案

- [engine.sv](engine.sv)
- [measure.sv](measure.sv)
- [top.sv](top.sv)
