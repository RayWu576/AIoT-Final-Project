# IEEE ICCE-TW 2027 英文會議稿

[回到課堂資料](../README.md)

[開啟英文論文](TrafficAgent_ICCE_TW_2027.pdf)

**Separating Preparation Time from Observation Cutoff in Fixed-Cycle Traffic Signal Control**

Po Sheng Wei · Jen Kai Chen · Chi Jui Wu

## 文件用途

目前版本是課程所需的 conference style draft。依 [IEEE ICCE-TW 投稿格式](https://www.icce-tw.org/sguideline.html)，採 IEEEtran、US Letter、英文 10 pt 雙欄。圖、表與參考文獻均計入 2 頁。本文將事前準備、末段選配時、閉迴路延誤分開評估。1 個 clock cycle 僅涵蓋準備完成後的選表與寫入。

## 編輯與編譯

- [authors.tex](authors.tex) 管理作者順序及姓名。PDF 的作者中繼資料會同步更新。
- [main.tex](main.tex) 為主檔，讀入 [文獻](references.bib) 及 [截點圖](cutoffs.pdf)。保留檔案的相對位置。
- 可在此資料夾執行 `tectonic main.tex`，或用安裝 IEEEtran 的 TeX 環境依序執行下列指令。

```
pdflatex main.tex
bibtex main
pdflatex main.tex
pdflatex main.tex
```

將產出的 main.pdf 核對後另存為 TrafficAgent_ICCE_TW_2027.pdf。正式送出前，由全體作者確認姓名、排序、單位、聯絡方式、致謝與工具使用說明，並檢查頁數、圖表、字型與當期要求。本文尚未送至會議系統。

## 本層檔案

- [authors.tex](authors.tex)
- [cutoffs.pdf](cutoffs.pdf)
- [main.tex](main.tex)
- [references.bib](references.bib)
- [TrafficAgent_ICCE_TW_2027.pdf](TrafficAgent_ICCE_TW_2027.pdf)
