---
name: "skill-vetter"
type: skill
status: pending
created: 2026-01-15
source_type: zip
source_ref: "/path/to/example-skill.zip"
platform:
  - codex
  - claude
tags:
  - security
  - review
  - governance
  - agent-skill
---

## Summary

候選 skill，定位為第三方 skill 安裝前的安全審查流程模板。內容偏治理與審查框架，不是直接執行型自動化 skill，適合作為 intake 安全檢查參考。

## Files Reviewed

- `SKILL.md`
- `_meta.json`
- `source.md`

## Findings

- 來源為本地 zip，內容精簡，未見額外 scripts、installers 或二進位檔。
- `SKILL.md` 核心內容是 skill vetting protocol，涵蓋來源檢查、red flags、permission scope 與 risk classification。
- 提供的 GitHub `curl` 指令屬於參考用法，不代表 skill 本身會自動執行這些操作。
- 初步判斷此 candidate 的價值在於治理規則與審查框架，不在於功能性自動化。

## Review Triggers

- Scripts / executable files: No
- Install steps: No
- Network access: No
- Credentials / secrets / tokens: No
- Notes:
  - `SKILL.md` 提到應檢查 network、credentials 等風險，但目前 candidate 本身未包含對應執行邏輯。
  - 無需自動升級 `Full Review`，但可由人工決定是否將其內容吸收進治理規則。

## Permission Scope

- Reads:
  - 需要讀取候選 skill 的說明檔與相關原始檔，供人工或 AI 審查。
- Writes:
  - 未定義任何寫入行為。
- Commands:
  - 未定義必須執行的命令；文件中僅列出可選的 GitHub 查詢範例。
- Network:
  - 無強制網路需求；若要查 GitHub metadata，屬人工決定的額外動作。

## Risk Level

- low

## Recommendation

- 保留 pending
- 可考慮將其審查框架吸收為 intake governance 規則，而不一定要把此 candidate 視為正式功能型 skill 收錄。

## Open Questions

- 這類治理型內容是否應正式收錄於 `skills/`，還是改寫為 `AGENTS.md` / template 規則較合適？
- 是否需要補一版專屬於此 KB 的精簡 vetting checklist，而不是直接沿用外部文字？

## Decision Log

- 2026-01-15: 建立 pending candidate 並完成 `Quick Review` 範例。
