# TrafficAgent　固定週期號誌控制的提前運算與末段觀測

第 13 組　｜　Po Sheng Wei、Jen Kai Chen、Chi Jui Wu　｜　2026 年 12 月 14 日

[21 頁英文簡報](https://chatgpt.com/space/page_4cebc2a8005c819188e9db399953cfff)　·　[20 分鐘逐頁講稿](script/TrafficAgent_Talk_20min.pdf)　·　[錄影網頁](web/TrafficAgent_Studio.html)　·　[10 分 15 秒口白](script/TrafficAgent_Recording_10min.pdf)　·　[寫作索引](Evidence.md)

## 用北上車串起研究方法與結果

在 SUMO 模擬中，1 輛北上車在號誌切換前 17.04 毫秒進入偵測區。倒數 20 毫秒取樣時，南北向與東西向的偵測值為 `00`。延到倒數 10 毫秒，偵測值變成 `10`，南北向的綠燈便從 11 秒增加到 13 秒。

2 份中文講稿的數值均用阿拉伯數字。讀偵測值時逐位念，時間則連同單位念。PDF 頁底的進度線可以跳頁。

| 用途 | 內容 | 編輯來源 |
|---|---|---|
| 20 分鐘上台報告 | 20 頁主講內容與第 21 頁文獻附錄各配 1 頁中文說明，含指圖提示和轉場。第 4 頁介紹架構，第 7–10 頁說明訓練、模型選擇與推論實例。 | [投影片內容與講稿](deck/talk.json) · [架構圖](deck/TrafficAgent_Framework.drawio) · [模型查核方式](deck/README.md) |
| 10 分 15 秒錄影 | 9 幕、43 段口白，沿用定稿順序，以北上車說明實驗。網頁隨口白顯示路口、配時、板上計時與延誤。 | [錄影講稿與時間點](web/narration.json) · [網頁範本](web/studio.html.in) |

上方的英文簡報連結可匯出 PowerPoint。修改 JSON 會影響重建後的離線檔案，線上簡報與投影片備註需另行同步。

## 錄影前

1. 解壓縮，用 Chrome 或 Edge 開啟 web/TrafficAgent_Studio.html，畫面為 16:9，無外部連線需求。
2. 按 P 另開提詞視窗。如果瀏覽器攔下彈出視窗，允許後再按一次。可把提詞移至副螢幕，也可以另外使用 PDF 口白。
3. 回主畫面按 F 全螢幕、R 回起點、H 隱藏控制列。使用螢幕錄製軟體，只錄主畫面及麥克風。按空白鍵後，網頁依預排的 9 幕共 615 秒自動切換。手動操作用左右鍵換場、上下鍵改參數。
4. 表格高亮、號誌配時、板上量測與車輛延誤比較會跟著預排提示變化。口白採自然語速估時，錄製前可先試講。詳見 [錄影說明](web/README.md)。

## 寫作與改圖

- [寫作索引](Evidence.md) 連起簡報頁碼、錄影章節、資料和圖檔。實驗資料夾內的原始路徑供回查使用。
- [TrafficAgent_Draft.tex](TrafficAgent_Draft.tex) 是英文方法、實驗結果與未來工作草稿。這個較長的研究版本供查閱方法細節。課堂繳交用 2 頁稿收在專案包的 `Hw/Conference`。可在 Overleaf 將它設為主文件，使用 IEEEtran、amsmath、graphicx、booktabs，保留相對路徑。文內圖引用已產出的 PDF。以數值指令引用的欄位見 numbers.tex。其他段落及圖說若改資料，仍須人工校閱。
- 用 diagrams.net 開啟 [第 4 頁架構圖](deck/TrafficAgent_Framework.drawio)，可獨立調整訓練、推論與硬體方塊。另有 [電路與時序圖](diagrams/TrafficAgent.drawio) 分頁編輯週期、資料路徑及波形。對應的 3 份 CircuitikZ .tex 都是獨立文件。每張電路圖附 PDF、SVG 與 PNG。PDF 由 Python 共用座標繪製。若需從 LaTeX 匯出 PDF，請分別編譯論文及各份 CircuitikZ 原始檔。詳見 [電路說明](diagrams/README.md)。
- [實驗圖表說明](plots/README.md) 介紹 3 張圖、3 張 LaTeX 表格和原始 CSV。第 18 頁使用 [按路徑分組的結果](plots/data/by_path.csv)。建議簡報用 SVG 或 PNG，論文使用向量 PDF。
- 修改 deck/talk.json 與 web/narration.json 可重建兩份中文講稿。script 中同名 Markdown 可直接編修，重建前請將手動改稿另存。修改 web/studio.html.in 可調整網頁設計與互動。

## 離線重建

在解壓縮後的根目錄執行。預設只查核。Python 3.10 以上，不加 -O。後兩種重建方式會覆寫衍生檔案，請保留手改版本。

~~~text
python rebuild.py
python rebuild.py --paper
python rebuild.py --all
~~~

- 第 1 行使用 Python 標準函式庫，重算北上車案例的 4 組配時，並核對 2 份時程、768 筆 KV260 量測、4 條直接推論路徑的筆數、8 個觀測截點、11 組時序重播、閉迴路摘要、時脈圖、網頁及論文引用檔。
- 第 2 行另重建 numbers.tex 和 Evidence.md。若只調整講稿，可單獨執行 `python script/build_scripts.py`。若修改口白，另執行 `python web/build.py` 將文字嵌入網頁。
- 第 3 行另重建實驗圖表、電路與時序圖、網頁、PDF 和 Markdown 講稿。第 4 頁架構圖保留手動編輯的版本。重建需 reportlab、pypdf、Poppler 的 pdftoppm。講稿預設使用 Windows 的 msjh.ttc、msjhbd.ttc、kaiu.ttf、timesi.ttf、times.ttf。其他平台可用環境變數 FONT_DIR 指向合法安裝這些字型的資料夾。沒有這些套件仍可直接打開附上的成品。
- 寫作工具不會操作 FPGA 或遠端伺服器，也不會重新訓練策略、重跑 SUMO、替換線上簡報或編譯 LaTeX。

## 實驗結果與量測範圍

| 項目 | 結果與條件 |
|---|---|
| 完整觀測 | 以同一套控制策略在週期結束時選出的配時為基準。將最後取樣從倒數 300 ms 延至倒數 10 ms，7,296 次決策中與基準不同的次數由 335 次降至 7 次。 |
| 備表運算量 | 7,296 次決策中有 1,553 次可採用優先規則並略過備表，其餘 5,743 次各計算 4 組。平均每次決策計算 3.15 組候選配時。 |
| 1 個 clock cycle 的量測範圍 | KV260 的 256 筆中，196 筆需備表、60 筆可走優先規則。電路等準備工作完成才釋出末段輸入。從最後資料可讀到配時寫入板上暫存器，耗時 1 個 clock cycle，約 20.73 ns。 |
| 提前 300 ms、最後 10 ms 取樣 | 備表可用 290 ms。以板上最久的 277.58 ms 推算，還有 12.42 ms 餘裕。11 個提前量的 RTL 重播留在補充資料。 |
| 車輛延誤 | 晚取樣後，384 個情境中有 118 個延誤減少、114 個增加、152 個持平。以早取樣減去晚取樣，每車平均延誤差為 25.7 ms，95% 信賴區間為 −6.8 至 +58.7 ms，包含 0。 |

## 未來工作（Future Work）

- 在相同車流下，比較每次都計算 4 組配時與依優先規則略過備表時的動態功耗。
- 逐步增加單顆處理器控制的路口數，記錄各路口在 10 ms 內完成寫入的比例。
- 將計時範圍延伸至感測器傳輸與實體燈號切換，分段量測各項延遲。
