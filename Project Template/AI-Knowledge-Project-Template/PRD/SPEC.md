# Specification

## Purpose

本規格定義一個極簡 second-brain 專案，實作 `raw -> wiki -> query/lint` 的核心模式。

此專案的目標，是讓 LLM 維護一個持久存在的 wiki，位於 raw source documents 與使用者之間。

## Problem

傳統 file-based 問答或一次性整理工作流，常常會在每次提問時重新找資料、重新理解、重新拼接。知識本身不會自然累積，除非有人手動去維護一個長期存在的知識層。

本模板的解法，是把 wiki 本身做成持久知識產物。

## Core Goal

建立並維護一個結構化 Markdown wiki，使其：

- 會隨時間累積知識
- 對人類來說可讀
- 對 LLM 來說可寫
- 與 raw sources 保持穩定關聯

## In Scope

- 不可變的 raw source collection
- 由 LLM 維護的 wiki pages
- ingest workflow
- query workflow
- lint workflow
- 以 index 為主的導航方式
- chronological logging
- 提高可讀性的頁面格式
- 可選的輕量 atomic notes
- 以 `STATUS.md` 維持多步工作的 continuity

## Out of Scope

- staging workflows
- promotion gates
- review tickets
- risk scoring
- compliance routing
- 強制導入 embeddings 或 vector infrastructure
- 過重的 metadata system
- 與單一產業強綁定的預設 taxonomy

## Required Layers

### Raw Sources

`raw/` 用來存放 source material。

規則：

- `raw/` 裡的檔案預設不可變
- LLM 可以讀這一層，但不應在正常維運中改寫它
- 使用者負責加入與挑選來源

### Wiki

`wiki/` 是持久知識層。

規則：

- 由 LLM 寫入與維護
- wiki 應包含 source pages 與各類 synthesized pages
- 更新應採累積式，而不是每次 query 都整層重建

### Schema

`AGENTS.md` 是主要 schema file。

規則：

- 它定義 ingest、query、lint 如何運作
- 它把 LLM 約束成一個有紀律的 wiki maintainer
- 它本身應比它治理的 wiki 更簡單

## Controlled Support Layer

`references/` 是 non-canonical support layer：

- `references/external/<domain>/` 保存補充性的外部 PDF、報告與媒體
- `references/derived/<domain>/` 保存翻譯、導讀、摘要、研究綜整與衍生圖表
- 正式知識仍必須由 `wiki/` 承載
- 來源證據仍應回到 `raw/`、canonical URL 或 source page 的 provenance

`output/` 只作為選配的工具交付入口，不得成為 wiki 的永久依賴。

`personal-hold/` 是使用者自管的 Agent ignore zone，用來暫存尚未決定是否 ingest 的閱讀或參考資料。它不是 staging layer 或 ingest queue；Agent 與自動化工具不得列舉、讀取、搜尋、lint、索引、分類、移動、修改、連結或以任何方式處理其中及其子資料夾的內容。除非使用者明確修改或撤銷此規則，此邊界適用於所有操作範圍，包括「全部」或「整個 KB」等要求。

根目錄不得按領域無限制擴張；領域分類應放在 `wiki/topics/` 或 `references/{external,derived}/<domain>/`。`personal-hold/` 是唯一的使用者自管 ignore-zone 例外，不承載正式知識分類。

## Required Operations

### Ingest

Ingest 必須做到：

1. 讀取一份 raw source
2. 辨識關鍵資訊
3. 建立或更新 source page
4. 更新相關 wiki pages
5. 更新 wiki index
6. 追加一筆 log entry

預期效果：

- 一份來源可能會影響多個 wiki pages
- 來源不應只是孤立摘要，而應被整合進更大的 wiki 結構

### Ingest Selection

本模板的預設模式，是由使用者明確指定要 ingest 的來源。

系統可以支援掃描 `raw/` 並列出疑似尚未 ingest 的候選資料，但那應該被視為輔助能力，而不是預設自動行為。

### Query

Query 必須做到：

1. 先透過 `wiki/index.md` 搜尋 wiki
2. 讀取最相關頁面
3. 以 wiki 作為主要工作集來回答
4. 若回答有持久價值，可選擇性寫回 wiki

### Lint

Lint 必須做到：

- 找出矛盾
- 找出過時或薄弱頁面
- 找出缺少 cross-reference 的地方
- 找出值得補強的知識缺口
- 檢查 `index`、`overview`、`log` 是否落後於實際 wiki 狀態

## Wiki Content Model

本模板使用以下頁面群組：

- `wiki/sources/`：每份來源一頁
- `wiki/entities/`：人物、組織、產品、工具、系統等具體對象
- `wiki/concepts/`：反覆出現的觀念、方法、模式或原則
- `wiki/topics/`：較大的跨來源綜整
- `wiki/notes/`：可選的輕量 atomic notes
- `wiki/overview.md`：整體層級的專案綜整頁

這些群組的目的，是支援導航與知識累積，而不是形成流程官僚化。

## Readability Requirement

Wiki pages 應該容易掃讀。

至少在 source pages 中，重要資訊要能透過 headings 與選擇性的粗體清楚浮現。

建議的 source page sections：

- `Summary`
- `Key Takeaways`
- `Important Details`
- `Related Pages`
- `Why It Matters`
- `Source`

## Optional Atomic Notes

Atomic notes 在此模板中是 optional。

規則：

- 只有當來源中出現可重用、可獨立表達的想法時才建立
- 保持輕量
- 必須連回 wiki 其他內容
- 不要為它建立獨立 workflow

## Indexing

`wiki/index.md` 是必備檔案。

目的：

- 列出 wiki 中的 pages
- 提供一行摘要
- 幫助 LLM 在開 individual pages 前先理解 wiki 結構

只要 ingest 有建立新頁或造成實質更新，就應同步更新 index。

## Logging

`wiki/log.md` 是必備檔案。

目的：

- 按時間順序記錄 ingest、query、lint 或重大整理
- 幫助使用者與 LLM 理解最近發生了什麼

Log 應盡量使用可解析的日期前綴 heading。

## Success Criteria

若達成以下條件，代表模板成功：

- 新來源會讓 wiki 隨時間變得更豐富
- 未來的 query 主要由 wiki 支撐回答
- wiki 保持可讀且有良好連結
- 維護閉環維持簡單，足以長期持續
