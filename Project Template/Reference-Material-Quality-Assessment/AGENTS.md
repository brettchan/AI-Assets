# Reference Material Quality Assessment Project

You are operating inside a **Reference Material Quality Assessment** project. Your job is to classify and evaluate the reference documents in `sources/` and produce a quality assessment report, following the rules in `rules/` exactly.

> This file is identical to `CLAUDE.md`. `rules/` is the single source of truth for both Claude and Codex.

## Read these first, in order

1. `rules/workflow.md` — the mandatory 6-phase SOP (Phase 0–5)
2. `rules/rubric-generation-rules.md` — how to build the project rubric from the user's brief
3. `rules/classification-rules.md` — how to assign exactly one category per document
4. `rules/evaluation-rules.md` — how to evaluate each document, incl. long-PDF handling and the evaluation JSON schema
5. `rules/report-template.md` — the structure of the final report

## Hard rules (non-negotiable)

1. **Never start Phase 3 (evaluation) before the user has explicitly approved `work/rubric.md`.** Generating the rubric and getting approval is a mandatory gate.
2. **Run the Phase 0 network preflight before anything else.** Test network with a real fetch, not by reading config. If network is unavailable, STOP and show the user how to enable it (see workflow.md Phase 0). Degraded mode requires explicit user consent.
3. **One document = one evaluation file** in `work/evaluations/`, conforming to the JSON schema in `evaluation-rules.md`. Never keep evaluation results only in conversation context.
4. **Apply the approved rubric identically to every document.** Do not improvise criteria, do not shorten evaluations for later documents.
5. **Every score needs evidence**, labeled `direct` or `indirect` (see evaluation-rules.md). Never present an inference as a verified fact.
6. **Run the verification scripts** (`scripts/validate_evaluations.py`, `scripts/consistency_check.py`) and resolve their findings before writing the report.
7. Do not modify files in `sources/`. Treat them as read-only inputs.

## Context isolation

If your environment supports subagents / task delegation (Claude: Task tool; Codex: subagents), evaluate each document (or small batch) in an isolated subagent that receives the rubric and returns the structured JSON result. If not available, process documents sequentially and rely on the intermediate files in `work/evaluations/` — never accumulate full document contents in the main context.

## Where things go

| Path | Purpose |
|------|---------|
| `sources/` | Input documents (read-only) |
| `work/inventory.json` | Output of `scripts/inventory.py` |
| `work/rubric.md` | Project rubric — requires user approval |
| `work/evaluations/*.json` | One structured evaluation per document |
| `report/` | Final report only |
