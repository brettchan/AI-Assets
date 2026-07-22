# AGENTS.md

## AI 協作規則

- `AGENTS.md` 是本專案的規範來源；`README.md` 是人類操作手冊，`STATUS.md` 是目前狀態與接續入口。
- 功能開發、治理調整或多檔案變更，先提出精簡執行計畫；使用者明確同意直接執行時除外。
- 在里程碑、暫停或交接前更新 `STATUS.md`，只記錄已證明的狀態、未完成工作、測試、風險與下一步。
- 恢復工作時先讀 `STATUS.md`、`README.md` 與實際 workspace；若對話記憶與檔案衝突，以檔案與可驗證結果為準並指出差異。
- 未經明確要求，不得把 pending candidate 自動收錄、拒絕、安裝或執行。

## 專案角色

這個專案是可重用的 Agent Skill／Prompt 知識庫框架，管理可被人與 AI agent 使用的 Skills 與 Prompts。

目標：把散落的 Skills 和 Prompts 整理成可理解、可比較、可查找、可驗證、可重用的治理型 KB。

## 架構

| 層級 | 路徑 | 角色 |
|------|------|------|
| Intake | `intake/pending/` | 候選材料暫存，尚未決定是否納管 |
| Rejected | `intake/rejected/` | 不收錄的審查歷史，保留 `NOTES.md` 改名後的單檔紀錄 |
| Skills | `skills/` | 已納管的 skill packages |
| Prompts | `prompts/` | 已納管的 prompt packages |
| Registry | `registry/` | 總索引與推薦組合 |
| Templates | `templates/` | 建立新項目時使用的範本 |
| Validation | `validation/` | 新 skill/prompt 的練習、驗證、微調工作目錄，不屬於正式納管內容 |

## 檔案角色

| 檔案 | 說明 |
|------|------|
| `META.md` | 治理 metadata，YAML frontmatter，供 Dataview 查詢 |
| `NOTES.md` | 個人觀察、AI 討論紀錄、使用心得；在 rejected 流程中會改名保留 |
| `SKILL.md` | 只有自建 skill 才需要，外部 skill 用原始檔 |
| `PROMPT.md` | Prompt 本文 + 使用說明 |
| `source.md` | 來源、版本、授權、upstream 與本地 adaptation 紀錄 |
| `examples/` | 輸入/輸出範例，V1 不做額外治理 |

## 狀態定義

### `META.md`

| status | 定義 |
|--------|------|
| `active` | 已納管，可使用 |
| `archived` | 不再使用，保留歷史 |

`META.md` 的 `status` 預設為 `active`。`pending` 不使用在 `META.md`，而是由 `intake/pending/` 的資料夾語意表達。

### `NOTES.md`

| status | 定義 |
|--------|------|
| `pending` | candidate 尚在評估中 |
| `rejected` | 不收錄，保留審查紀錄 |
| `active` | 已納管後的工作筆記，可選填 |

### `confidence`

| confidence | 定義 |
|-----------|------|
| `low` | 已收錄但尚未充分測試 |
| `medium` | 測試過，有已知限制 |
| `high` | 反覆使用，穩定可靠 |

## 標準操作

### Intake（新增候選）

**Skill**
1. zip 解壓到 `intake/pending/skills/<name>/`，或建立 `source.md` 記錄 URL/來源摘要。
2. 建立 `NOTES.md`，至少包含 frontmatter：`name`、`type`、`status`、`created`、`source_type`、`source_ref`。
3. 請 AI 先做 `Quick Review`，並把分析結果記錄在 `NOTES.md`。
4. 決策：收錄 → mv 整個目錄到 `skills/<slug>/`，新增 `META.md`。
5. 決策：不收錄 → 將 `NOTES.md` 改名移到 `intake/rejected/skills/<name>.md`，刪除原始 skill 檔案。

