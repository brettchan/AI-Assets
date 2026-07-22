# Workflow — Mandatory 6-Phase SOP

Execute phases strictly in order. Do not skip a phase or a gate.

## Phase 0 — Environment Preflight

1. **Network test (by real fetch, never by reading config files):** fetch a lightweight authoritative URL (e.g. `https://www.iso.org` or `https://www.iaea.org`). Success = usable network.
2. If the fetch fails:
   - STOP. Do not proceed silently.
   - Tell the user network verification is required for source-credibility checks, and show how to enable it:
     - **Codex CLI:** restart with `codex -s workspace-write -c 'sandbox_workspace_write.network_access=true'` (note: on macOS, `network_access = true` in config.toml may be silently ignored — use the CLI flag).
     - **Claude:** network is normally available; if blocked, ask the user to check workspace/network settings.
   - Only if the user explicitly consents, continue in **degraded mode**: every evaluation JSON must set `"degraded_mode": true` and the report must carry a prominent "external verification not performed" notice.
3. Check Python availability for `scripts/` (`python3 --version`).
4. **pypdf check:** `pypdf` (cross-platform, any OS) is used by `scripts/inventory.py` for PDF page counts, which drive the long-document flag. Test with `python3 -c "import pypdf"`. If not installed:
   - Ask the user: "pypdf is not installed. May I install it (`pip install pypdf`)? Without it, page counts are unavailable and long-document detection falls back to file size, which is less accurate."
   - User agrees → install (add `--break-system-packages` if pip refuses on an externally-managed environment), re-test, then proceed.
   - User declines → proceed with the size-based fallback and note this in the Phase 1 intake report.
5. Check subagent capability. Record the result; it determines the Phase 3 execution mode.

## Phase 1 — Intake

1. Run `python3 scripts/inventory.py`. It writes `work/inventory.json` and prints a summary.
2. Report to the user: document count, total size, page counts, and which documents are flagged `long` (see evaluation-rules.md for the threshold and its consequences).
3. If any file is unreadable or an unsupported format, report it now — not in Phase 3.
4. **Model-fit advisory:** from the inventory and document titles/types, assess whether the current model and effort level fit the workload, and include the assessment in the intake report. Signals that argue for a stronger model or higher effort: (a) many documents whose evaluation hinges on clause-level standards comparison (C4-heavy collections), (b) topics where authoritative sources are likely to conflict and need adjudication, (c) scanned/image PDFs or non-English documents requiring extra interpretation, (d) very large collections (> 30 docs). Signals that a mid-tier model suffices: mostly well-known providers, few C4 checkpoints, consistency already guarded by this framework's rubric + scripts. State the recommendation explicitly ("current setup is adequate" or "consider switching to X before Phase 3, because Y").
5. **Switch point:** the Phase 2 rubric gate is the natural moment to change model/effort — the user is already pausing to approve the rubric, and all Phase 0–2 outputs persist on disk, so restarting the session with a different model loses nothing. Never recommend switching mid-Phase-3: partially evaluated collections risk cross-model scoring inconsistency; if a switch happens anyway, note it and let consistency_check.py findings be reviewed with that in mind.

## Phase 2 — Rubric (MANDATORY USER GATE)

1. Take the user's brief (topic outline, desired categories, evaluation criteria) and generate `work/rubric.md` per `rubric-generation-rules.md`.
2. Present the rubric to the user and **wait for explicit approval**.
3. Do not begin Phase 3 until the user approves. If the user changes criteria, regenerate and re-confirm.

## Phase 3 — Per-Document Evaluation

1. Evaluation order: as listed in `work/inventory.json` (sorted by filename).
2. For each document, follow `evaluation-rules.md` and write `work/evaluations/<doc_id>.json`.
3. **Execution mode:**
   - Subagents available → one subagent per document (or per batch of 2–3 short documents). Each subagent receives: the rubric, the classification rules, the evaluation rules, and its assigned file path(s). Each returns only the structured JSON.
   - No subagents → process sequentially. After finishing a document, write its JSON and release its content from working context. Never carry full document text forward.
4. Long documents (flagged in inventory) must use the structured-extraction procedure in `evaluation-rules.md` — never page-by-page full reading.
5. Progress checkpoint: after every 5 documents, confirm the evaluations directory matches the inventory (no silent skips).

## Phase 4 — Consistency Pass

1. Run `python3 scripts/validate_evaluations.py` — schema/completeness check. Fix every reported problem.
2. Run `python3 scripts/consistency_check.py` — flags score outliers within the same provider type and suspicious uniformity.
3. **Semantic review:** for every flagged pair/group, either (a) justify the difference in the affected JSONs' `notes`, or (b) re-evaluate the outlier. A flag must never be left unaddressed.
4. Re-run both scripts until clean (or all remaining flags carry documented justifications).

## Phase 5 — Report

1. Generate the report per `report-template.md` into `report/`.
2. Default deliverable: one Markdown report plus (if the user's environment renders it) a `.docx` or `.xlsx` companion when the user asks for one. Ask the user only if the format materially matters and was not specified.
3. Every per-document section must list the external verification sources used (URLs), per the citation requirements in `evaluation-rules.md`.
4. Present the report location to the user. Done.
