# 硬體端推論參數

[上一層](../README.md)　·　[離線導覽](../../../../../../../START_HERE.html)　·　[研究摘要](../../../../../../../AI_CONTEXT.md)

`fine_model.h` 提供推論介面，`fine_parameters.h` 保存推論使用的模型參數。要理解 1 筆輸入如何產生配時，從上層 `src/kernel.c` 的特徵順序對照這裡的陣列。此處固定使用實驗當時的權重。

## 本層檔案

- [fine_model.h](fine_model.h)
- [fine_parameters.h](fine_parameters.h)