**Prompt**
1. 建立 `intake/pending/prompts/<name>/PROMPT.md`，放入 prompt 本文。
2. 可選：加入 `examples/`。
3. 建立 `NOTES.md`，至少包含 frontmatter：`name`、`type`、`status`、`created`、`source_type`、`source_ref`。
4. 請 AI 先做 `Quick Review`，並把分析結果記錄在 `NOTES.md`。
5. 決策：收錄 → mv 整個目錄到 `prompts/<slug>/`，新增 `META.md`。
6. 決策：不收錄 → 將 `NOTES.md` 改名移到 `intake/rejected/prompts/<name>.md`，刪除原 prompt 本體與 examples。

### Intake Review 規則

#### 預設層級

- 所有 intake candidate 預設只做 `Quick Review`。
- `Quick Review` 的目標是建立可比較、可追溯、可控成本的初步治理判斷，不是完整 code audit。
- 除非我明確要求，AI 不得自動升級成 `Full Review`。

#### `Quick Review` 最小讀取範圍

- 優先讀取入口與治理相關檔案：`SKILL.md`、`PROMPT.md`、`README.md`、`source.md`、安裝說明、依賴檔、明顯入口腳本。
- 若存在 `scripts/`，預設只看第一層檔名與明顯入口檔，不遞迴展開整個實作。
- 若存在設定或依賴檔，例如 `package.json`、`requirements.txt`、`pyproject.toml`、plugin manifest，可納入 `Quick Review`。
- 預設不全量閱讀 `references/`、`examples/`、assets、測試資料或大型文件，除非它們是判斷用途或風險所必需的最小資訊來源。

#### URL / Repo Candidate 邊界

- `source_ref` 若是網址，預設只做 `Quick Review`。
- 不得因為 candidate 是 repo URL 就自動遞迴 parse 整個 repository。
- 優先讀取 repo 首頁摘要、`README.md`、主入口檔、安裝說明與依賴檔。
- 除非我明確要求，AI 不得自動展開全部目錄、全部 source tree、全部 `examples/` 或全部 `references/`。

#### Review Triggers

- 若 `Quick Review` 發現以下任一情形，僅可在 `NOTES.md` 中明確標記，不得自動升級成 `Full Review`：
  - 存在 `scripts` 或其他可執行檔
  - 存在 install steps 或安裝命令
  - 觀察到 network access、外部 API、下載行為
  - 觀察到 credentials、secrets、tokens、敏感設定檔處理
- 標記時必須寫出觸發原因、涉及檔案與初步風險判斷。
- 是否進一步做 `Full Review`，由我人工決定。

#### `NOTES.md` 最低必備欄位

- `Summary`
- `Files Reviewed`
- `Findings`
- `Review Triggers`
- `Permission Scope`
- `Risk Level`
- `Recommendation`
- `Open Questions`
- `Decision Log`

#### Active Package 一致性契約

- `skills/<slug>/META.md` 的 `installed` 為必填布林值，不可省略。
- `installed: true` 表示在你的主要 Codex 使用環境中可直接呼叫，不需要再做複製、安裝或納管動作。
- `installed: true` 的可接受驗證來源包含：
  - `~/.codex/skills/`
  - workspace `.agents/skills/`
  - 已存在的 bundled / curated plugin skill cache
- `installed: false` 表示此項目目前只是 KB 已納管資產，尚不能假設可直接執行。
- 若當下無法驗證是否已安裝，預設先寫 `installed: false`，並在 `NOTES.md` 或 `Decision Log` 補充原因。
- `skills/` 與 `prompts/` 下的 active package 原則上都應保留 `NOTES.md`；若是 direct ingest 或特殊補錄，也應補一份最小治理紀錄。
- `SKILL.md` 只允許在「刻意設計成 KB 導覽 / family hub、而非可執行 skill」時缺席。
- 這類例外必須同時滿足：
  - `META.md` 明寫 `family_role: hub`
  - `META.md` 明寫 `installed: false`
  - `META.md` 或 `NOTES.md` 明確說明這是刻意的治理設計，不是漏件

#### Recommendation 規則

