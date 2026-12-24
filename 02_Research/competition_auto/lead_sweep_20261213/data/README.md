# 跨實驗輸入與對照資料

[上一層](../README.md)　·　[離線導覽](../../../../START_HERE.html)　·　[研究摘要](../../../../AI_CONTEXT.md)

`trials.csv` 是 KV260 實測的逐筆紀錄。以 `slot` 對齊相同輸入的 3 種方法。`pre_us` 是事前準備，`post_us` 是最後資料可讀到板上暫存器寫入的時間，單位都是微秒。用 `post_us` 與 10,000 比較可核對逾時筆數。候選表法等表格備好才送出最後資料，1 個 clock cycle 只涵蓋選取和寫入。

## 本層檔案

- [baseline_proof.csv](baseline_proof.csv)
- [calibration.csv](calibration.csv)
- [cases.mem](cases.mem)
- [inputs.csv](inputs.csv)
- [order.csv](order.csv)
- [prior_braking.csv](prior_braking.csv)
- [prior_closed_loop.csv](prior_closed_loop.csv)
- [prior_runs.csv](prior_runs.csv)
- [prior_targets.csv](prior_targets.csv)
- [trials.csv](trials.csv)
