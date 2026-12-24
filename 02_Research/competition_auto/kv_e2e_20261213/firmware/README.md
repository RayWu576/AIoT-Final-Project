# MicroBlaze 韌體

[上一層](../README.md)　·　[離線導覽](../../../../START_HERE.html)　·　[研究摘要](../../../../AI_CONTEXT.md)

從 `NOTES.md` 看執行環境，再由 `client.c` 追蹤 MicroBlaze 如何取得輸入、呼叫 `src` 中的配時程式並回傳結果。`crt.S` 與 `ram.ld` 負責啟動及記憶體配置，`build.py` 定義建置步驟。主機上的替代測試只檢查計算流程，板上時間以 `board` 資料為準。

## 往下查找

| 資料夾 | 用途 |
| --- | --- |
| [src/](src/README.md) | 追蹤分段計算與推論函式。 |

## 本層檔案

- [build.py](build.py)
- [client.c](client.c)
- [crt.S](crt.S)
- [firmware.json](firmware.json)
- [firmware.mem](firmware.mem)
- [host_mock.log](host_mock.log)
- [image_mock.log](image_mock.log)
- [mb_check.c](mb_check.c)
- [mock.c](mock.c)
- [mock.py](mock.py)
- [NOTES.md](NOTES.md)
- [ram.ld](ram.ld)
- [steps.c](steps.c)
