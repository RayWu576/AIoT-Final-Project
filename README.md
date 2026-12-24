# Separating Preparation Time from Observation Cutoff in Fixed-Cycle Traffic Signal Control

**TrafficAgent · Group 13**

Po Sheng Wei　7114056191　·　Jen Kai Chen　7115056001　·　Chi Jui Wu　7115056004

課堂繳交請先看 [Hw 說明](Hw/README.md)，再開啟 [繳交單](Hw/Submission.html)。英文會議短稿與原始檔放在 [Hw/Conference](Hw/Conference/README.md)。

完整解壓縮後，先用瀏覽器開啟 [START_HERE.html](START_HERE.html)。可離線搜尋檔名、瀏覽目錄導讀及查找簡報數據。只想閱讀時，開啟 PDF 或錄影網頁即可。

## 從 1 輛車看懂研究

每輪號誌有 24 秒綠燈可分給南北與東西向。假設控制器提早決定配時，切換前約 17 ms 才進入偵測區的北上車就無法影響這次決定。如果等到最後才跑完整模型，又可能來不及寫入。

我們保留先前的車流資料，先算末秒 2 個方向有車或無車的 4 種組合。偵測器繼續觀察到倒數 10 ms。這個案例的偵測值從 `00` 變成 `10`，因此南北綠燈從 11 秒改為 13 秒，東西向由 13 秒改為 11 秒。這 4 組配時會隨歷史狀態改變。

## 依照任務選讀

| 想完成的事 | 從這裡開始 | 讀完能說明的內容 |
| --- | --- | --- |
| 快速掌握全貌 | [10 分 15 秒錄影網頁](01_Report/TrafficAgent_Studio.html) · [口白](01_Report/TrafficAgent_Recording_10min.pdf) | 倒數多久取樣，以及提早備表的成本 |
| 準備上台報告 | [21 頁簡報](01_Report/TrafficAgent_Slides_20min.pdf) · [逐頁講稿](01_Report/TrafficAgent_Talk_20min.pdf) | 從訓練、推論、硬體分工講到實驗結果 |
| 查圖表與數字 | [簡報頁碼對照](02_Research/competition_auto/writing_20261213/Evidence.md) · [數據讀法](02_Research/DATA_GUIDE.md) | 分辨固定車流、閉迴路、板上量測和 RTL 重播 |
| 在自己的電腦驗算 | [操作及環境說明](03_Check/README.md) | 先核對檔案，再選擇重跑推論、訓練或單一路口 |

## 報告時先抓住 3 個數字

- **7,296 次決策**。固定同一批車流，倒數 300 ms 和 10 ms 取樣，分別有 335 次和 7 次配時與完整觀測不同。完整觀測是比較基準。
- **256 組板上輸入**。每組測 3 種方法，共 768 筆。配時備妥後再送入最後資料，256 組都在 10 ms 內完成查表與寫入。這段只需 1 個 clock cycle，約 20.73 ns。整批最長的事前準備時間為 277.58 ms。
- **384 組模擬情境**。倒數 10 ms 取樣的每車平均延誤低約 25.7 ms。延誤下降、上升、持平各有 118、114、152 組。95% 信賴區間涵蓋 0，改善幅度隨情境而變。

## 這份資料的範圍

這份 2026-12-14 組內研讀版聚焦本次提前推論研究。保留現用模型、訓練與推論程式、SUMO 場景與觀測資料、KV260 韌體和 RTL、量測封包、圖表、英文論文草稿及報告。舊版模型、其他開發板展示、安裝程式、虛擬環境、機器登入和連線設定留在原工作區。

組員只需把整個資料夾放到自己的電腦。研究程式有相對路徑依賴，請保留同層目錄。各目錄的 `README.md` 是研讀入口，`README.source.md` 是原作者的技術附註，可能提到既有工作區內的其他檔案。這份研讀版的指令請以 [03_Check](03_Check/README.md) 為準。

## 用 AI 閱讀這份資料

請先讀 [AI_CONTEXT.md](AI_CONTEXT.md)。其中有可以直接複製的提問、各實驗的分母、使用哪些設備和證據檔名。想查數字可直接貼上 [關鍵數字與出處](03_Check/EVIDENCE.csv)。

## 往下查找

| 資料夾 | 用途 |
| --- | --- |
| [01_Report/](01_Report/README.md) | 先看 10 分 15 秒動畫網頁或 21 頁投影片，再依頁碼追查原始資料。 |
| [02_Research/](02_Research/README.md) | 用資料導讀查欄位與計算方式，從實驗目錄回到程式和韌體。 |
| [03_Check/](03_Check/README.md) | 依需要安裝套件。只檢查報告和資料時，Python 標準函式庫就夠用。 |
| [Hw/](Hw/README.md) | 開啟繳交單，核對連結、錄影網頁、簡報和論文 PDF。 |

## 本層檔案

- [AI_CONTEXT.md](AI_CONTEXT.md)
- [START_HERE.html](START_HERE.html)
