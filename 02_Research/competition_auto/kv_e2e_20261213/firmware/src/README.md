# 配時計算核心

[上一層](../README.md)　·　[離線導覽](../../../../../START_HERE.html)　·　[研究摘要](../../../../../AI_CONTEXT.md)

`producer.h` 與 `producer.c` 定義輸入及輸出。先看 `staged.c` 如何分段計算候選，再讀 `kernel.c` 追蹤模型推論。`ref` 保存此版實驗所用的占用規則和模型參數，請連同上層的韌體一起研讀。

## 往下查找

| 資料夾 | 用途 |
| --- | --- |
| [ref/](ref/README.md) | 對照高占用條件、候選索引和配時。 |

## 本層檔案

- [kernel.c](kernel.c)
- [producer.c](producer.c)
- [producer.h](producer.h)
- [staged.c](staged.c)
