# TrafficAgent 論文圖表工具

在 plots 資料夾執行一行就能從 data 下的五份 CSV 重新產生三張圖及三張表。程式不連網、不操作開發板，也不需要啟動 SUMO。

~~~bash
python build_plots.py
~~~

需要 Python 3.10 以上與 ReportLab。本次使用 ReportLab 4.4.9。PDF 及 SVG 可直接使用。高解析 PNG 預設寬 2,600 像素，需要 Poppler 的 pdftoppm 在系統 PATH 內。若只要向量圖與 LaTeX 表格，使用下列指令。

~~~bash
python build_plots.py --png-width 0 --out revised
~~~

可用 --data 指定另一個包含同名 CSV 的資料夾，用 --fonts 指定含有 times.ttf、timesbd.ttf、timesi.ttf 的字體資料夾。Windows 預設讀取 C:/Windows/Fonts，其他環境如缺少這些字體，會使用 PDF 標準 Times。圖內文字、軸範圍和配色在 build_plots.py，三組資料分別由 cutoffs、timing、delay 函式處理。這套座標範圍與檢查條件對應本次研究設計，若更改模擬樣本數、截止點或時脈，需要連同函式內的標註與軸範圍調整。

## 論文使用

將整個 plots 資料夾放在主 .tex 旁，保留相對路徑。前言區加入 graphicx 與 booktabs。正文可一次載入三張圖，或只複製 paper_figures.tex 中需要的段落。各表格可單獨載入，內含標題與標籤。

~~~tex
\usepackage{graphicx}
\usepackage{booktabs}

% 在正文內選用
\input{plots/paper_figures}
\input{plots/tables/01_cutoff}
\input{plots/tables/02_timing}
\input{plots/tables/03_delay}
~~~

投稿篇幅有限時，建議使用主圖和不重複的數據表。簡報可用 figures 中的 SVG 或 PNG。PDF 為向量來源並在本次輸出嵌入 Times New Roman。三個 .tex 表格與圖說未在本機編譯，請依期刊版寬確認。

## 圖表與資料

| 檔名前綴 | 輸入 CSV | 讀圖重點 |
|---|---|---|
| 01_cutoff | cutoffs | 同一批 7,296 個狀態。每一列是一種最後取樣時間。橫軸表示相對完整觀測的配時分歧率，右側列出筆數與百分比。棕色方點標示 300 ms。 |
| 02_timing | thresholds、calibration、rtl_summary | 固定在 T 前 10 ms 取樣。曲線由 256 筆 KV260 備表時間回推，圖只放大 230 至 300 ms。每個條件都重用同一批實機資料。表格列出 XSim 的 11 個測試點。 |
| 03_delay | closed_loop | 300 ms 與 10 ms 截點的每車平均延誤差，單位為 ms。正值意味較晚取樣時延誤下降。圓點為全樣本，方點排除任一邊出現急煞警告的配對。水平線取自原分析的 95% 配對重抽區間。 |

時序圖以校準平均頻率 f 為基準。備表耗時 P 和最後取樣窗口 W 均以時脈拍數為單位，W = round(0.010 f)。兩個階梯的邊界分別來自 P + W 與 P + 1 拍。若觀測先到，暫存後須再花一拍鎖存。程式在 11 個 RTL 測試點逐一檢查取樣時未備妥、成功趕上與逾時筆數。曲線不是在開發板上做連續掃描的量測結果。

延誤區間使用上游分析已計算的 48 個種子整組配對重抽結果，重抽 10,000 次。整體延誤差的區間包含零，末秒首車分組在排除急煞警告後也包含零。不得據此推論整體延誤必然下降、事故風險改變或車輛搶黃燈。

資料取自 lead_sweep_20261213 的 results/cutoffs.csv、results/thresholds.csv、results/closed_loop.csv、data/calibration.csv 與 rtl/evidence/rtl_summary.csv。只保留繪圖所需輸入，不含機器名稱或線材序號。

