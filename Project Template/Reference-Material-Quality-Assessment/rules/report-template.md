# Report Template

Final report goes to `report/`. Default: Markdown (`report/quality-assessment-report.md`). Produce a `.docx`/`.xlsx` companion only when the user asks. Report language: match the language of the user's brief unless the user specifies otherwise.

## Required structure

### 1. Executive summary
- Scope: how many documents, categories, evaluation date, rubric version.
- Headline findings: distribution of grades, the strongest and weakest materials, any systemic patterns (e.g., "all vendor-published checklists scored ≤ 2 on neutrality").
- If `degraded_mode` was used anywhere: a prominent notice, listing affected documents.

### 2. Methodology (brief)
- One paragraph on the workflow (rubric-gated, per-document structured evaluations, scripted consistency checks).
- The rubric summary table (criteria + weights + grade bands). Reference `work/rubric.md` for full anchors.
- Evidence typing explanation: what `direct` vs `indirect` means; explicit statement that C3-type popularity assessments are usually indirect estimates.

### 3. Classification overview
Table: doc_id | filename | category | one-line rationale. Followed by counts per category.

### 4. Ranking table
All documents sorted by overall score: doc_id | filename | category | overall | grade | one-line key finding. This is the page a reader uses to decide what to trust.

### 5. Per-document assessments
One subsection per document, in doc_id order:

- **Header:** filename, category, provider (name + type), publication date, overall score + grade.
- **Scores table:** criterion | score | evidence type | evidence (one line each).
- **Key findings:** the 2–4 sentence trust summary.
- **Verification sources:** bulleted list of title + URL actually consulted for THIS document (from `verification_sources`). Mandatory — a per-document section without its sources is incomplete.

### 6. Consistency & limitations
- Outcome of the Phase 4 consistency pass: what was flagged, how it was resolved.
- Honest limitations: criteria that were largely N/V or indirect, unverifiable providers, paywalled standards preventing clause-level comparison, etc.

### 7. Recommendations
- Which documents to use as primary references, which with caution, which to discard.
- Gaps in the collection worth filling (topics with no high-grade source).

## Style rules

- Every factual claim about external verification must trace to a listed source.
- No fake precision: indirect evidence is reported as an estimate, N/V is reported as N/V.
- Concise prose; tables for anything tabular; no marketing language.
