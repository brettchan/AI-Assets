# Ingest Checklist

這份文件是 ingest 前的輕量 decision scaffold。

它的目的不是增加正式流程層，也不是要求每次都把答案寫進 wiki；它的目的，是讓 ingest 判斷更穩定，尤其是在 topic 邊界、細節保留與風險處理上。

## Usage

- 預設在 ingest 前快速走過一次這份 checklist
- 預設把它當成內部判斷框架，而不是 source page 的固定輸出欄位
- 只有在來源特別模糊、跨多個 topic、或風險較高時，才需要把部分判斷顯式寫出來供 review

## 1. Source Framing

- 這份來源主要在回答什麼問題
- 這份來源的主要價值是：事實整理、操作知識、概念模式、案例觀察，還是個人追蹤
- 這份來源屬於可重用知識，還是高度情境化紀錄

## 2. Primary Classification

- 主 topic 應該是哪一個
- 如果它同時碰到多個 topic，哪一個最能代表它的主要問題意識
- 哪些 pages 應列為次要 related pages，而不是主分類

判斷提醒：

- 知識工作流類 topic：知識取得、整理、理解、回流、重用
- 自動化或執行類 topic：部署、整合、維運、入口替換、runtime workflow
- 一般化原則類 topic：可跨案例重用的訓練、設計、操作或決策原則
- 個案追蹤類 topic：依賴單一對象、症狀、專案脈絡或長期觀察的內容

## 3. Knowledge Retention

- 這份來源最值得保留的可重用知識是什麼
- 哪些內容應提煉成摘要、原則、流程或風險提醒
- 哪些細節雖存在於 raw，但不值得原樣帶進 wiki

抽象化提醒：

- 保留架構、流程、判斷、限制、風險、可執行知識
- 避免搬運低價值 session 細節、一次性操作噪音、只對當下有意義的背景碎片

## 4. Risk and Sensitivity Check

- 是否含有密碼、token、key、connection string、真實帳號或環境細節
- 是否含有法務、授權、平台條款、醫療、個資或其他需要保守處理的風險
- 如果風險存在，應保留其存在與影響，還是應完全避免寫入 wiki

## 5. Wiki Impact

- 需要建立或更新哪些 source、entity、concept、topic pages
- 是否有既有頁面應該優先更新，而不是新增重複頁
- 是否需要補 `overview`、`index`、`log`
- 是否有某個模式已經值得從 source page 升級為 concept page

## 6. When Not to Change the Checklist

遇到新題材時，先不要因為題材陌生就修改這份 checklist。

優先順序應是：

1. 先用現有 checklist 試跑
2. 如果只是新主題，先調整 topic 或新增 topic
3. 如果只是新增共同風險，先補 `AGENTS.md` 規則
4. 只有當原本的判斷軸不夠用時，才修改 checklist

## 7. Signals That the Checklist Needs Revision

出現以下情況時，才考慮調整這份 checklist：

- 同一類新來源連續 3 到 5 次都需要臨時加判斷條件
- 原本的問項無法支持穩定分類
- 新來源引入了固定且重要的新判斷軸
- 既有 source page 模板已不足以保留必要 traceability

## 8. Non-Goal

這份 checklist 不是：

- 強制每次輸出的表單
- 另一層 staging 或 approval workflow
- metadata-heavy schema
- 取代 `AGENTS.md` 的核心規則文件
