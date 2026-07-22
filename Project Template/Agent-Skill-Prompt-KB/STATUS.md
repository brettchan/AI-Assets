# STATUS

## Current Snapshot

- Updated: `2026-07-22`
- Current Milestone: `M0 - Framework initialization`
- Current Status: `ready`
- Repository role: 可複製的 Agent Skill／Prompt KB 專案範本
- Active assets: `0 skills`、`0 prompts`
- Intake history: `0 pending`、`0 rejected`

## Governance State

- 核心 lifecycle、metadata、Quick Review、Registry 與 active-package 契約已寫入 `AGENTS.md`。
- Skill、Prompt、pending、rejected、workspace install 與 distribution 目錄均保留空殼。
- Git hooks、KB lint、Codex installed audit 與按需 Skill eval 模組已納入。
- `registry/collections.md` 為空白 routing 範本，不含來源專案的資產連結。
- 原始評測證據預設留在被忽略的 `validation/`；歷史 pilot 摘要僅作判讀參考。

## Milestone Log

### M0 - Framework initialization

- Status: `completed`
- Completed:
  - 建立專案治理文件、目錄骨架、metadata／review／source 範本
  - 保留核心 lint、installed audit、Git hooks 與選配評測模組
  - 將模型選擇改為執行時明確指定
  - 將來源專案 pilot results 標示為歷史參考
- Not Completed:
  - 尚未加入任何正式 Skill、Prompt 或 candidate
  - 尚未設定 Git remote
- Test Summary:
  - `python3 scripts/kb_lint.py`：PASS（0 skills、0 prompts、Registry links valid）
  - `python3 scripts/installed_audit.py`：PASS（0 installed、0 KB-only）
  - `python3 scripts/skill_eval.py validate`：PASS（0 profiles）
  - `python3 -m unittest tests.test_skill_eval`：PASS（11 tests）
  - Git hook shell syntax 與 staged diff whitespace：PASS
- Risks / Exceptions:
  - `installed_audit.py` 是 Codex-first，其他 agent 平台需另做 adapter
  - Obsidian Dataview 需要在本機另行安裝
- Resume Instructions:
  - 先讀 `STATUS.md`、`README.md`、`AGENTS.md`
  - 新增第一個資產前，先確認要走 intake 或 direct-ingest 流程
