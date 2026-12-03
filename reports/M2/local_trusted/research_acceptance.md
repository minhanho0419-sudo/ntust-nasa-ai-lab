# M2 Research Acceptance

| 欄位 | 值 |
| --- | --- |
| WORK_ITEM_ID | M2-RESEARCH-ACCEPTANCE-001 |
| PARENT_WORK_ITEM | M2-FD001-PROFILE-001 |
| REVISION | LOCAL_TRUSTED_FILES |
| 審查人 | STUDENT-RESEARCH |
| 審查日期 | 2026-12-03，Asia/Taipei |
| 本地補驗時間 | 2026-12-03T12:34:23.949942+08:00 至 2026-12-03T12:34:30.487597+08:00 |
| REVIEWED_COMMIT_ID | 0628c49e8389a60e83891fdf2b134e89e14ae01e |
| GOVERNANCE_COMMIT_ID | 0628c49e8389a60e83891fdf2b134e89e14ae01e |
| AGENTS_BLOB | dcba9f2e66cf648d2924718f1f2e245ade337dc1 |
| SOURCE_TRUST | USER_TRUSTED_LOCAL |
| SUBSTANTIVE_REVIEW | PASS |
| RESEARCH_ACCEPTANCE | BLOCKED |
| ACCEPTANCE_RECORD_COMMIT_ID | NOT_CREATED |
| MAIN_FINAL_ACCEPTANCE | PENDING |

資料與分析的實質審查通過。整份工單的交付驗收因 GitHub 寫入權限阻塞。正式 Acceptance、Return 與本次補驗證據尚未保存至遠端，須完成保存及 Research 讀回後才可關閉此缺項。

## 審查方法與證據

Research 從 GitHub 固定目標 Commit 讀取全部 local_trusted 交付內容、分析及驗證程式，以及 AGENTS.md、ROADMAP.md、WORK_ITEM.md、DECISIONS.md。逐項檢視 schema、manifest、validation、raw 索引、Profile、執行證據、CSV、SVG XML、趨勢觀察、Data Contract 與查詢範例。

Research Own Worker 在本地執行有限補驗。Research 另行讀取完整補驗 JSON 的實際命令、stdout、stderr、Exit Code、雜湊、blob 及逐檔比對結果，並與遠端程式及資料內容核對。結論依此實質審查形成。

目標證據根目錄為 https://github.com/minhanho0419-sudo/ntust-nasa-ai-lab/tree/0628c49e8389a60e83891fdf2b134e89e14ae01e/reports/M2/local_trusted 。本次補驗原始輸出見 acceptance_evidence/local_reproduction.json，遠端保存失敗見 acceptance_evidence/save_errors.json。這兩份相對連結對應本地交付資料，遠端尚未存檔。

| 驗收項目 | 核對依據及方法 | 實質結果 |
| --- | --- | --- |
| 指定版本與輸入身分 | 29 個本地 tracked 檔案 Git blob 與目標 tree 一致。三檔雜湊與 manifest、歷史紀錄一致 | PASS |
| 結構與語意 | train 20631×26、test 13096×26，各100 Unit。RUL 100×1。嚴格ASCII、空白分隔、無表頭。結構驗證與使用者採用的語意分開記錄 | PASS |
| 欄位與 raw 索引 | Unit/Cycle為第1/2欄，設定3–5欄，Sensor1–21為6–26欄。逐列重讀全部33727個train/test索引及100個RUL索引 | PASS |
| 品質與 RUL 映射 | 唯一鍵、順序、缺口、有限數值、全部欄位摘要及母體變異重算一致。RUL有效行i對應test Unit i，確認ID1–100及數量 | PASS |
| 執行順序及重跑 | 歷史兩次執行均先記DATA_VALIDATION=PASS再開始分析。本次profile及獨立verify均Exit0，14/14確定性衍生檔逐位元組一致 | PASS |
| raw 抽樣 | train/test各Unit1、51、100首末Cycle，Sensor2、9、21，依實體行與欄位重讀一致 | PASS |
| 趨勢與圖表 | train Unit1/51、Sensor2/9共4組，810個CSV原始值、SVG座標、區間、端點差、min/max及來源定位逐點一致 | PASS |
| Data Contract | schema、split鍵、查詢JSON、錯誤、缺值與索引規則、RUL限制及Evidence Prompt欄位足以供M3實作。範例train/Unit1/Cycle1/Sensor2回指第1行第7欄641.82 | PASS |
| 原始檔穩定性 | 三檔分析前後SHA-256一致 | PASS |
| 正式紀錄保存 | create_tree及create_file均HTTP403，main讀回仍是目標Commit，未產生紀錄交付Commit | BLOCKED |

## 三檔 SHA-256

| 檔案 | SHA-256 |
| --- | --- |
| data/FD001/train_FD001.txt | 963b5e22825b34d8b21c69e1aeb4af3e647050eb672ee8834ba4b5d91d2de0f8 |
| data/FD001/test_FD001.txt | 3cda7109ce17bafb5443f2ac926cfcf88154b941b8c4cf95eb55d1ddd6f52851 |
| data/FD001/RUL_FD001.txt | a19c8ec94931949d0485bdc35118206e9c81c4547b422efb9cf86f4ceddbceca |

