# FD001 本機驗證與品質報告

- 修訂 `LOCAL_TRUSTED_FILES`，信任 `USER_TRUSTED_LOCAL`。
- 本機輸入根目錄 `C:\Users\User\Desktop\20261123_AI\20261123_AI\data\FD001`。三檔相對路徑、大小、實體行、欄寬分布、空白行、有效列、異常行號及完整 SHA-256 見 [manifest](manifest.json)。
- `DATA_VALIDATION=PASS`。訓練與測試原始欄位完整、鍵唯一，運轉與感測器欄均為有限數值。RUL 為非負整數且與 100 個 test Unit 一對一對齊。[驗證明細](validation.json)
- 歷史三檔雜湊逐一一致。已重算並核對既有 Profile 的所有欄位，包括大小、欄位、序列、UID 範圍、常數欄與統計。沿用既有欄位語意與 M3 契約基礎。本修訂再新增母體標準差、來源行索引、趨勢及 JSON 介面。先前 NASA ZIP/PDF 比對仍保留為歷史證據及選用功能。

| 檔案 | 有效列 × 欄 | Unit | 空白行 | 缺值 | 整列重複 | 重複鍵／逆序／缺口 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| train | 20,631 × 26 | 100 | 0 | 0 | 0 | 0／0／0 |
| test | 13,096 × 26 | 100 | 0 | 0 | 0 | 0／0／0 |
| RUL | 100 × 1 | 不適用 | 0 | 0 | 29 | 不適用 |

train/test 全檔常數 Sensor 都是 01、05、10、16、18、19，逐 Unit 常數清單另列在 [Dataset Profile](dataset_profile.json)。常數依有限十進位數值精確相等判定。RUL 的重複值屬不同索引位置對應的標籤，全部保留。有效重複值均納入統計。三檔沒有非數值、非有限值或排除列。空白與異常處理規則見 [Data Contract](data_contract.md)。

三項設定及全部 Sensor 各有 N、最小值、最大值、平均值與母體標準差。平方及加總使用 80 位有效數字的 Decimal，此輸入可精確加總。先以精確有理數計算 `E[x²] − E[x]²`，分母為全部有效觀測的 N，再用 40 位有效數字開平方。獨立核對以 Fraction 及 Python `statistics.pvariance` 重算。空白行只記錄與略過，無效資料列使驗證阻塞。常數及運轉曲線不足以判定故障起點或即時剩餘壽命。

## 原始值趨勢

以下皆為 train。每列的變化量為末端原始值減首端原始值，原始端點以實體行與固定欄位尋址。圖以每組自身的 Cycle 與最小至最大值線性縮放，沒有改寫原始值或跨組共用 Y 軸。端點差值描述區間兩端，不能推論整段單調變化。完整區間和逐點來源見 CSV。

| Unit | Sensor | Cycle | 原始端點 | 末減首 | 原始端點行／欄 | 圖表與資料 |
| ---: | ---: | --- | --- | ---: | --- | --- |
| 1 | 2 | 1–192 | 641.82 → 643.54 | +1.72 | 1、192／7 | [圖](train_u1_s02.svg) · [CSV](train_u1_s02.csv) |
| 1 | 9 | 1–192 | 9046.19 → 9033.22 | −12.97 | 1、192／14 | [圖](train_u1_s09.svg) · [CSV](train_u1_s09.csv) |
| 51 | 2 | 1–213 | 641.83 → 644.11 | +2.28 | 9910、10122／7 | [圖](train_u51_s02.svg) · [CSV](train_u51_s02.csv) |
| 51 | 9 | 1–213 | 9065.98 → 9244.59 | +178.61 | 9910、10122／14 | [圖](train_u51_s09.svg) · [CSV](train_u51_s09.csv) |

[結構化觀察](trend_observations.json) 保存區間、原始定位與統計。獨立程式逐列比較 CSV 與原檔、重算觀察，並用有理數座標變換核對 SVG 的所有點，容許 0.00051 SVG 座標單位的輸出捨入差異。

## 重跑與交付

在專案根目錄執行 `python reports/M2/run_local_revision.py`，只需三個原始文字檔與儲存庫內的歷史 Profile。以額外位置參數 `reports/M2/nasa-reference.zip` 執行驗證程式時，才啟用舊 NASA ZIP/PDF 比對。

兩次獨立執行的命令、工作目錄、環境、起訖時間、分析前後雜湊、Exit Code、完整 stdout 和 stderr 以及確定性結果雜湊皆見 [執行證據](execution_evidence.json)。其中兩次 stdout 都先記錄驗證 PASS，再記錄開始品質與趨勢分析。獨立程式重讀三檔、核對全部索引與 RUL 映射，train/test 各查 Unit 1、51、100 的首末 Cycle、Sensor 2、9、21；亦重算趨勢的 810 個觀測與查詢範例。Research 可使用原始三檔重做全部核對。

本修訂交付為本目錄的 manifest、validation、raw index、Dataset Profile、四組 SVG／CSV、結構化觀察、Data Contract、查詢範例、執行證據與本報告，另含 `scripts/m2_fd001_profile.py`、`reports/M2/verify_profile.py`、`reports/M2/run_local_revision.py` 及三份授權治理追加。Research 驗收為 **PENDING_BRAIN_REVIEW**。MAIN 最終驗收為 **PENDING**。正式遠端提交與推送證據見 Worker Return。