- `Recommendation` 只提供初步治理建議，例如：`收錄`、`保留 pending`、`reject`、`需人工複審`。
- 若存在 `Review Triggers`，應優先建議 `保留 pending` 或 `需人工複審`，而不是直接假設安全。

### Slug 規則

- 預設直接使用原始 skill name 或 prompt name。
- 若名稱重複，後綴日期：`<name>-YYYY-MM-DD`。
- 若名稱包含檔案系統不接受的字元，僅做最小 sanitization。

### Query（查找）

1. 先開 `registry/index.md`。
2. 找到目標後讀 `META.md`。
3. 需要細節再讀原始 `SKILL.md`、`PROMPT.md` 或 `NOTES.md`。

### Registry Guardrail

- `registry/index.md` 僅作為 Dataview / 查詢入口使用。
- **Agent 絕對不可以手動修改 `registry/index.md` 的內容**，除非我明確要求。
- 若需要新增人工整理的分類、推薦組合或使用說明，應優先寫入 `registry/collections.md` 或其他專門的 registry 檔案，而不是把 `index.md` 當成手工維護名錄。

### 自動健康檢查

- `scripts/kb_lint.py` 檢查 active package 結構、必填 metadata、Git tracking、active NOTES recommendation、Registry query contract 與治理文件中的 Obsidian links。
- `scripts/installed_audit.py` 比對 `META.md.installed` 與本機 `~/.codex/skills/`、workspace `.agents/skills/`、plugin cache 的實際證據；同名但內容不同時預設警告，使用 `--strict-content` 可提升為錯誤。
- `.githooks/pre-commit` 在 commit 前執行 `kb_lint.py`；失敗時阻止 commit。
- `.githooks/pre-push` 在 push 前依序執行 `kb_lint.py` 與 `installed_audit.py`；失敗時阻止 push。
- 新電腦 clone 後執行一次 `./scripts/setup_hooks.sh`，將本 repo 的 `core.hooksPath` 指向 `.githooks/` 並執行初次檢查。
- 自動檢查不得移動、收錄或拒絕 `intake/pending/` candidate；pending lifecycle 維持人工逐項決策。

### Skill 行為評測

- 共用 runner 為 `scripts/skill_eval.py`；每個已納管 Skill 的版本化設定放在 `skills/<slug>/evals/`。
- `profile.json`、`cases.csv`、rubric 與 baseline 摘要可進 Git；原始 response、JSONL trace、grader evidence 與 stderr 必須留在已忽略的 `validation/skill-evals/`。
- 評測預設按需執行，不得自行加入 pre-commit、pre-push 或 CI blocking gate。
- 評測只複製被測 Skill 到隔離的臨時工作區，以 read-only sandbox 執行；不得改寫安裝中的 Skill 或正式 package。
- `quick` 用於修改後的少量回歸；`full` 屬成本較高的完整案例集，只有使用者明確要求才執行。
- 「替 XYZ 建立驗證設定，跑第一次 baseline」表示先建立／驗證 profile，再執行 `quick` 並保存版本化 baseline 摘要。
- 「驗證 XYZ 這個 Skill」表示讀取既有 profile，以 `quick` 執行並與 baseline 摘要比較；不得把模型波動造成的單次失敗自動解讀為治理狀態變更。
- 評測機制不得移動 pending candidate、變更 `META.md.status`／`installed`／`confidence`，或手動修改 `registry/index.md`。

## 操作原則

- 優先增量納管，不做一次性大搬運。
- intake 目錄結構與 `skills/`、`prompts/` 一致，收錄只做 mv + 補 `META.md`。
- 外部 skill 的原始 `SKILL.md` 原封不動保留，不重複維護。
- `NOTES.md` 是個人觀察層，不是 skill 的執行說明。
- rejected 單檔的本質是 pending `NOTES.md` 的保留版，不另外建立摘要副本。
- `validation/` 僅用於新 skill/prompt 的測試、驗證、微調與示範工作，不應與正式 `skills/`、`prompts/` 內容混用。
