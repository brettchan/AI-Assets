# Agent Skill & Prompt KB Index

> 本頁由 Dataview 自動生成，請在 Obsidian 閱讀模式下查看。

## Installed Skills

```dataview
TABLE WITHOUT ID file.link AS Package, name, skill_type, family_role, platform, confidence, last_tested, tags
FROM "skills"
WHERE file.name = "META" AND status = "active" AND installed = true
SORT name ASC
```

## KB-only Skills

> 已正式納管，但目前不可假設能在主要 Codex 環境直接呼叫。

```dataview
TABLE WITHOUT ID file.link AS Package, name, skill_type, family_role, platform, confidence, last_tested, tags
FROM "skills"
WHERE file.name = "META" AND status = "active" AND installed = false
SORT name ASC
```

## Active Prompts

```dataview
TABLE WITHOUT ID file.link AS Package, name, prompt_type, platform, confidence, imported, last_tested, tags
FROM "prompts"
WHERE file.name = "META" AND status = "active"
SORT name ASC
```

## Pending Inbox

```dataview
TABLE WITHOUT ID file.link AS Candidate, name, type, created, source_type, source_ref, platform
FROM "intake/pending"
WHERE file.name = "NOTES" AND status = "pending"
SORT created ASC
```

## Rejected History

```dataview
TABLE WITHOUT ID file.link AS Record, name, type, created, source_type, source_ref, file.mtime AS reviewed
FROM "intake/rejected"
SORT file.mtime DESC
```
