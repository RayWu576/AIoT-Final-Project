# 板上量測與校正

[上一層](../README.md)　·　[離線導覽](../../../../START_HERE.html)　·　[研究摘要](../../../../AI_CONTEXT.md)

先看 `summary.csv`。以 10 毫秒為期限，收到資料才算、先算 1 組再核對、先備候選表分別有 147、150、0 筆逾時。`trials.csv` 每列是 1 次量測，依 `slot` 對齊 3 個 `method`，以 `pre_us`、`post_us` 比較取樣前後耗時，單位為微秒。`recheck` 代表需要重新核對，28 筆之中有 11 筆配時改變，可查 `changed`。`calibration.csv` 保存校準結果，`by_path.csv` 按計算流程拆分結果。

第 3 種方法有 196 筆計算 4 組候選、60 筆直接使用優先配時。測試先讓控制器備妥配時，再送入最後偵測值。1 個 clock cycle 約 20.73 奈秒，只涵蓋選取與寫入。整批最長的備表時間為 277.58 毫秒。此數值適用於這批資料和此版電路。

## 本層檔案

- [by_path.csv](by_path.csv)
- [calibration.csv](calibration.csv)
- [measurements.txt](measurements.txt)
- [summary.csv](summary.csv)
- [trials.csv](trials.csv)
