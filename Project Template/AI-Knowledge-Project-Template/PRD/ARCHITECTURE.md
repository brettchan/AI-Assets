# Architecture

## Overview

這個模板採用三個 canonical layers，並保留一個受控的 support layer：

```text
raw/      -> immutable source material
wiki/     -> LLM-maintained knowledge layer
AGENTS.md -> schema and workflow contract
references/ -> non-canonical external / derived support assets
personal-hold/ -> user-managed agent ignore zone
```

## Directory Layout

```text
<knowledge-base-root>/
  AGENTS.md
  USER_PROFILE_TEMPLATE.md
  INGEST_CHECKLIST.md
  README.md
  STATUS.md
  PRD/
    SPEC.md
    ARCHITECTURE.md
    USER_MANUAL.md
  raw/
    README.md
    assets/
  references/
    external/
    derived/
  personal-hold/ # user-managed; agents must not traverse or process contents
  wiki/
    sources/
    entities/
    concepts/
    topics/
    notes/
    overview.md
    index.md
    log.md
  guides/
  scripts/
  output/        # optional, non-canonical delivery inbox
```

## Layer Responsibilities

### `raw/`

- 存放原始來源
- 作為 source of truth
- 在正常 wiki 維護中不被改寫

### `wiki/`

- 存放人類可閱讀的 Markdown pages
- 承接累積後的知識
- 在 ingest、query follow-up 與 lint 時被更新

### `AGENTS.md`

- 定義 LLM 如何在此專案中運作
- 約束 workflow 保持有紀律
- 防止專案漂移成不必要的複雜系統

### `references/`

- `external/` 保存不作為獨立 ingest 對象的外部補充資料
- `derived/` 保存翻譯、導讀、摘要、研究綜整與衍生圖表
- 不取代 `raw/` 的來源權威，也不取代 `wiki/` 的正式知識權威
- 先按證據角色分成 `external` / `derived`，再按領域建立子目錄

### `output/`

- 選配的工具交付入口
- 可由研究或 artifact skill 暫時建立
- wiki 不得依賴其中檔案；值得長期保留者應移入 `references/derived/` 或正式 ingest

### `personal-hold/`

- 存放使用者暫時想閱讀或參考、尚未決定是否 ingest 的資料
- 完全由使用者管理，不屬於 canonical layer、support layer、staging layer 或 ingest queue
- 所有 Agent 與 repository-wide 工具都必須排除此目錄及其完整子樹，不得讀取、搜尋、lint、索引、連結或處理其中內容
- 只有使用者明確修改或撤銷 ignore contract 後，Agent 才能接觸其中內容

### `STATUS.md`

- 作為多步工作的 checkpoint artifact
- 幫助新 session 快速恢復工作脈絡

## Information Flow

### Ingest Flow

```text
new file in raw/
  -> read source
  -> create or update source page
  -> update related pages
  -> update index
  -> update overview if structure changed
  -> append log
```

### Query Flow

```text
question
  -> read wiki/index.md
  -> open relevant pages
  -> synthesize answer
  -> optionally save durable result back into wiki/
```

### Lint Flow

```text
lint request
  -> inspect index and wiki pages
  -> exclude personal-hold/ completely
  -> find contradictions, orphans, stale claims, gaps
  -> recommend maintenance actions
  -> update log if a substantial maintenance pass is completed
```

## Page Types

### Source Pages

目的：

- 對應一份已 ingest 的來源
- 從該來源抽出關鍵資訊
- 把來源接回整個 wiki 網絡

### Entity Pages

目的：

- 累積反覆出現的具體對象資訊

例如：

- people
- organizations
- tools
- products

### Concept Pages

目的：

- 累積反覆出現的 ideas、themes、methods 與 abstractions

### Topic Pages

目的：

- 做跨來源、跨 entity、跨 concept 的較大範圍綜整

### Optional Note Pages

目的：

- 在必要時保存輕量的 standalone insights

限制：

- optional only
- 必須保持簡單

## Readability Layer

這個模板只額外補了一個很小的設計要求：

- page 應該讓重要資訊容易被看見

因此建議使用：

- 清楚的 headings
- 短摘要
- 選擇性的粗體強調

這不代表要引入顏色系統、自訂 rendering dependency，或重型格式系統。

## Scaling Assumption

此架構預設在小到中等規模時，`wiki/index.md` 足以支撐導航。若 wiki 成長到 index-first navigation 不再足夠，再另外補 search capability 即可。

領域分類由 `wiki/topics/` 與 `references/{external,derived}/<domain>/` 承接，不在 repository root 建立領域型平行目錄。`personal-hold/` 是使用者自管的 ignore-zone 例外，不得承載正式領域架構或被 Agent 掃描。
