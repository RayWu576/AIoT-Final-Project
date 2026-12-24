# 板上控制電路的測試平台

[上一層](../README.md)　·　[離線導覽](../../../../START_HERE.html)　·　[研究摘要](../../../../AI_CONTEXT.md)

`tb.sv` 是電路測試平台，`shim.c` 提供模擬介面，`run.py` 串接 XSim 測試。先看預期結果與檢查條件，再追蹤 `rtl` 對各種輸入的反應。需要板上實測數字時請開 `board/trials.csv`。

## 本層檔案

- [run.py](run.py)
- [shim.c](shim.c)
- [tb.sv](tb.sv)
