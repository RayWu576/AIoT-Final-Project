# Separating Preparation Time from Observation Cutoff in Fixed-Cycle Traffic Signal Control

**TrafficAgent｜組員與 AI 共用研究摘要**　2026-12-14

這份文件可獨立閱讀。所有路徑從解壓後的 TrafficAgent 根目錄起算。若對話工具只能讀文字，優先提供本檔及 [數字索引](03_Check/EVIDENCE.csv)。投影片 PDF 用於看圖，逐頁文字和口白收在 [talk.json](02_Research/competition_auto/writing_20261213/deck/talk.json)，錄影口白在 [narration.json](02_Research/competition_auto/writing_20261213/web/narration.json)。

## 可以直接貼給 AI 的提問

課堂交件請看 [Hw](Hw/README.md)。需要查證投稿文字時，以 [2 頁會議稿](Hw/Conference/main.tex) 及對應實驗檔為準。寫作目錄的 TrafficAgent_Draft.tex 提供延伸說明。作者順序為 Po Sheng Wei、Jen Kai Chen、Chi Jui Wu。繳交單中的 Demo 與 YouTube 待填。

> 請先讀 AI_CONTEXT.md 和 03_Check/EVIDENCE.csv，再依問題核對相對路徑指向的原始 CSV、模型或程式。以繁體中文回答，先給結論，再給原始檔路徑、篩選條件、單位和計算式。區分 SUMO、板上實測、RTL 模擬和推算。若你讀不到 ZIP 內檔案，請指出需要哪份資料，並標示目前能核對到的範圍。

可以接著請它「用第 16 頁北上車案例，從 2 個偵測位元推到綠燈秒數，說明 3 種排程的時間差」，或「模擬口試，逐一確認設備分工、計算成本和研究結論，每次只問 1 題」。

## 研究主張與案例

這項研究把**開始計算**和**停止接收觀測**分開。T 代表下一輪 30 秒號誌週期起點。2 個方向合用 24 秒綠燈，黃燈共 4 秒，全紅共 2 秒。末 1 秒為全紅。L 代表從開始準備到 T 有多久，h 代表最後取樣至 T 的時間。若希望取樣時表已備妥，可用準備時間是 L − h。

先固定歷史車流，把末秒南北與東西的有車狀態分別設為 0 或 1。左位元代表南北，右位元代表東西。共 4 個候選值。案例中，北上車約在 T 前 17 ms 進入距離停止線 80 m 的偵測區。原本的 00 變為 10，綠燈從南北 11 秒、東西 13 秒改為南北 13 秒、東西 11 秒。這輛車在 2 次模擬中停等均為 0 秒。檔案中的車號 62、slot 224 與 source_row 4715 是查找鍵，對聽眾稱「北上車案例」。

## 模型和實驗環境

- 主機 CPU 以 Python、NumPy 在簡化排隊環境訓練。CART 先給 8 至 16 秒的南北綠燈建議。3 個 Double DQN 各為 8 → 32 → 16 → 9，輸入為 2 向排隊估計與 3 輪的偵測秒數。推論時權重固定。策略含持續偏流、高負載等判斷。需要修正時只在決策樹建議附近 ±2 秒評估，平均增益大於增益標準差才接受。對調方向後再整合，遇半秒向 12 秒取整。
- 以 50% 占用門檻作優先判斷。1 個方向觸發則該方向得 16 秒，2 個方向都觸發則各得 12 秒。取樣前可確定適用優先規則的 1,553 筆可以略過備表。其餘 5,743 × 4 = 22,972 組，平均 3.15 組。候選評分數、網路前向次數與功耗是不同指標。
- SUMO 1.28.0 以 10 ms 步長模擬，提供驗證用路口與車流。獨立影片測試中，RTX 3060 Ti 用 CUDA 產生前景遮罩，CPU 做追蹤。該影片未作為這批 SUMO 配時資料。
- KV260 的 FPGA 內含 MicroBlaze 軟核心及專用選擇電路。MicroBlaze 執行 C 語言推論及備表，電路負責資料重播、計時、選取和寫入。KV260 的 Arm CPU、外部通訊及實體燈號動作均在計時範圍之外。見 [第 13 頁設備說明](02_Research/competition_auto/writing_20261213/deck/README.source.md)。

