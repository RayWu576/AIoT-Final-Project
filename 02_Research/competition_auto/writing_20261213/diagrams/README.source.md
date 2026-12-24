# TrafficAgent 學術插圖

三張圖皆採 1260 × 540 的共同座標系。PNG 寬 2520 px，可直接貼到 PowerPoint。論文排版優先使用向量 PDF。要修改文字或連線，可用 diagrams.net 開啟 TrafficAgent.drawio 的三個分頁。每個分頁的標籤、暫存器、波形與線段都可以獨立選取。

## 圖意與建議英文圖說

### Cycle_timeline

範例週期中，南北綠燈 11 秒，東西綠燈 13 秒，各接兩秒黃燈與一秒全紅。三層時間軸從上到下分別代表 30 秒、最後 1 秒與最後 300 ms，每層各有自己的線性刻度。綠燈秒數為示例，最長備表時間另取自 256 筆測試的最慢樣本，兩者不必來自同一週期。最後一秒為全紅。圖中的 T 是下一週期的交界。

> The top row shows an illustrative 30 s cycle. The middle and bottom rows enlarge the final second and the 300 ms preparation interval. Applying the longest measured preparation time to this schedule leaves 12.42 ms before the final sample and another 10 ms until the cycle boundary.

實測來源為原始專案 lead_sweep_20261213/data/trials.csv 中 slot 174 的 four，備表 13,393,127 拍。用 calibration.csv 的 48,249,884.8742 Hz 換算約為 277.57842 ms。若在 T 前 300 ms 啟動，估計表格在 29.97758 秒完成。這個放置方式是同一負載的回推，沒有聲稱新排程已上板。

### Selector_datapath

資料路徑依 elastic_selector.sv 繪製。每次僅接受一組待處理試驗。busy 有效時，分別檢查 sample_valid、table_valid 和對應標籤，同一類資料僅收第一份。四個 4-bit 配時代碼都必須落在 0 到 8。偵測碼的高位代表南北向，低位代表東西向。表格選取 00、01、10、11 時依序讀取位元 [3:0]、[7:4]、[11:8]、[15:12]。最後兩個占用旗標決定是否改用固定配時。

| 占用旗標 | 輸出 | 南北綠燈 |
|---|---|---|
| 00 | 查表 | 依候選配時 |
| 01 | ID 2 | 8 秒 |
| 10 | ID 1 | 16 秒 |
| 11 | ID 0 | 12 秒 |

表內存的是配時代碼。兩個 have 旗標都為真後，下一個正緣註冊輸出。只有 result_valid 與 eligible 同時為真時，該筆輸出才可採用。圖中省略重置、拒收回報與其他診斷線。

> The RTL selector stores the table and sample independently. A two-bit detection index selects one plan ID, and a two-bit occupancy mask can override it. The register presents the result on the next rising edge after both inputs have arrived. The deadline comparison includes equality.

### Clock_edges

左右兩圖皆使用 sample tick 8、deadline tick 10，單位是測試中的時脈拍數。時脈上升緣對齊直線。輸入從前一個下降緣起保持有效，輸出畫在正緣後，陰影自截止正緣開始。這裡的第 10 拍和交通觀測的 10 ms 是不同單位。

- 左圖 60002 的索引為 00，候選表 0x4321 於第 9 拍到達，第 10 拍回傳 ID 1。期限包含第 10 拍，因此合格。
- 右圖 60003 的索引為 11，相同表格於第 10 拍才到達。表格在截止正緣才到達，因此本拍發出 deadline_miss。第 11 拍保留 ID 4 供診斷，eligible 維持低電位。
- 在此次 RTL 中，兩項 have 狀態會一直保留到重置或下次合法啟動，因此 complete 在圖的尾段仍保持為真。busy 會在輸出當拍解除。

> Directed XSim tests use a fixed sample at tick 8 and a deadline at tick 10. A table accepted at tick 9 allows receipt exactly at the deadline. Arrival at tick 10 delays the result until tick 11 and triggers a missed deadline.

## 修改與驗證

在本資料夾執行，建議使用 Python 3.10 以上、ReportLab 4 和 Poppler 的 pdftoppm。腳本會優先採用系統已安裝的 Times New Roman，找不到時改用 Liberation Serif 或內建的 Times。

~~~text
python -B verify.py
python -B build.py
python -B verify.py
~~~

- parameters.json 存放作圖參數。build.py 將覆寫這個資料夾的圖檔、TeX 與 draw.io。若已手動編輯請先另存。時間軸可直接調整示意綠燈秒數，放大比例的預設標籤位置針對 300 ms 設計。若改為負餘裕的條件，需另外設計晚到示意，程式會拒絕把負值畫成正餘裕。
- 三份獨立的 .tex 都可作為 Overleaf 的主檔，以 pdfLaTeX 編譯。需要 standalone、circuitikz。安裝 newtxtext 可使字型更接近 Times。編輯幾何位置時可直接改 circuitikz 環境內的座標。附上的 PDF 由同一組座標直接繪製。要比對 TeX 排版，可使用 Overleaf 編譯圖檔。
- verify.py 預設只用 Python 標準函式庫，核對圖檔、可編輯文字及 XSim 訊號。若要查回原始資料，使用 python -B verify.py --study ../../lead_sweep_20261213。這項原始研究核對固定使用交付時的參數。
- rtl/edge_trace.csv 來自 XSim 2025.2。獨立的 tb_edges.sv 以原版 elastic_selector.sv 逐拍執行兩組定向測試，各跑第 0 至 12 拍。每個正緣後檢查狀態與輸出，26 筆均吻合。rtl/check_edges.py 會以參數檔獨立核對每筆訊號。若要再跑模擬，在有 Vivado 2025.2 的 Windows 主機上指定新的短工作路徑，例如 python -B rtl/check_edges.py --work C:/Temp/ta_edge_01 --amd C:/AMDDesignTools/2025.2。程式只使用模擬器，無須連接開發板。

