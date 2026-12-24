# 報告、口白與架構圖

[上一層](../README.md)　·　[離線導覽](../START_HERE.html)　·　[研究摘要](../AI_CONTEXT.md)

## 10 分 15 秒錄影

開啟 [TrafficAgent_Studio.html](TrafficAgent_Studio.html) 後按空白鍵播放或暫停。左右方向鍵切換場景，P 開啟獨立提詞視窗，F 切換全螢幕，H 隱藏操作列，R 回到開頭。這份網頁有 9 幕畫面與提詞，口白由報告人自行講解。瀏覽器若限制彈出視窗，可以改讀 [中文口白 PDF](TrafficAgent_Recording_10min.pdf)。

## 20 分鐘簡報

先看 [投影片](TrafficAgent_Slides_20min.pdf) 與 [逐頁講稿](TrafficAgent_Talk_20min.pdf)。PDF 保留簡報畫面與中文章節書籤。要改文字可查 [投影片與講稿來源](../02_Research/competition_auto/writing_20261213/deck/talk.json)。持有存取權的成員也可開啟 [線上原簡報](https://chatgpt.com/space/page_4cebc2a8005c819188e9db399953cfff)。離線研讀使用本資料夾即可。

| 頁次 | 錄影 | 講解重點 |
| --- | --- | --- |
| 1–3 | 1–2 | 車流持續變化，早決定會漏掉末段資訊。 |
| 4–6 | 3 | 架構與時間軸。提早 300 ms 開始，倒數 10 ms 取樣，可用時間為 290 ms。 |
| 7–10 | 模型補充 | CART 給基準，Double DQN 在附近挑選秒數。從 2 個方向各推論 1 次再整合。 |
| 11–12 | 4 | 2 個偵測位元形成 4 列候選表。高占用先走優先規則。 |
| 13 | 實驗環境 | [軟硬體分工](TrafficAgent_Experiment.drawio)。主機 CPU 訓練與模擬，MicroBlaze 在 FPGA 內推論，專用邏輯選表。RTX 3060 Ti 用在獨立影片測試。 |
| 14 | 5 | 在固定車流下比較 8 個取樣截點。 |
| 15–18 | 6–7 | KV260 的 3 種排程使用相同配時策略。先交代計時起點，再比較期限。 |
| 19–20 | 8–9 | 閉迴路比較每車延誤，結論區分配時一致性與交通效益。 |
| 21 | 文獻附錄 | 研究方法、控制模型與模擬工具的 4 筆文獻。網頁開場僅由講者口頭介紹相關研究。 |

## 圖的用途

[架構圖](TrafficAgent_Framework.drawio) 對應第 4 頁。另一份 [3 分頁圖檔](TrafficAgent.drawio) 可編輯 [週期時間軸](Cycle_timeline.pdf)、[選擇電路](Selector_datapath.pdf) 和 [時脈波形](Clock_edges.pdf)。以 diagrams.net 開啟 drawio，或直接閱讀 PDF。原始 CircuitikZ、SVG 和 PNG 在 [圖稿目錄](../02_Research/competition_auto/writing_20261213/diagrams/README.md)。

## 本層檔案

- [Clock_edges.pdf](Clock_edges.pdf)
- [Cycle_timeline.pdf](Cycle_timeline.pdf)
- [Selector_datapath.pdf](Selector_datapath.pdf)
- [TrafficAgent.drawio](TrafficAgent.drawio)
- [TrafficAgent_Experiment.drawio](TrafficAgent_Experiment.drawio)
- [TrafficAgent_Framework.drawio](TrafficAgent_Framework.drawio)
- [TrafficAgent_Recording_10min.pdf](TrafficAgent_Recording_10min.pdf)
- [TrafficAgent_Slides_20min.pdf](TrafficAgent_Slides_20min.pdf)
- [TrafficAgent_Studio.html](TrafficAgent_Studio.html)
- [TrafficAgent_Talk_20min.pdf](TrafficAgent_Talk_20min.pdf)
