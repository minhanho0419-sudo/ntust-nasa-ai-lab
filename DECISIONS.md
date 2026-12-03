# 決策紀錄

日期採工單執行當日（台北時間）。授權來源為學生正式下發的 WO-M0-001。

| 日期 | 決策 | 理由 | 授權來源 | 影響 |
| --- | --- | --- | --- | --- |
| 2026-11-23 | 批准 M0 及公開 GitHub 同步 | 建立可由 Brain 獨立驗證的治理基線 | 學生，WO-M0-001 | 可初始化 Git、Commit、建立公開儲存庫及 Push。首次公開僅限四份治理文件。 |
| 2026-11-23 | 儲存庫命名為 `ntust-nasa-ai-lab` | 提供固定的專案識別與驗收位置 | 學生，WO-M0-001 | 同步至已確認學生帳號下的同名目標。 |
| 2026-11-23 | 最終交付本地 FD001 健康分析網站，M1 先用合成資料練習 | 先以有限資料建立可重現派工與證據流程 | 學生，WO-M0-001 | M1 須實測預期六筆資料，網站須支援選擇、查詢、趨勢及 Evidence Prompt。 |
| 2026-11-23 | MAIN、Research、Engineering 分工並按所屬 Brain 回報 | 明確劃分協調、資料定義和工程交付責任 | 學生，WO-M0-001 | Worker 回所屬 Brain，Brain 驗收後回 MAIN，學生保留最終決策與授權。 |
| 2026-11-23 | 單一 `main`、循序開發 | 維持共同驗收基準並管理里程碑依賴 | 學生，WO-M0-001 | 下一位 Worker 須等前項驗收與 MAIN 授權。 |
| 2026-11-23 | 派工前讀取遠端最新 `AGENTS.md` | 讓每次派工使用現行治理規則 | 學生，WO-M0-001 | 各 Brain 須從 GitHub `main` 讀取並要求 Own Worker 遵守。 |
| 2026-11-23 | Worker Commit 並 Push，Brain 從 GitHub 驗收 | 讓交付與審查可指向同一版本 | 學生，WO-M0-001 | Brain 記錄實際 Commit ID 並核對四份完整文件後才可回報 PASS。Worker 完成後回報 READY_FOR_BRAIN_REVIEW。 |
| 2026-11-23 | 首次建立採 BOOTSTRAP | 遠端治理基線可能尚未建立 | 學生，WO-M0-001 | 保留查詢證據，依授權建立。遇到認證、權限或連線失敗須附證據回報 BLOCKED。 |
| 2026-11-23 | 原始資料唯讀並保留來源追溯 | 維護原始證據並使衍生結果可重現 | 學生，WO-M0-001 | 保存來源定位與轉換紀錄，僅寫入工單授權範圍。 |
| 2026-11-23 | 回報原生 Commit ID 及額外 SHA-256 | 同時提供 Git 物件識別與工作單指定的內容摘要 | 學生，WO-M0-001 | 用 `git rev-parse HEAD` 取完整 ID，用 `git rev-parse --show-object-format` 取物件格式。另對 `git cat-file commit HEAD` 的原始輸出位元組計算 SHA-256，保留原始換行及編碼。 |
| 2026-11-23 | 暫緩 M1 並直接執行 M2 | 學生調整里程碑順序，由 MAIN 核准 | 學生及 MAIN，M2-FD001-PROFILE-001 | M1 為 DEFERRED、驗收未完成。M2 先交 Research，MAIN 最終驗收 PENDING，M3 需另行授權。 |
| 2026-11-23 | 用官方 ZIP 核對 FD001 並按檔案用途解析 | 追溯原始輸入並防止混用 train/test 同號 Unit | 學生及 MAIN，M2-FD001-PROFILE-001 | 嚴格 ASCII、空白分隔、無表頭。以精確數值判斷常數，保留重複列，異常停止。物理名稱及單位無可核對映射時標記 UNKNOWN。 |
| 2026-11-23 | 公開提交 M2 授權衍生物 | 支援 Brain 獨立核對並保留本地原始檔 | 學生及 MAIN，M2-FD001-PROFILE-001 | 僅提交程式、報告、驗證證據與授權治理更新。原始檔與參考 ZIP 留在本地。 |
| 2026-12-03 | M2 採 USER_TRUSTED_LOCAL | 依學生信任決策，核心可在只有三個文字檔時執行 | 學生及 MAIN，M2-FD001-PROFILE-001 LOCAL_TRUSTED_FILES | 先驗證三檔，雜湊一致才可沿用舊成果。歷史 NASA ZIP/PDF 比對留為選用功能。M1 維持 DEFERRED、M3 待另行授權。 |
| 2026-12-03 | 驗證 PASS 後補齊可查詢索引與品質證據 | 保存物理行號、RUL 行序、趨勢和可重算統計 | 同版工單 | 原始檔維持唯讀，新增母體標準差及局部合規原始值趨勢。Research 驗收 PENDING_BRAIN_REVIEW，MAIN 最終驗收 PENDING。 |

| 2026-12-03 | 追加 M2 Research 原文及證據封存 | 保留原審查及兩類歷史診斷，供獨立讀回 | MAIN 封存授權及 STUDENT-RESEARCH 接續工單 M2-RESEARCH-ACCEPTANCE-001 | 學生本機 Git 工作樹、狀態及遠端 main 讀取成功，均以 Exit Code 0 完成。本機 HEAD、GitHub main、審查版本及治理版本相同。先前 GitHub integration HTTP 403、受限環境的工作樹及 DNS 診斷保留為歷史證據。SUBSTANTIVE_REVIEW=PASS（沿用 Research 原審查）。正式交付待本地 Git Push，之後由 STUDENT-RESEARCH 獨立從 GitHub 固定 Commit 讀回。MAIN_FINAL_ACCEPTANCE=PENDING。 |
