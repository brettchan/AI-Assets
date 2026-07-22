# Second-Brain Wiki 使用手冊

## 1. 文件目的與適用範圍

本手冊說明這個 second-brain wiki 模板的實際使用方式，重點是：

- 新資料進來後應怎麼操作
- ingest 完成後會產生哪些結果
- 平常如何查詢與使用知識庫
- 如何做基本檢查與定期維護

若要看系統規則與架構設計，請參考：

- [AGENTS.md](../AGENTS.md)
- [Specification](./SPEC.md)
- [Architecture](./ARCHITECTURE.md)

## 2. 系統整體概念

這個專案不是每次提問都重新翻 raw 檔案的臨時問答系統，而是把知識逐步沉澱成可持續維護的 wiki。

核心概念如下：

- `raw/`：原始來源層
- `wiki/`：整理後的知識層
- `AGENTS.md`：代理運作規則

```mermaid
flowchart LR
    A["raw source"] --> B["請代理 ingest"]
    B --> C["更新 wiki pages"]
    C --> D["用 wiki 回答問題"]
    D --> E["有價值的結果再回寫 wiki"]
```

## 3. 專案結構與資料夾用途

| 路徑 | 用途 | 主要維護者 |
| --- | --- | --- |
| `raw/` | 存放原始來源檔 | 使用者新增，代理讀取 |
| `references/external/` | 存放未獨立 ingest 的外部補充資產 | 使用者與代理共同維護 |
| `references/derived/` | 存放翻譯、導讀、摘要、研究綜整與衍生圖表 | 代理依核准結果維護 |
| `personal-hold/` | 暫存尚未決定是否 ingest 的閱讀／參考資料 | 僅使用者管理；代理完全忽略 |
| `wiki/sources/` | 每筆來源的摘要與連結頁 | 代理維護 |
| `wiki/concepts/` | 可重用概念頁 | 代理維護 |
| `wiki/entities/` | 工具、系統、對象頁 | 代理維護 |
| `wiki/topics/` | 主題脈絡頁 | 代理維護 |
| `wiki/index.md` | wiki 總目錄 | 代理更新 |
| `wiki/overview.md` | 高層綜整頁 | 代理更新 |
| `wiki/log.md` | 時序活動紀錄 | 代理更新 |
| `STATUS.md` | 目前進度、里程碑、下一步 | 代理更新 |
| `AGENTS.md` | 系統運作規則 | 人主導，代理遵守 |
| `PRD/` | 規格、架構與 module contract | 人主導，代理依核准維護 |
| `guides/` | 操作指南、runbook 與 playbook | 人與代理共同維護 |
| `scripts/` | KB sensors、watchlist 與可重現工具 | 代理維護，執行前依 README 檢查相依 |
| `output/` | 選配的工具交付入口；不是永久知識層 | 工具產生，review 後歸檔或移除 |

領域名稱應出現在 `wiki/topics/` 或 `references/{external,derived}/<domain>/`，不應在根目錄另外建立平行領域資料夾。

`personal-hold/` 是例外的私人暫存區。其內所有檔案與子資料夾均不屬於 Agent 的工作範圍；即使要求掃描「全部」或「整個 KB」，Agent 也不得列舉、讀取、搜尋、lint、索引、分類、移動或修改其中內容。若日後決定 ingest，請由你自行把選定資料移到 `raw/`，再明確指定 ingest。

## 4. 日常使用總流程

1. 把新資料放進 `raw/`
2. 明確指定要 ingest 哪一筆來源
3. 代理讀取 raw 並依規則解析
4. 代理建立或更新 wiki pages
5. 檢查 ingest 結果是否合理
6. 之後直接對 wiki 提問
7. 若問答結果有持久價值，再請代理回寫知識庫

## 5. 新資料進來後怎麼處理

### 正確作法

當你放入新資料後，建議直接明確對代理下指令，例如：

- 請 ingest 這一筆 raw
- 請先掃描有哪些疑似尚未 ingest 的候選來源

### 預設原則

- 預設一次處理一筆來源
- 預設由使用者指定要 ingest 哪一筆
- 預設不要要求代理自動對整個 `raw/` 做大批量 ingest

### ingest 前的內部判斷

代理在 ingest 前，應先參考：

- [INGEST_CHECKLIST.md](../INGEST_CHECKLIST.md)

## 6. ingest 完之後會產生什麼

