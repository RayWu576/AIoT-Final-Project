# 第 4 頁架構圖與北上車案例

使用 diagrams.net 開啟 [TrafficAgent_Framework.drawio](TrafficAgent_Framework.drawio)。圖中有 2 個離線流程，最後都接到 KV260 的可程式化邏輯。

| 流程 | 資料從哪裡來 | 用在報告的哪裡 |
|---|---|---|
| 離線訓練 | 簡化排隊模擬器產生訓練資料。CART 先給基準配時，3 個 Double DQN 估計調整後的長期回饋。 | 第 7–9 頁說明訓練與推論門檻。推論時固定樹和權重。 |
| SUMO 驗證 | 模擬路口產生路口狀態、末段偵測值和占用旗標。 | 第 3、5–6 頁看北上車，第 14 頁看配時差異率，第 19 頁另算車輛延誤。 |
| KV260 重播 | MicroBlaze 依既有資料計算候選配時。末段偵測值與占用旗標送入 FPGA 選擇電路，再寫入板上暫存器。 | 第 11–13 頁看備表與資料選取，第 15–18 頁看 3 種排程的實測結果。 |

## 第 10 頁的 13 秒

在這個資料夾執行 `python verifyModel/replay.py`。程式使用原模型參數重算 [北上車案例](verifyModel/sample224.csv)。試算表匯入時將第 1 欄設為文字，保留 `00`、`01` 的前導 0。

1. 先找偵測值 `10` 且第 1 軸為南北的資料。CART 給 9 秒，局部搜尋在 8 到 11 秒之間選出 11 秒。3 個網路對 11 秒相對於 9 秒的 Q 值增益為 0.157、0.234、0.071，平均約 0.154，高於母體標準差 0.066，因此接受調整。
2. 再看同一個偵測值、東西向為第 1 軸的資料。東西向得到 8 秒，換算南北向就是 24 − 8 = 16 秒。
3. 這 2 個南北向估計的平均為 13.5 秒。程式遇到半秒會朝 12 秒取整，得到南北 13 秒、東西 11 秒。

Q 值增益是模型分數差，不帶秒數單位。此處使用固定參數離線重算，KV260 實測記錄的是配時編號與計時。隨附模型只保留本例走過的 29 個決策樹節點。詳見 [模型範圍和訓練設定](verifyModel/README.md)。

## 第 18 頁的推論路徑

開啟 [by_path.csv](../plots/data/by_path.csv)，選 `method = direct`。依據最後的輸入離線判斷每筆走哪條路徑，再分組統計板上量得的延遲。`post_p50_us` 以微秒為單位，將各組延遲由短至長排序，取排名達 50% 的第 1 筆。表內 `all` 是總計，`update` 和 `reuse` 依輸入是否改變分類，請勿將這 3 列重複加入下列筆數。

| 路徑 | 筆數 | 取樣到寫入的 P50 | 超過 10 ms |
|---|---:|---:|---:|
| occupancy，占用優先 | 60 | 4.48 µs | 0 |
| persistent，持續偏流 | 40 | 70.57 µs | 0 |
| guarded_tree，保留樹的配時 | 9 | 19.96 µs | 0 |
| ensemble，執行網路評分 | 147 | 66.23 ms | 147 |

3 種方法都使用同一批 256 筆輸入。上表只列取樣後才開始計算的結果。備表法在準備工作完成後才釋出末段輸入，從最後資料可讀到配時寫入板上暫存器需 1 個 clock cycle，約 20.73 奈秒。

## 第 13 頁實驗環境

[實驗環境圖](TrafficAgent_Experiment.drawio) 將主機、KV260 與獨立影片測試分開。圖中上半部是正式配時實驗。下方是另外的影像處理紀錄。

| 設備 | 用途 | 對照檔 |
| --- | --- | --- |
| 開發主機 CPU，Intel Core Ultra 5 225 | 用 Python、NumPy 訓練決策樹和 3 個 Double DQN。SUMO 1.28.0 產生車流與偵測資料。 | `timing_sensitivity/train_grid.py`、`short_lead_20261213/micro.py` |
| KV260 內的 MicroBlaze | 由 FPGA 邏輯實作的 32 位元處理器。執行 C 程式完成模型推論及配時計算。 | `kv_e2e_20261213/firmware/client.c` 和 `firmware/src/kernel.c` |
| KV260 專用 FPGA 邏輯 | 重播資料並計時。準備完成後，依最終偵測位元與占用旗標選取配時，寫入板上暫存器。 | `kv_e2e_20261213/rtl/measure.sv` 和 `board/calibration.csv` |
| RTX 3060 Ti | 獨立的影片測試用 CUDA 產生前景遮罩，CPU 負責追蹤與計數。這組影片結果與 SUMO 配時實驗分開。 | `holdout/initial_prediction_record.json` |
| KV260 內建 Arm CPU | 本次計時涵蓋可程式化邏輯內的操作。流程不經 Arm 或 Linux。 | `kv_e2e_20261213/firmware/NOTES.md` |

時間從最後偵測值可讀算到本地暫存器更新。只在表格已備妥時，這段時間為 1 個 clock cycle。校正值 48.25 MHz 換算為 20.73 ns。主機運算、傳輸及外部實體號誌動作另計。

## 編輯與同步

[talk.json](talk.json) 每個項目對應 1 張投影片。`zh` 和 `cue` 為中文標題與指圖提示，`script` 為口白，`trans` 為轉場，`source` 收錄出處。改動 `seconds` 後請同步 `start`、`end`，20 頁主講內容共 1,200 秒。第 21 頁文獻附錄用 `references.json`，供討論時查閱。從上層執行 `python script/build_scripts.py --talk` 更新講稿，再用 `python rebuild.py --paper` 更新逐頁索引。若修改了架構圖或講稿，也請同步更新線上簡報。
