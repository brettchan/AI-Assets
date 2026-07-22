# Reusable AGENTS Rules Template

以下規則已整合到根目錄 `AGENTS.md`；若要把相同工作方式帶到其他專案，可複製這一節。

## Shared Workflow Rules

### Planning-First

- 功能開發、治理調整或多檔案變更，先提出精簡執行計畫。
- 使用者明確同意直接執行時可以省略 approval checkpoint。

### Checkpoint

- 使用 `STATUS.md` 作為主要接續 artifact。
- 在里程碑、暫停或交接前更新。
- 只記錄已證明狀態、未完成工作、測試、風險與下一步。

### Resume From Artifacts

- 恢復工作時先讀 `STATUS.md`、`README.md` 與實際 workspace。
- 若對話記憶與 workspace 衝突，以檔案與可驗證結果為準並指出差異。