## 觀測、推論、未知與限制

- 直接觀測包括三檔結構、感測值、描述統計與端點差。train與test均無缺值、重複觀測鍵、逆序或Cycle缺口。RUL有29筆相同值的後續出現，保留全部索引位置。全檔常數Sensor為1、5、10、16、18、19。
- 推論及採用約定包括train完整退化、test截斷及RUL末端壽命語意，來源信任為USER_TRUSTED_LOCAL。RUL無顯式Unit欄，行序對齊依工單約定與結構一致性採用。
- 三個文字檔無逐Cycle健康狀態、故障類別或故障起點欄。RUL檔提供test末端標籤。train的max_cycle−cycle及test的endpoint_rul+max_cycle−cycle為回顧性衍生標籤，依賴完整軌跡或末端真值。
- Sensor及設定的物理名稱、單位缺少已核證映射，標記UNKNOWN。趨勢無法單獨支持故障診斷、故障起點、健康分數或即時RUL。
- 本次成果未建立正常baseline或告警門檻，未產生故障概率。端點差僅描述兩端，不代表整段單調。各圖Y軸獨立縮放，跨圖視覺振幅不能直接比較。
- SVG已核對XML標題、座標與資料一致性；本次未進行視覺渲染或瀏覽器UAT。此為M2資料證據審查，網站功能需後續階段驗收。
- 本地git status因Permission denied以128退出，無工作區clean聲明。程式與證據內容身分由29個Git blob對照確認。

## 阻塞與解除條件

GitHub create_tree與contents create_file均回403 FORBIDDEN，Resource not accessible by integration。替代寫入方式仍失敗，未建立遠端Commit。最小解除條件為具備此repository寫入權限的Research Own Worker，將兩份正式紀錄及補驗證據Commit並Push至main，再交Research讀回核對。既有程式與原始資料保持唯讀。MAIN_FINAL_ACCEPTANCE=PENDING，NEXT_ROLE=STUDENT-MAIN。


## ARCHIVE_AND_VERIFY 追加紀錄

本輪診斷時間為 2026-12-03T12:54:17+08:00。完整命令、起訖時間、Exit Code、stdout、stderr 見 [本地封存診斷](acceptance_evidence/archive_local_diagnostics.json)。既有完整審查與歷史結果保留。

| 項目 | 本輪實際結果 |
| --- | --- |
| 專案根目錄 | C:/Users/User/Desktop/20261123_AI/20261123_AI |
| git rev-parse --is-inside-work-tree | Exit 0，true |
| HEAD | 0628c49e8389a60e83891fdf2b134e89e14ae01e |
| 分支 | main |
| origin | https://github.com/minhanho0419-sudo/ntust-nasa-ai-lab.git |
| git status --porcelain=v1 | Exit 128，fatal: this operation must be run in a work tree |
| git --git-dir=.git --work-tree=. status --porcelain=v1 | Exit 128，相同工作樹錯誤 |
| 明確 git -C 絕對路徑 | Permission denied |
| gh auth status、gh api user、viewerPermission | EXECUTABLE_NOT_FOUND，未啟動程序，無程序 Exit Code |
| git ls-remote origin refs/heads/main | Exit 128，Could not resolve host: github.com |
| LOCAL_GIT_AUTH | UNVERIFIED |
| LOCAL_GIT_WRITE_PERMISSION | UNVERIFIED |
| RESEARCH_ACCEPTANCE | BLOCKED |
| ACCEPTANCE_RECORD_COMMIT_ID | NOT_CREATED |
| MAIN_FINAL_ACCEPTANCE | PENDING |

本輪本地認證與寫入權限尚待實測。gh 缺失不代表 Git 必須安裝 gh，也不證明學生本地 Git 無 Push 權限。Git 工作區可靠狀態未取得，遠端 DNS 連線失敗，因此本輪未執行 Commit 或 Push。工作區 clean 狀態維持 UNVERIFIED。

歷史 GitHub integration 的 create_tree／create_file HTTP 403 與本輪本地 Git 狀態、CLI 可用性及 DNS 問題分開記錄。最小解除條件為在能可靠執行 git status 並能連線 GitHub 的學生本機 Worker 介面保存授權完整紀錄及證據，再實測既有認證與 Push 權限，成功推送後交 Research 從 GitHub 讀回。NEXT_ROLE=STUDENT-MAIN。


## Worker 接續存檔紀錄 · 2026-12-03

M2-RESEARCH-ACCEPTANCE-001／RESUME_ARCHIVE_AND_VERIFY／COMMAND_DISPATCHED。學生本機 Git 工作樹、狀態及遠端 main 讀取成功，均以 Exit Code 0 完成。本機 HEAD、GitHub main、審查版本及治理版本相同。先前 GitHub integration HTTP 403、受限環境的工作樹及 DNS 診斷保留為歷史證據。SUBSTANTIVE_REVIEW=PASS（沿用 Research 原審查）。正式交付待本地 Git Push，之後由 STUDENT-RESEARCH 獨立從 GitHub 固定 Commit 讀回。MAIN_FINAL_ACCEPTANCE=PENDING。
