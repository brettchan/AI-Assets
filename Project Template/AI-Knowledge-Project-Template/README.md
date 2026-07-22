# AI Knowledge Project Template

這是一個可複製使用、由 AI Agent 持續維護的 Markdown 知識專案框架。

它建立一個簡單閉環：

`raw source -> wiki maintenance -> better future queries`

## 核心層

- `raw/`：不可變的原始來源
- `wiki/`：由 AI 維護、供人閱讀與查詢的正式知識層
- `AGENTS.md`：AI 的主要 workflow contract
- `references/`：外部補充與衍生資產，不取代 raw 或 wiki
- `personal-hold/`：使用者自管的完全忽略區

## 開始新專案

1. 複製整個資料夾並重新命名。
2. 填寫 `USER_PROFILE_TEMPLATE.md`。
3. 在 `README.md` 補上新知識領域的目的與邊界。
4. 將第一份原始來源放入 `raw/`。
5. 明確要求 Agent ingest 指定來源。
6. 檢查 `wiki/index.md`、`wiki/overview.md`、`wiki/log.md` 與 `STATUS.md` 是否同步。
7. 執行 `python3 scripts/wiki_sensors.py`。

## 規則權威

規則發生衝突時，依下列順序判斷：

1. `AGENTS.md`：強制操作規則
2. `INGEST_CHECKLIST.md`：ingest 判斷輔助
3. `wiki/sources/SOURCE_PAGE_TEMPLATE.md`：source page schema
4. `scripts/wiki_sensors.py`：可執行結構驗證
5. `README.md` 與 `PRD/`：人類說明與設計背景

## 主要操作

- **Ingest**：把指定 raw source 整理成可追溯的 wiki 知識
- **Query**：先查 wiki，再視需要回到 source
- **Lint**：檢查連結、頁面角色、provenance、敏感資訊與導航同步
- **Checkpoint**：用 `STATUS.md` 保存跨步工作狀態

## 目錄邊界

- 領域名稱放在 `wiki/topics/` 或 `references/{external,derived}/<domain>/`
- spec、design 與 architecture 放在 `PRD/`
- runbook、playbook 與操作指南放在 `guides/`
- `output/` 需要時才建立，且不得成為 wiki 的永久依賴
- Agent 不得列舉、讀取、搜尋或處理 `personal-hold/` 內的任何內容

## 初始化後優先修改

- `USER_PROFILE_TEMPLATE.md`
- 本檔的專案目的與範圍
- `STATUS.md`
- `scripts/entity_watchlist.txt`，但只在具名對象需要監控時加入

## Non-goals

- 不預設建立 staging、promotion 或 approval workflow
- 不要求 embeddings、vector database 或 metadata-heavy schema
- 不預設任何產業 taxonomy
- 不自動 ingest 整個 `raw/`
