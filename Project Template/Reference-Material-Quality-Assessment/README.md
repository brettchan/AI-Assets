# 參考資料品質評估框架 (Reference Material Quality Assessment Framework)

一個可重複使用的專案框架：讓 AI Agent（Claude Code / Cowork 或 OpenAI Codex CLI）以一致的標準，對你搜集的參考資料進行分類、品質評估，並產出評估報告。

## 建立新專案三步驟

1. **複製框架**：複製整個資料夾為新專案，清空 `sources/`、`work/`、`report/` 的內容（保留資料夾結構）。

   ```bash
   cp -R ref-eval-framework my-new-eval-project
   cd my-new-eval-project
   rm -rf sources/* work/inventory.json work/rubric.md work/evaluations/* report/*
   ```

2. **放入待評估文件**：把要評估的文件複製進 `sources/`。

3. **啟動 Agent 並簡述需求**：告訴 Agent (a) 資料的主題大綱、(b) 你希望的分類類別、(c) 評估標準與條件。Agent 會依 `rules/workflow.md` 的六階段 SOP 執行。

## 啟動指令

**Claude Code / Cowork**：直接在專案資料夾開啟即可，`CLAUDE.md` 會自動載入。

**Codex CLI**（需啟用網路存取，評估流程需要外部查證）：

```bash
codex -s workspace-write -c 'sandbox_workspace_write.network_access=true'
```

> 注意：macOS 上 config.toml 的 `network_access = true` 有 silently ignored 的已知問題（openai/codex#10390），建議用上面的 CLI 參數，且 Agent 會在 Phase 0 實測連線確認。

## 流程概要

| Phase | 內容 | 你需要做什麼 |
|-------|------|--------------|
| 0 | 環境檢查（實測網路連線） | 若失敗，依提示啟用網路後重啟 |
| 1 | 盤點 `sources/`（`scripts/inventory.py`） | — |
| 2 | 產生評估 rubric | **審閱並核准 `work/rubric.md`**（必要關卡） |
| 3 | 逐份評估，結果落地 `work/evaluations/` | — |
| 4 | 一致性檢查（scripts + 語意檢查） | — |
| 5 | 產出報告至 `report/` | 審閱報告 |

## 品質一致性機制

- **固定 rubric**：所有文件套用同一張經你核准的評分表，杜絕標準漂移。
- **中間檔落地**：每份文件的評估獨立成檔，可抽查、可續作、不受 context 長度影響。
- **長文件規則**：長 PDF 依 `rules/evaluation-rules.md` 先做結構化擷取再評估。
- **機械驗證**：`validate_evaluations.py` 檢查欄位完整性與遺漏；`consistency_check.py` 標記同類來源的評分離群值。
- **證據分級**：每項評分標示 direct（直接證據）或 indirect（間接推估），不給偽精確結論。

## 目錄結構

```
├── CLAUDE.md / AGENTS.md   Agent 入口（內容相同，分別給 Claude / Codex）
├── rules/                  作業規則（單一事實來源，英文）
├── scripts/                盤點與驗證工具（Python 3, stdlib；頁數統計需 pypdf）
├── sources/                待評估文件（唯讀）
├── work/                   inventory、rubric、逐份評估中間檔
└── report/                 最終報告
```
