# Agent-Skill-Prompt-KB

可複製的 Agent Skill／Prompt 知識庫框架，用於建立新的個人或團隊 KB。

這個框架管理：

- 已正式納管的 Skills 與 Prompts
- 尚在評估中的 candidates
- rejected review history
- 本機驗證 evidence
- Codex 安裝狀態
- 按需執行的 Skill 行為評測

## 核心原則

- Pending-first：候選材料先進 intake，不直接視為已收錄。
- Quick Review by default：預設只做有邊界的初步審查。
- Governance separated from content：`META.md`、`NOTES.md` 與來源紀錄不混入執行指令。
- Registry generated from metadata：完整清單由 Dataview 查詢產生。
- Local evidence stays local：原始 response、trace 與中間產物不進 Git。
- Evaluation is on-demand：模型評測不進 commit／push hooks。

## 目錄

| 路徑 | 用途 |
|---|---|
| `skills/` | 已正式納管的 Skill packages |
| `prompts/` | 已正式納管的 Prompt packages |
| `intake/pending/` | 尚未決策的 candidates |
| `intake/rejected/` | 不收錄的 review history |
| `registry/` | Dataview index 與人工 collections |
| `templates/` | Metadata、Notes、Source、Skill、Prompt 與 Eval 範本 |
| `validation/` | 本機測試、raw traces 與 grader evidence |
| `.agents/skills/` | 選配的 workspace-local Skill 安裝位置 |
| `dist/` | 選配的分享／封裝輸出目錄 |
| `scripts/` | Lint、installed audit、hooks setup 與 Skill eval |
| `docs/` | 評測方法、歷史參考與維護文件 |
| `PRD/` | 選配的框架擴充或專案需求文件 |

## 建立新專案

1. 複製整個範本目錄並改成新專案名稱。
2. 在新目錄初始化 Git。
3. 將範本檔案加入 Git tracking。
4. 執行：

   ```bash
   ./scripts/setup_hooks.sh
   ```

5. 如要使用 `registry/index.md`，以 Obsidian 開啟專案並安裝 Dataview。
6. 更新 `STATUS.md` 的專案名稱、目標與目前狀態。

`setup_hooks.sh` 依賴 Git repository 與已追蹤的框架檔案；不要在 Git 初始化前執行。

## 查找資產

1. 先開啟 `registry/index.md`。
2. 依 `installed`、`platform`、`confidence`、`last_tested` 與 tags 篩選。
3. 找到項目後再讀：
   - `META.md`
   - `NOTES.md`
   - `SKILL.md` 或 `PROMPT.md`
   - 必要時再讀 `source.md`、`references/` 或 `examples/`

`registry/index.md` 是 metadata 查詢入口，不手工維護資產清單。情境導向推薦寫在 `registry/collections.md`。

## 新增 Skill Candidate

### 有完整 package 或 zip

1. 建立 `intake/pending/skills/<candidate-name>/`。
2. 放入原始 package。
3. 依 `templates/NOTES_TEMPLATE.md` 建立 `NOTES.md`。
4. 依 `templates/SOURCE_TEMPLATE.md` 建立 `source.md`。
5. 執行 bounded Quick Review。

### 只有 URL 或 repository

1. 建立 `intake/pending/skills/<candidate-name>/`。
2. 建立 `source.md` 與 `NOTES.md`。
3. 優先檢查入口、README、安裝說明、依賴與明顯執行檔。
4. 不因為來源是 repository 就自動升級成完整 code audit。

### 決策

- 收錄：整個目錄移到 `skills/<slug>/`，補 `META.md`，將 `NOTES.md.status` 更新為 `active`。
- Reject：只保留改名後的 review note 到 `intake/rejected/skills/`。
- 保留 pending：不移動，記錄 open questions 與 review triggers。

## 新增 Prompt Candidate

1. 建立 `intake/pending/prompts/<candidate-name>/`。
2. 建立 `PROMPT.md`、`NOTES.md` 與 `source.md`。
3. 檢查目的、variables、平台、重複性、資料與安全邊界。
4. 收錄時移到 `prompts/<slug>/` 並補 `META.md`。
5. Reject 時只保留 review note 到 `intake/rejected/prompts/`。

## 正式 Package 契約

Skill 至少包含：

- `SKILL.md`
- `META.md`
- `NOTES.md`

Prompt 至少包含：

- `PROMPT.md`
- `META.md`
- `NOTES.md`

Family hub 是 Skill 的唯一 `SKILL.md` 例外；必須同時標示 `family_role: hub`、`installed: false` 並記錄設計理由。

## 自動檢查

手動執行：

```bash
python3 scripts/kb_lint.py
python3 scripts/installed_audit.py
python3 scripts/installed_audit.py --strict-content
```

- Pre-commit：執行 KB lint。
- Pre-push：再次執行 KB lint，再核對本機 Codex Skill 安裝狀態。
- 自動檢查不會移動 candidate、修改 metadata 或執行 pending package。

`installed_audit.py` 是 Codex-first：接受 personal `~/.codex/skills/`、workspace `.agents/skills/` 與 bundled／curated plugin cache 作為安裝 evidence。

## Skill 行為評測

先將 `templates/skill-eval/profile.json` 與 `cases.csv` 複製到 `skills/<slug>/evals/`。

驗證設定：

```bash
python3 scripts/skill_eval.py validate --skill <slug>
```

建立 quick baseline：

```bash
python3 scripts/skill_eval.py run \
  --skill <slug> \
  --mode quick \
  --model <worker-model> \
  --grader-model <grader-model> \
  --reasoning-effort <low|medium|high> \
  --save-baseline
```

模型必須在執行時明確指定。歷史上驗證過的模型組合只作參考，不是永久預設值。

完整說明見 `docs/skill-eval-harness.md`；來源專案的歷史案例見 `docs/reference/skill-eval-pilot-results-2026-07-19.md`。

## 最常用的入口

- `AGENTS.md`：AI 行為與治理規則
- `STATUS.md`：目前狀態與接續入口
- `registry/index.md`：完整資產查詢
- `registry/collections.md`：人工 routing
- `templates/NOTES_TEMPLATE.md`：Quick Review
- `templates/SOURCE_TEMPLATE.md`：Provenance
- `scripts/kb_lint.py`：治理檢查
- `scripts/skill_eval.py`：按需行為評測