## 結果的適用範圍

1. **配時差異**。48 種子 × 4 需求 × 2 方向配置 × 19 決策 = 7,296 筆。固定同一歷史，倒數 300、100、10 ms 取樣，分別有 335、111、7 筆與完整觀測的配時不同。完整觀測是同一策略看到週期結束時的參照，沒有假設它是全域最佳配時。
2. **板上期限**。3 種排程各跑相同 256 筆，共 768 筆。這批包含 28 筆偵測或占用狀態改變的情況，當中 11 筆配時改變。10 ms 期限下，取樣才算、先算 1 組再核對、先備表各逾時 147、150、0 筆。3 種排程選到的配時一致。先備表法在準備完成後才送入末段資料。1 個 clock cycle 約 20.73 ns 只涵蓋選取與寫入。最長事前準備耗時 277.58 ms。
3. **排程推算與電路重播**。L = 300 ms、h = 10 ms 的 12.42 ms 餘裕來自 300 − 10 − 277.58。另將已記錄的準備時間送進 XSim，以 11 個提前量重播 2,816 筆。這是與板測分開的時序分析。
4. **交通影響**。閉迴路假設配時準時送達。384 組情境共 174,856 車次，倒數 300 和 10 ms 取樣的平均延誤約為 17.862 和 17.836 秒。以未四捨五入的數值相減，晚取樣平均低 25.67 ms。95% 區間約 −6.8 至 +58.7 ms，涵蓋 0。118 組降低、114 組增加、152 組持平。較晚取樣能提高與完整觀測的配時一致性，延誤效果依情境而異。
5. **Future Work**。評估動態功耗、多路口共用處理器的容量、獨立到達的硬體取樣與從真實感測器到實體號誌的完整延遲。這批車流沒有提供搶黃燈、違規或事故機率的統計。

## 資料優先順序

先讀 [指標索引](03_Check/EVIDENCE.csv) 的「相對路徑」和「欄位或篩選條件」。[數據導讀](02_Research/DATA_GUIDE.md) 示範從狀態、測試順序表到板上計時的連接方式。講稿或 PDF 內數字經過四捨五入，計算請回到對應 CSV。原始紀錄與圖表副本只計數 1 次。`README.source.md` 是設計與方法附註，重跑以 [驗算指南](03_Check/README.md) 為準。

若只能讀這份摘要，回答時請明確說明引用的是摘要，並列出下方建議核對的資料位置。離線查檔可在 [研讀首頁](START_HERE.html) 搜尋檔名。

| 需求 | 原始檔 |
| --- | --- |
| ICCE-TW 2027 雙欄稿 | [main.tex](Hw/Conference/main.tex) |
| 研究方法長稿 | [TrafficAgent_Draft.tex](02_Research/competition_auto/writing_20261213/TrafficAgent_Draft.tex) |
| 簡報和口白來源 | [Evidence.md](02_Research/competition_auto/writing_20261213/Evidence.md) |
| 訓練規則 | [train_grid.py](02_Research/competition_auto/timing_sensitivity/train_grid.py) |
| 決策樹 | [tree_grid.py](02_Research/competition_auto/timing_sensitivity/tree_grid.py) |
| 推論 | [model.py](02_Research/competition_auto/short_lead_20261213/frozen/submission_study/model.py) |
| 占用規則 | [policy.py](02_Research/competition_auto/short_lead_20261213/frozen/occupancy_20261212/policy.py) |
| 固定歷史 | [inputs.csv](02_Research/competition_auto/lead_sweep_20261213/control/inputs.csv) |
| 板上時間 | [trials.csv](02_Research/competition_auto/kv_e2e_20261213/board/trials.csv) |
| 板上電路 | [measure.sv](02_Research/competition_auto/kv_e2e_20261213/rtl/measure.sv) |
| 閉迴路原始資料 | [runs.csv](02_Research/competition_auto/lead_sweep_20261213/closed/runs.csv) |
| 統計處理 | [paired.py](02_Research/competition_auto/lead_sweep_20261213/paired.py) |
| 時序重播 | [rtl_summary.csv](02_Research/competition_auto/lead_sweep_20261213/rtl/evidence/rtl_summary.csv) |
