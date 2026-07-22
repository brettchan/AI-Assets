# Validation Workspace

`validation/` 是本知識庫的本機練習、驗證、微調與原始 evidence 工作目錄。

用途：
- 驗證新收錄的 skill 或 prompt 是否可用
- 練習實際 workflow
- 保留測試過程中的中間產物
- 記錄調整與修正方向

不屬於：
- 正式納管的 `skills/`
- 正式納管的 `prompts/`
- 日常查詢用的 registry 內容

原則：
- 這裡可以保留測試中間檔、validation notes、示範輸出
- 正式收錄與治理資訊應回寫到對應 skill/prompt 的 `META.md` 與 `NOTES.md`
- 除本 `README.md` 外，本目錄內容預設不進 Git
- Skill eval 的 raw response、JSONL trace、grader evidence 與 stderr 放在 `validation/skill-evals/`
