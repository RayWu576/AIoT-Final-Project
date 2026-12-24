# TrafficAgent 寫作索引

簡報、錄影和文章共用的數字都能從這裡追溯。路徑以本資料夾為準。逐頁來源保留實驗專案的原始相對路徑。

| 主題 | 簡報頁碼 | 錄影場次 | 圖檔與資料 |
|---|---:|---:|---|
| 既有的號誌控制研究 | 2 | 1 | [IntelliLight，KDD 2018](https://doi.org/10.1145/3219819.3220096) |
| 北上車與最後取樣 | 3、5–6 | 2–3 | [路口樣本](web/snapshot.json) · [時間軸](diagrams/Cycle_timeline.pdf) |
| 系統架構與軟硬體分工 | 4、13 | — | [可編輯架構圖](deck/TrafficAgent_Framework.drawio) · [實驗環境圖](deck/TrafficAgent_Experiment.drawio) · [架構導讀](deck/README.md) |
| CART、Double DQN 與推論規則 | 7–9 | — | [訓練說明](deck/verifyModel/README.md) · [模型與程式來源](deck/verifyModel/provenance.json) |
| 北上車案例的 Q 值差、方向對調與候選表 | 10–11 | 4 | [8 次單向推論](deck/verifyModel/sample224.csv) · [重算程式](deck/verifyModel/replay.py) |
| 優先規則與備表成本 | 12、20 | 4、7、9 | [決策及候選計算次數](plots/data/work.csv) |
| 末段選取與寫入 | 13、16–17 | 6–7、9 | [板上時脈](plots/data/calibration.csv) · [逐筆計時](plots/data/trials.csv) |
| 取樣時間與配時差異率 | 14 | 5 | [圖](plots/figures/01_cutoff.pdf) · [8 個截點](plots/data/cutoffs.csv) · [區間](plots/data/paired_seed.csv) |
| 3 種方法的板上延遲與推論路徑 | 15–18 | 6–7 | [768 筆量測](plots/data/trials.csv) · [分位數](plots/data/measured.csv) · [按路徑分組](plots/data/by_path.csv) |
| 取樣時間與車輛延誤 | 19 | 8 | [圖](plots/figures/03_delay.pdf) · [閉迴路](plots/data/closed_loop.csv) · [北上車](plots/data/vehicle62.csv) |
| 結論與未來工作 | 20 | 9 | [量測範圍與未來工作](README.md) · [案例與結果彙整](web/snapshot.json) |

## 補充電路資料

以下為 RTL 時序模擬，保留供論文查核，與簡報第 13、16–18 頁的 KV260 板上量測分開。

- [資料路徑](diagrams/Selector_datapath.pdf) · [時脈](diagrams/Clock_edges.pdf) · [逐個 clock cycle 的紀錄](diagrams/rtl/edge_trace.csv)
- [時序重播圖](plots/figures/02_timing.pdf) · [11 組不同的提前量](plots/data/rtl_summary.csv)

## 可引用的 LaTeX 數字

在前言放入 `\input{numbers}`。百分比只含數值。區間下界帶負號，請放在數學模式內。

| 指令 | 目前值 |
|---|---:|
| `\TASampleN` | 7,296 |
| `\TAEarlyCount` | 335 |
| `\TALateCount` | 7 |
| `\TAEarlyRate` | 4.592 |
| `\TALateRate` | 0.096 |
| `\TADifference` | 4.50 |
| `\TAPreMax` | 277.58 |
| `\TATickNs` | 20.73 |
| `\TAScores` | 3.15 |
| `\TAJourneys` | 174,856 |
| `\TADelay` | 25.7 |
| `\TALower` | -6.8 |
| `\TAUpper` | 58.7 |

## 逐頁查核

各頁列出原始實驗名稱及數字來源。寫作包提供報告使用的數表，其餘資料可依原始專案路徑回查。

### 01　00:00–00:30　固定週期號誌的配時準備與觀測截止時間

TrafficAgent_Draft.tex, title. SUMO reference trajectory and matched measurements on the KV260.

### 02　00:30–01:15　動態配時也有計算期限

H. Wei, G. Zheng, H. Yao and Z. Li, IntelliLight: A Reinforcement Learning Approach for Intelligent Traffic Light Control, KDD 2018. https://doi.org/10.1145/3219819.3220096
TrafficAgent_Draft.tex, Problem and design.

### 03　01:15–02:15　1 輛北上車讓南北向多了 2 秒綠燈

TrafficAgent, SUMO reference trajectory. The northbound car enters 17.04 ms before the boundary.

### 04　02:15–03:30　系統架構與軟硬體分工

deck/verifyModel/provenance.json and deck/verifyModel/README.md
lead_sweep_20261213/reference/client.c, prepare.c, steps.c and measure.sv. Board measurements stop at the local register.

### 05　03:30–04:20　計算開始後，偵測器繼續收集車流

TrafficAgent, Cycle timeline and plots/data/measured.csv. The illustration uses the longest preparation time in this batch.

### 06　04:20–05:05　備表可用的時間是 290 毫秒

plots/data/trials.csv and plots/data/thresholds.csv. Timing margins use recorded durations.

### 07　05:05–06:15　決策樹用 4 項資料提出初步配時

TrafficAgent, timing_sensitivity/tree_grid.py, training_states and teacher_costs.
TrafficAgent, archived policy inputs and decision tree reconstruction.

### 08　06:15–07:35　Double DQN 用 3 輪車流評估後續排隊

H. van Hasselt, A. Guez and D. Silver, Deep Reinforcement Learning with Double Q-learning, AAAI 2016. https://ojs.aaai.org/index.php/AAAI/article/view/10295
TrafficAgent, timing_sensitivity/train_grid.py and deck/verifyModel/provenance.json. Each model used 3,738 Adam updates at a learning rate of 0.001.

### 09　07:35–08:45　只有模型的評分差夠明確，才調整配時

TrafficAgent, frozen/submission_study/model.py, decide. The load guard also covers sustained high detection counts.
TrafficAgent, frozen/occupancy_20261212/policy.py, directional symmetry.

### 10　08:45–10:10　偵測值 10 如何得到南北向 13 秒

TrafficAgent, frozen model replay, code 10 in both input orders. The Q values come from offline reconstruction. The board records only the final plan and timing.

### 11　10:10–11:20　2 個方向的偵測結果，對應 4 組配時

TrafficAgent, reconstructed candidate plans for the northbound arrival. The 4 codes give 11, 9, 13 and 12 s of NS green.

### 12　11:20–12:20　占用率觸發優先配時時，可以省下備表

plots/data/work.csv, full_scorings and skip_by_mask. The controller evaluates 22,972 candidates versus 29,184 with 4 candidates per decision.

### 13　12:20–13:15　實驗環境與軟硬體分工

TrafficAgent, timing_sensitivity/train_grid.py and tree_grid.py, short_lead_20261213/micro.py and cpu/measured/metadata.json, kv_e2e_20261213/firmware/NOTES.md, rtl/measure.sv and board/calibration.csv, holdout/initial_prediction_record.json. See deck/TrafficAgent_Experiment.drawio.

### 14　13:15–14:15　越晚取樣，配時越接近完整觀測

plots/data/cutoffs.csv, different_from_full and different_pct. The comparison holds detector histories fixed.

### 15　14:15–15:05　3 種方法共用相同的配時規則

TrafficAgent, KV260 firmware and local timing circuit. The single-plan method begins 20 ms before the cycle ends.

### 16　15:05–16:05　北上車進入偵測區後，先算 1 組就得重算

plots/data/trials.csv, pre_us and post_us. The preparation interval and the final response overlap for the validation method.

### 17　16:05–17:05　準備完成後，256 筆都在 10 毫秒內寫完

plots/data/measured.csv, plots/data/work.csv and plots/data/trials.csv. The test batch includes 28 changed and 228 unchanged inputs.

### 18　17:05–18:00　逾時集中在需要神經網路評分的情況

plots/data/by_path.csv, direct method. Path labels come from offline replay. Time covers the full path from the final observation to the local register.

### 19　18:00–19:15　配時改變後，整體車輛延誤的變化

plots/data/closed_loop.csv, network delay under both policies. Paired resampling uses the same traffic scenarios.
TrafficAgent, matched vehicle trajectory with 0 s delay at both cutoffs.

### 20　19:15–20:00　結論與未來工作

plots/data/cutoffs.csv, work.csv, trials.csv and measured.csv. Timing ends at the local register.

### 21　參考文獻（討論用附錄）

[4 筆研究文獻](deck/references.json) 對應號誌控制、CART、Double DQN 及 SUMO。
