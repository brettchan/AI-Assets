# References Support Layer

`references/` 是 non-canonical support layer，不取代 `raw/` 的來源權威或 `wiki/` 的正式知識權威。

## External

`external/<domain>/` 保存未作為獨立 ingest 對象的外部 PDF、報告、圖片與其他補充資料。

## Derived

`derived/<domain>/` 保存翻譯、導讀、摘要、研究綜整、衍生圖表與其他由既有來源加工而成的資產。每份 derived Markdown 應保留 `Derived from`、canonical URL 或足以回查來源的 provenance。

## Boundary

- 領域分類放在 `external/` 或 `derived/` 之下，不在 repository root 建立領域型資料夾。
- 可重用知識應進入 `wiki/`；純交付輸出可留在選配的 `output/`，但 wiki 不應依賴 `output/`。
