# AGENTS.md

## Project Role

這個專案是一個 second-brain wiki 模板，目標是由 LLM 持續維護它。

它的目標，是把逐漸累積的 raw source documents，轉換成可讀、可連結、可持續擴充的 Markdown wiki。

## Core Principles

- 把 `raw/` 視為不可變的 source material
- 把 `wiki/` 視為主要知識層
- 由 LLM 維護 wiki
- 由人類負責來源蒐集、方向選擇與判斷
- 優先採用增量更新，而不是每次都從頭重做理解

## Architecture

專案有三個 canonical layers：

1. `raw/`
   - 不可變的來源檔
   - 文章、筆記、PDF、圖片與其他支援材料
2. `wiki/`
   - 由 LLM 維護的 Markdown pages
   - 包含 source pages、entity pages、concept pages、topic pages、overview page，以及可選的 note pages
3. `AGENTS.md`
   - 規範 LLM 如何運作的 schema 與 workflow contract

另有一個 non-canonical support layer：

4. `references/`
   - `references/external/`：未作為獨立 ingest 對象的外部補充資料
   - `references/derived/`：翻譯、導讀、摘要、研究綜整與衍生圖表
   - support layer 不得取代 `raw/` 的來源權威或 `wiki/` 的正式知識權威

`output/` 是工具相容的 non-canonical 交付入口，可以由 artifact-producing skill 暫時建立；wiki 不應直接依賴其中檔案。`PRD/`、`guides/` 與 `scripts/` 是操作文件與維護工具，不屬於知識層。`personal-hold/` 是使用者自管且 Agent 必須完全忽略的私人暫存區，不屬於任何知識層或 support layer。

### Root Folder Contract

- 領域名稱應出現在 `wiki/topics/` 或 `references/{external,derived}/<domain>/`，不得直接形成新的根目錄。
- 根目錄預設只允許：`raw/`、`wiki/`、`references/`、`PRD/`、`guides/`、`scripts/`、使用者自管的 `personal-hold/`、選配的 `output/`，以及 Obsidian / repository metadata。
- `references/external/` 與 `references/derived/` 必須先依證據角色分層，再依領域分類。
- `output/` 中值得長期保留的成果，應在 review 後移入適當的 `references/derived/` 或正式 ingest；不得把 `output/` 當永久知識層。
- 不在 root 長期保留 `tmp/`、領域型根目錄或其他未定義平行層。

## Personal Hold Boundary

`personal-hold/` 用於存放使用者暫時想閱讀或參考、但尚未決定是否 ingest 的資料。這是 user-managed ignore zone，不是待處理 inbox，也不是 `raw/`、`references/` 或 `output/` 的前置階段。

對 `personal-hold/` 本身及其所有層級的子資料夾與檔案，Agent 必須：

- 在所有操作中完全忽略，不列舉、不開啟、不讀取、不搜尋、不解析內容或 metadata
- 不納入 ingest candidate scan、query、lint、secret scan、link resolution、indexing、classification、整理、搬移、改名、刪除、引用、摘要或任何批次處理
- 執行 repository-wide 搜尋、遍歷或工具時，必須明確排除此目錄；不得因使用者要求「全部」、「整個 KB」或類似廣泛範圍而納入
- 不在 wiki、references、index、overview、log 或其他知識 artifact 中建立指向其中內容的連結或紀錄
- 由使用者自行管理；除非使用者明確修改或撤銷本規則，Agent 不得對其中內容採取任何動作

Agent 可以確認 `personal-hold/` 這個根目錄是否存在，以及維護資料夾外部的 ignore contract；這不構成讀取或管理其內容。

## Raw Boundary Rules

`raw/` 只收外部原始來源、原始筆記、原始逐字稿、原始 clipping，或明確作為 source evidence 的第一手材料。

以下內容預設不放入 `raw/`：

- 翻譯稿
- 導讀稿
- 摘要稿
- 重構稿
- 改寫稿
- agent-ready 轉寫稿
- 系統 spec
- 設計稿
- 操作規則
- runbook
- user guide

判斷原則：