ingest 完成後，代理通常會產生下列結果之一或多個：

- 建立新的 source page
- 更新既有 source page
- 更新相關 concept、entity 或 topic page
- 更新 `wiki/index.md`
- 更新 `wiki/overview.md`
- 更新 `wiki/log.md`
- 必要時更新 `STATUS.md`

## 7. 如何檢查 ingest 結果是否合理

每次 ingest 完，建議至少做一次基本檢查。

### 基本檢查項目

- 主 topic 是否合理
- related pages 是否太多或太少
- 是否把低價值細節原樣搬進 wiki
- 是否有敏感資訊被錯誤寫進 wiki
- 是否有重要概念值得獨立成 concept page
- `index`、`overview`、`log` 是否同步更新

## 8. 如何使用知識庫提問

你可以直接針對目前已 ingest 的知識提問，例如：

- 某個主題目前知識庫怎麼整理
- 某個概念和哪些來源有關
- 某個工具在這個知識庫裡扮演什麼角色
- 某批來源的共同重點是什麼

代理預設會：

1. 先讀 `wiki/index.md`
2. 找出相關 source、concept、topic、entity pages
3. 以 wiki 為主要工作集整理回答
4. 必要時再回指 underlying source page

## 9. 有價值的問答如何回寫知識庫

若某次問答或討論有持久價值，可以請代理回寫知識庫。

常見回寫方式：

- 直接補到既有 concept 或 topic page
- 整理成一筆新的 raw note，再正式 ingest
- 補充某個 source page 的延伸理解

## 10. 常用檢視入口

| 想看什麼 | 去哪裡看 | 用途 |
| --- | --- | --- |
| 全部頁面總表 | `wiki/index.md` | 快速找頁與看分類 |
| 高層主題地圖 | `wiki/overview.md` | 先理解目前知識地貌 |
| ingest / lint 時序紀錄 | `wiki/log.md` | 看歷史活動 |
| 目前進度與下一步 | `STATUS.md` | 看里程碑與 TODO |

## 11. 定期維護與 lint 作業

這個知識庫不是 ingest 完就放著不管，仍需要定期做健康檢查。

建議 lint 項目：

- topic 邊界是否漂移
- concept 是否重複
- 是否有孤立頁
- 是否缺少 cross-links
- 是否殘留低價值細節
- 是否有重要概念被提到卻沒有獨立頁
- source、concept、topic、entity page 的角色是否混淆

## 12. 敏感資訊與風險注意事項

### 原則

- `raw/` 可以保留原始內容
- `wiki/` 不應重複保存可直接使用的敏感值

### 不應直接寫入 wiki 的內容

- 密碼
- API key
- access token
- private key / 憑證
- SSH key
- connection string
- 真實管理員帳號
- 非必要的精確 host、IP 或環境設定值

## 13. 常見操作情境

### 情境 1：我有一筆新 raw，下一步怎麼做

- 把檔案放進 `raw/`
- 明確請代理 ingest 該筆來源
- ingest 完後做基本檢查

### 情境 2：我不確定哪些資料還沒 ingest

- 請代理先掃描 `raw/`
- 由代理列出疑似尚未 ingest 的候選清單
- 再由你決定要處理哪幾筆

### 情境 3：我想問目前知識庫對某主題的理解

- 直接提問
- 代理會先從 `wiki/index.md` 與相關頁面組裝回答

### 情境 4：我想把今天討論結果寫回知識庫

- 直接請代理整理成 raw note 並 ingest
- 或請代理補到既有 concept 或 topic page

### 情境 5：我想做健康檢查

- 直接請代理做 wiki lint
- 若有特定頁面、topic 或邊界想檢查，可明確指定

## 14. 常見誤解與使用邊界

### 常見誤解

- 放進 `raw/` 就會自動 ingest
- 這是自動全量同步知識庫
- 任何提問都應直接回頭讀所有 raw 檔
- atomic notes 是必選流程

### 正確理解

- ingest 預設需要你明確指示
- wiki 是主要知識層，raw 是來源層
- atomic notes 是選配，不是治理必需品

## 附錄 A. 常用操作語句範例

- 請 ingest 這一筆 raw
- 先幫我列出疑似尚未 ingest 的候選來源
- 幫我對這個 topic 做一次 lint
- 這次整理很有價值，幫我寫回知識庫
- 把這次討論整理成 raw note 並 ingest
