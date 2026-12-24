# 非同步到達的事件重播

[上一層](../README.md)　·　[離線導覽](../../../../START_HERE.html)　·　[研究摘要](../../../../AI_CONTEXT.md)

`elastic_selector.sv` 讓候選表和偵測資料分別到達，先到者暫存，等兩者到齊後寫入結果。先看 `tb.sv` 如何提供事件，再看 `evidence/`。這是用板上已量得的時間重播電路行為。

## 往下查找

| 資料夾 | 用途 |
| --- | --- |
| [evidence/](evidence/README.md) | 11 個提前量，各 256 筆，共 2,816 筆選取重播。 |

## 本層檔案

- [elastic_selector.sv](elastic_selector.sv)
- [README.source.md](README.source.md)
- [run.py](run.py)
- [shim.c](shim.c)
- [tb.sv](tb.sv)