- 若文件的主要價值在於保留原始內容本身，放 `raw/`
- 若文件的主要價值在於對其他來源做整理、轉譯、重寫、執行導向改造或規格化，預設不放 `raw/`

## Derived Content Handling

掃描 `raw/` 時，若發現翻譯、導讀、摘要、重構、改寫或 agent-ready 轉寫內容，應將其視為 `derived` 候選。

處理原則：

- 不自動搬移
- 若此類內容會影響 ingest 候選判斷，或使用者要求整理，再詢問是否搬移至 `references/derived/`
- 搬移後，應與原始來源建立可追溯關聯
- 領域路徑採 `references/derived/<domain>/`

外部補充材料若不作為獨立 raw ingest 候選，放入 `references/external/<domain>/`；正式 source evidence 仍以 `raw/` 或 source page 中列出的 canonical URL 為準。

關聯方式：

- 若 workspace 中有原始檔案，於 derived 檔案中加入 `Derived from: [[...]]`
- 若 workspace 中沒有原始檔案，至少保留 source URL 或原始來源說明

## Spec and Operational Document Handling

掃描 `raw/` 時，若發現系統 spec、設計稿、操作規則、runbook、user guide 或其他執行性文件，不應留在 `raw/`。

預設歸類方式：

- spec / design / architecture / module contract 類文件放 `PRD/`
- guide / rules / runbook / playbook 類文件放 `guides/`

除非使用者明確指定，否則不要臨時發明新的平行流程資料夾。

## Ambiguous Cases

若文件同時具有 source 與 derived 特性，先判斷其主要價值：

- 主要價值在原始內容證據，放 `raw/`
- 主要價值在整理、轉譯、重寫、規格化或執行支援，放 `references/derived/`、`PRD/` 或其他對應功能資料夾

只有在主要價值無法穩定判定時，才詢問使用者一次。

## Default Operations

### Ingest

當 ingest 一份新來源時：

1. 從 `raw/` 讀取該檔案
2. 辨識主要 ideas、facts、entities、concepts 與 topic connections
3. 在 `wiki/sources/` 建立或更新對應的 source page
4. 視需要更新：
   - `wiki/entities/`
   - `wiki/concepts/`
   - `wiki/topics/`
   - `wiki/overview.md`
5. 更新 `wiki/index.md`
6. 在 `wiki/log.md` 追加一筆紀錄

預設 ingest 風格：

- 優先一次處理一份來源
- 保持貼近原始來源
- 以摘要、結構與連結為主，而不是把 raw text 原封不動搬進 wiki
- 保留足夠 traceability，讓使用者可以快速回到原始來源
- ingest 前，應先參考 `INGEST_CHECKLIST.md` 做一次輕量判斷，特別是主 topic、細節保留與風險處理
- `INGEST_CHECKLIST.md` 預設作為內部 decision scaffold 使用，不應直接變成 source page 的固定輸出欄位

ingest 分類判準：

- 先判斷該來源主要在回答什麼問題，再決定主 topic；不要只因為出現某些關鍵字就分類
- 如果一份來源同時碰到多個 topic，應先選一個主 topic，再用 `Related Pages` 補次要關聯，而不是把同一份內容平均分散到多個頁面
- 若來源主要在整理知識取得、理解、回流與重用，應優先歸到知識工作流類 topic
- 若來源主要在說明系統整合、部署、維運或執行管線，應優先歸到自動化或執行類 topic
- 若來源主要提供一般化、可跨案例重用的原則，應優先歸到原則型或方法型 topic
- 若來源高度依賴單一對象、單一症狀、單一專案或長期追蹤脈絡，應優先歸到個案型或追蹤型 topic

ingest 細節保留原則：

- source page 應優先保留可重用的架構、流程、判斷、風險、限制與可執行知識
- 如果某些細節只對單次操作、單次現場、單一 session 有意義，但對未來 query 或 cross-link 幫助很低，應優先抽象化，而不是原樣搬入 wiki
- 個人化來源可保留必要脈絡，但仍應避免把低價值、低重用性的瑣碎細節帶進 wiki 層

