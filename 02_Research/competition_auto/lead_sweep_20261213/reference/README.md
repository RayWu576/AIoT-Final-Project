# 量測版本的程式摘錄

[上一層](../README.md)　·　[離線導覽](../../../../START_HERE.html)　·　[研究摘要](../../../../AI_CONTEXT.md)

這裡保留實驗版本的程式方便追查量測邊界。先讀 `client.c`、`steps.c` 了解 3 種執行流程，再看 `prepare.c`、`occ.c` 和 `kernel.c` 如何產生配時。`measure.sv` 則用來核對電路在什麼時候開始與停止計時。

## 本層檔案

- [client.c](client.c)
- [kernel.c](kernel.c)
- [measure.sv](measure.sv)
- [occ.c](occ.c)
- [prepare.c](prepare.c)
- [steps.c](steps.c)
