# 正式結果與統計表

[上一層](../README.md)　·　[離線導覽](../../../../START_HERE.html)　·　[研究摘要](../../../../AI_CONTEXT.md)

建議依序看這 4 組結果。

- `cutoffs.csv` 比較 7,296 次決策與完整觀測。倒數 300、100、10 ms 的差異分別為 335、111、7 次。`work.csv` 記錄可略過候選運算的 1,553 次決策，平均計算量為 (7,296 − 1,553) × 4 ÷ 7,296 ≈ 3.15 組。
- `measured.csv` 比較 KV260 的 256 筆實測。等取樣才算、先算 1 組再核對、事先備表，在 10 ms 期限下分別逾時 147、150、0 筆。
- `sweep.csv` 根據備表耗時推算不同提前量的期限餘裕。整批最長備表時間約 277.58 ms。可搭配 `../rtl/evidence/` 查看時序模擬。
- `closed_loop.csv` 比較 384 個 SUMO 情境。晚取樣有 118 個情境延誤下降、114 個上升、152 個持平。每車平均減少約 25.7 ms，95% 信賴區間跨過 0。配時一致率及車輛延誤分開報告。

## 本層檔案

- [closed_loop.csv](closed_loop.csv)
- [cutoffs.csv](cutoffs.csv)
- [firmware.csv](firmware.csv)
- [measured.csv](measured.csv)
- [paired_seed.csv](paired_seed.csv)
- [sensitivity.csv](sensitivity.csv)
- [sweep.csv](sweep.csv)
- [thresholds.csv](thresholds.csv)
- [verified.json](verified.json)
- [work.csv](work.csv)