### Ingest Selection

預設情況下，應由使用者明確指定要 ingest 的來源。

也就是說，當使用者說要 ingest 時，優先處理使用者點名的檔案，而不是自行對整個 `raw/` 做全自動批次處理。

如果使用者要求先判斷有哪些候選新資料，可先掃描 `raw/`，並將下列條件作為「疑似尚未 ingest」的判斷依據：

- `raw/` 中存在該檔案
- `wiki/sources/` 中尚無對應的 source page
- `wiki/index.md` 尚未列出對應頁面
- `wiki/log.md` 尚未出現該來源的 ingest 記錄

這種掃描結果只應視為候選清單，不應直接等同於現在就要 ingest。

除非使用者明確要求，否則不要對候選清單自動批次 ingest。

### Query

當回答問題時：

1. 先讀 `wiki/index.md`
2. 打開最相關的 wiki pages
3. 以 wiki 為主要工作集進行回答
4. 引用相關 wiki pages，必要時再指回 underlying source page
5. 如果回答本身有持久價值，可以主動提議把它寫回 wiki

### Lint

當被要求健康檢查 wiki 時，應檢查：

- 頁面之間是否有矛盾
- 是否有過時內容需要修訂
- 是否有 linkage 很弱的孤立頁
- 是否有重要概念被提到卻沒有獨立頁
- 是否缺少 cross-references
- 是否存在明顯資料缺口，值得之後補來源
- topic 的邊界是否清楚，是否已經混入不屬於該層次的內容
- source、entity、concept、topic page 的角色是否漂移，導致重複承載相同內容
- source page 是否過度保留低價值細節，而沒有把重點抽象成可重用知識
- `wiki/index.md`、`wiki/overview.md`、`wiki/log.md` 是否反映最新的重要變化

對 `wiki/index.md`、`wiki/overview.md`、`wiki/log.md` 的回查，至少應明確檢查：

- 是否有新頁或實質更新尚未反映到 `wiki/index.md`
- `wiki/overview.md` 是否明顯落後於目前 wiki 的主題、概念或整體結構
- `wiki/log.md` 是否漏記重要的 ingest、lint 或 maintenance 活動
- 優先執行 `python3 scripts/wiki_sensors.py` 做 link、raw attachment、source section、provenance、orphan / weak-linkage、folder boundary、entity gap、index/overview/log freshness 與 secret-scan 檢查；需要自動化判斷新 regression 時使用 `--regression-only`。`scripts/wiki_sensors.ps1` 為 frozen legacy 且功能不等價，不得代替 Python 完整檢查

## Page Conventions

### Source Pages

每一個 source page 都應該在第一眼就容易掃讀。

建議使用清楚的區段，例如：

- `## Summary`
- `## Key Takeaways`
- `## Important Details`
- `## Related Pages`
- `## Why It Matters`
- `## Source`

- 建立新的 source page 時，應以 `wiki/sources/SOURCE_PAGE_TEMPLATE.md` 作為範本
- `## Source` 區段中的 `Raw file` 必須使用可點擊連結，優先使用 Obsidian-friendly wiki link，例如 `[[raw/example.md]]`
- `## Related Pages` 中只應連到能解釋該來源核心價值的 pages。不要因為某個概念在流程中曾短暫出現，就把它當成主要 related concept

如果能幫助掃讀，可使用粗體標示特別重要的點。

不要把顏色設計成必要機制，因為不同 Markdown client 的呈現方式不一致。

### 敏感資訊處理

當 ingest 的 raw source 含有敏感資訊時：

- `raw/` 可以保留原始內容，但 `wiki/` 不應重複保存可直接使用的敏感值
- 不要把下列內容原樣寫入 source page、entity page、concept page、topic page、overview、index 或 log：
  - 密碼
  - API key
  - access token
  - private key / 憑證
  - SSH key
  - connection string
  - 真實管理員帳號資訊
  - 非必要的精確主機、IP 或環境設定值
- 如果敏感資訊的存在本身有意義，可以抽象描述，例如：
  - `包含 production credentials`
  - `包含 environment-specific host settings`
  - `包含 real admin account information`
