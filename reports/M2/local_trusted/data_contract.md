# FD001 Local Data Contract · LOCAL_TRUSTED_FILES

本版本以 `USER_TRUSTED_LOCAL` 為來源信任決策。以三個本機文字檔和結構驗證即可重跑。請搭配 [M2 欄位位置表](../data_dictionary.md) 使用。兩版本的差異以本文件為準。

## Schema、索引和查詢語意

| 輸入 | 原始位置（1-based） | 型別及語意 |
| --- | --- | --- |
| train / test | 1 | 正整數 Unit，只有在所屬 split 內有意義 |
| train / test | 2 | 正整數 Cycle，該 Unit 的觀測週期 |
| train / test | 3、4、5 | 有限十進位，依序為運轉設定 1、2、3 |
| train / test | 6–26 | 有限十進位，Sensor 1–21，位置為 `sensor + 5` |
| RUL | 1 | 非負整數，對應 test Unit 最後觀測 Cycle 之後的剩餘週期 |

train 按工單採完整退化軌跡語意，test 為截斷軌跡。測試末端標籤是 RUL 向量的約定語意。結構檢查核對欄位、型別、鍵與對齊條件。三項操作設定及 Sensor 的物理名稱與單位為 `UNKNOWN`。

資料鍵是 `(split, unit_id, cycle)`，指定 Sensor 對應一個原始欄位。同號 train/test Unit 保持各自的序列。讀取嚴格 ASCII、無表頭，每實體行按連續空白切分，首尾空白僅作分隔。空白行記錄後略過，實體行號仍包含它們。欄寬不符、缺欄、非數值、非有限值或鍵格式不符會使資料驗證失敗。重複資料列以拆分後的原始 token 比較，重複值可保留；重複軌跡鍵使資料不可供查詢。Unit、Cycle 及 Sensor 選項按數字升冪，缺口不插值也不跨缺口連線。索引保持原始物理次序。

[raw 索引](raw_index.json) 的 `splits` 以 train、test、rul 分組，每組提供共用 `source_file`、`source_sha256` 及 `rows`。train/test 列序是 `[unit_id, cycle, physical_line]`，組名即 split。RUL 列序是 `[valid_row, physical_line, column_position, test_unit_id, test_endpoint_cycle]`。三組以索引欄名列依序解讀，每個數字位置均以 1 為起點。表內不保存感測器原始數值。解析示例可用查詢範例中的索引鍵讀取 train 原始第 1 行，再取第 7 欄，得到 `641.82`。

RUL 沒有顯式 Unit 標籤。第 i 個非空的有效資料列映射到 test Unit i，取該 Unit 的最大觀測 Cycle 為末端。驗證要求 RUL 列數與 test Unit 數相等，且 ID 恰為 1 至 N。回顧性標籤採 train `max_observed_cycle - cycle`，test `endpoint_rul[unit_id] + max_observed_cycle - cycle`。前者依完整未來退化軌跡，後者依觀測末端與提供的末端真值。兩者僅供事後分析或驗證；實時推論無法使用未知未來資料。RUL 證據一併保存標籤檔路徑、SHA-256、行號與第 1 欄，以及對應 test Unit 和末端 Cycle。

## Request / response

查詢接收一個 JSON 物件，`split` 為 `train` 或 `test`，`unit_id`、`cycle`、`sensor` 為 JSON 整數（布林不適用）。`cycle_start`、`cycle_end` 兩者同時省略時採所選 Unit 的首末觀測 Cycle，同時提供時須為已觀測 Cycle，`start <= cycle <= end`。區間含兩端，按 Cycle 升冪返回已觀測點，若只有選取點則回傳一個元素。點的 `raw_value` 使用原始 token 字串，保留小數尾位及符號；計算時轉成有限十進位。即時來源使用被驗證的同一檔案雜湊。

```json
{"split":"train","unit_id":1,"cycle":1,"sensor":2,"cycle_start":1,"cycle_end":1}
```

成功回應包含 `status: "ok"`、`dataset`、`source_trust`、`split`、`unit_id`、`sensor`、`selected_cycle`、`cycle_start`、`cycle_end`、`points`。每個點包含 `cycle`、`raw_value`、`source_file`（專案相對路徑）、`source_sha256`（小寫 64 位 hex）、`physical_line`、`column_position`。完整成功 JSON 由真實資料生成，見 [查詢範例](query_example.json)。

錯誤回應格式為下列 JSON，`field` 在無適用欄位時為 `null`：

```json
{"status":"error","error":{"code":"CYCLE_NOT_FOUND","field":"cycle","message":"Cycle was not observed for this unit."}}
```

| 狀況 | error.code |
| --- | --- |
| 請求缺欄、型別錯誤 | `INVALID_REQUEST` |
| split 值不支援 | `INVALID_SPLIT` |
| split 合法但 Unit 不存在 | `UNIT_NOT_FOUND` |
| 選定 Unit 無該 Cycle | `CYCLE_NOT_FOUND` |
| Sensor 超出 1–21 | `INVALID_SENSOR` |
| 區間欠缺單一邊界、邊界未觀測、逆序或未包含所選 Cycle | `INVALID_CYCLE_RANGE` |
| 檔案缺失或不可讀 | `SOURCE_UNAVAILABLE` |
| 欄位解析、鍵唯一性、RUL 映射或內容完整性驗證失敗 | `DATA_VALIDATION_FAILED` |

## Evidence Prompt

每份 Prompt 須包含資料集與信任標記、split、檔案與 SHA-256、選取 Unit/Cycle/Sensor、閉區間、實際原始值及逐點行列位置、衍生摘要和公式、納入筆數及排除規則、由原始 token 到數值的轉換、物理名稱或單位的 UNKNOWN、模擬資料與回顧性 RUL 限制。摘要使用該 Unit × Sensor 的觀測值，不以趨勢或常數性推定故障起點或即時壽命。M3 尚待授權，本契約供其實作與驗收。
