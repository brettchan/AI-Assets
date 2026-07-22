# Evaluation Rules

## 1. General principles

- Apply the approved rubric (`work/rubric.md`) identically to every document. Same depth, same criteria, first document to last.
- Scores without evidence are invalid. Evidence without a type label (`direct`/`indirect`) is invalid.
- `N/V` (not verifiable) is an acceptable score. A guessed number is not.
- Do not modify anything in `sources/`.

## 2. Long-document handling (structured extraction)

A document is **long** if > 20 pages or > 2 MB (flagged in `work/inventory.json`). For long documents, do NOT read cover-to-cover. Extract, in this order:

1. **Identity block:** title page, publisher/author, publication or revision date, stated purpose/scope, licensing or promotional footprints.
2. **Structure:** table of contents / heading list — this is the basis for C2 (topic consistency).
3. **Claims sample:** introduction + conclusions/summary + 2–3 body sections chosen for maximum verification value (sections making factual or normative claims).
4. **Citation points:** every place the document quotes, maps to, or paraphrases a standard/regulation (clause numbers, article numbers). These are the C4 checkpoints — compare them against the actual standard's published structure/wording via external search.
5. **Red-flag scan:** pricing, product pitches, "contact us", certification-mill language (C5); dates and version references (C6).

Evaluate from the extraction. If a criterion cannot be fairly judged from the extraction, extract more — targeted, not wholesale.

## 3. External verification

- For every document, perform at least: (a) a search on the provider/publisher, (b) a search on the document or highly similar material (for C3), (c) for each C4 checkpoint, a check against the source-priority list in the rubric.
- Follow the rubric's source priority. Using a forum/news source when an authoritative source exists is an error.
- Record every consulted source (title + URL) in `verification_sources`. The report will surface them; an evaluation with an empty source list is invalid unless `degraded_mode` is true.
- Search cost control: 3–6 external lookups per document is the normal range. If a document needs more, note why.

## 4. Evaluation JSON schema

One file per document: `work/evaluations/<doc_id>.json`. `doc_id` comes from `work/inventory.json`.

```json
{
  "doc_id": "003",
  "filename": "Reference-Example.pdf",
  "evaluated_at": "2026-07-21",
  "category": "ISO42001",
  "category_rationale": "…",
  "provider": {
    "name": "…",
    "type": "standards-body | government | nonprofit-professional | academic | commercial | individual | unknown"
  },
  "publication_date": "YYYY-MM or unknown",
  "long_document": false,
  "degraded_mode": false,
  "scores": {
    "C1_provider_credibility":  { "score": 4,     "evidence": "…", "evidence_type": "direct" },
    "C2_topic_consistency":     { "score": 5,     "evidence": "…", "evidence_type": "direct" },
    "C3_citation_popularity":   { "score": "N/V", "evidence": "…", "evidence_type": "indirect" },
    "C4_standards_alignment":   { "score": 3,     "evidence": "…", "evidence_type": "direct" },
    "C5_neutrality":            { "score": 2,     "evidence": "…", "evidence_type": "direct" },
    "C6_accuracy_currency":     { "score": 4,     "evidence": "…", "evidence_type": "direct" }
  },
  "overall": { "score": 3.6, "grade": "B" },
  "verification_sources": [
    { "title": "…", "url": "https://…", "priority_tier": 1 }
  ],
  "key_findings": "2–4 sentences: the things a reader must know before trusting this document.",
  "notes": ""
}
```

Rules: keys must match exactly (validate_evaluations.py enforces this). Criterion keys follow the rubric — if the user's rubric adds/renames criteria, use the rubric's IDs consistently in all files. `overall.score` = mean of numeric scores only.

## 5. Context hygiene

- Subagent mode: the subagent gets rubric + rules + file path, returns only the JSON. The orchestrator never loads document bodies.
- Sequential mode: finish a document → write its JSON → drop its content. Never summarize one document "by memory" while reading another.

## 6. Degraded mode (network unavailable, user consented)

- C3, C4 and provider verification are performed from internal knowledge only; mark every affected evidence as `indirect`, set `degraded_mode: true`.
- The report must carry a prominent notice that external verification was not performed and results are provisional.