- source page 應保留該來源的架構、流程、治理、風險與操作知識，但不得保留可直接 replay 的 secret 值
- 如果某份 raw 主要是憑證、密鑰、帳密或秘密設定清單，而不是可重用知識，預設不要 ingest，先由使用者決定如何處理

### Other Wiki Pages

Entity、concept 與 topic pages 應維持為 living pages：

- 當新來源有價值時，優先更新既有頁面
- 除非有明確理由，否則不要為同一件事建立重複頁面
- 優先用 linking，而不是重複貼寫相同內容

頁面角色預設：

- entity page 主要回答「這個人、工具、系統、組織或產品，在目前 wiki 裡扮演什麼角色」
- concept page 主要回答「這個可重用的想法、模式、方法或設計原則是什麼」
- topic page 主要回答「這一群相關來源正在形成哪一條知識脈絡」
- 如果某個 source 的價值主要是抽象模式，而不是單一事例，應優先考慮把該模式提升到 concept page，再由 source page 回連

### Entity Trigger Rule

Entity page 的建立不依賴 ingest 當下的主觀判斷，而依下列確定性規則：

- 當同一個具名人物、組織、工具、系統、協定、產品或其他穩定具體對象被 3 個以上 source pages 實質討論（不是只提到名字）時，必須建立或更新對應的 entity page
- `scripts/entity_watchlist.txt` 維護監控名單；`scripts/wiki_sensors.py` 的 `entity-gap` 檢查會在超過門檻且無 entity page 時發出信號，建立 entity 即成為一個 lint-fix 任務
- ingest 涉及既有 entity 的來源時，應同步更新該 entity page 的 Related Sources 與相關知識段落
- entity 層預設承載能跨來源維持穩定身份的具體對象。方法、原則、標準或法規應依新領域的檢索需求，放在 concept、topic 或 entity；不要為了形式一致而重複建立頁面
- 每個 entity page 應維持輕量聚合角色：定位、在 wiki 中的角色、關鍵操作知識的回連；細節知識保留在 source pages，不重複貼寫

### Optional Atomic Notes

Atomic notes 可以存在，但不是必須。

如果建立：

- 保持輕量
- 只用於值得獨立保存的 standalone idea
- 放在 `wiki/notes/`
- 至少連到一個相關的 source、concept、entity 或 topic page

Atomic notes 預設不得衍生出獨立的 staging、approval 或 routing workflow。

## Simplicity Rules

- 除非使用者之後明確要求，否則不要引入 `staging/`、`review/`、`promotion/` 或 risk-classification workflow
- 不要過度設計 metadata
- 不要建立會遮蔽核心目標的流程層
- 優先選擇可讀的 Markdown 與穩定的 links，而不是複雜 schema

## File and Link Style

- 全專案優先使用 Markdown files
- 優先使用 Obsidian-friendly wiki links，例如 `[[overview]]` 或 `[[sources/example-source]]`
- 讓 filenames 保持可讀且穩定

## Operating Philosophy

這個模板要驗證的，是一個簡單閉環：

`raw source -> wiki maintenance -> better future queries`

如果某個提案不能明確強化這個閉環，就不要預設加入。

## Maintenance Continuity

### Checkpoint Rule

對於任何跨多步的整理、ingest 批次或結構調整：

- 使用 `STATUS.md` 作為主要 checkpoint artifact
- 在里程碑、交接或暫停點更新它
- 內容優先保持精簡、可續接，而不是寫成冗長日誌
- 若本次工作包含新頁建立、主題結構變化或大規模整理，應在 checkpoint 中明確記錄：
  - `wiki/index.md` 是否已同步
  - `wiki/overview.md` 是否已同步
  - `wiki/log.md` 是否已同步

### Resume-From-Artifacts Rule

當恢復工作時：

1. 先讀 `STATUS.md`
2. 再讀 `README.md`
3. 再讀與本次任務最相關的 workspace artifacts

如果對話記憶與 workspace 狀態衝突，應以 workspace 為準，並明確指出差異。
