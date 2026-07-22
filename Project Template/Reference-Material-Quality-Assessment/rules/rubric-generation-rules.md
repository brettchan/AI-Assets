# Rubric Generation Rules

How to turn the user's brief into `work/rubric.md`. The rubric is the single scoring standard for the whole project — every document gets the identical treatment.

## Inputs

From the user's brief, extract:

1. **Topic outline** — what the collection is about.
2. **Categories** — the classification labels (each document gets exactly one; see `classification-rules.md`).
3. **Evaluation criteria** — the user's required criteria. Map them onto the default criteria below; add project-specific criteria only if the user asks for something the defaults don't cover.

## Default criteria (use unless the user overrides)

| # | Criterion | What it measures |
|---|-----------|------------------|
| C1 | Provider credibility | Trustworthiness of the issuing organization or individual |
| C2 | Topic consistency | Does the content actually cover its claimed subject, coherently? |
| C3 | Citation / reference popularity | How widely the document (or highly similar material) is cited or referenced |
| C4 | Standards alignment | Where the document cites or maps to standards/regulations, is it consistent with the actual text of those standards? |
| C5 | Neutrality | Free of advertising, product placement, or promotional intent? |
| C6 | Accuracy & currency | Free of clear errors and outdated information? |

## Scoring anchors (1–5, define for every criterion in the rubric)

Every criterion gets explicit anchors. Template — adapt wording per criterion:

- **5** — Verified against authoritative sources; no issues found.
- **4** — Minor issues that do not affect usability; core content verified.
- **3** — Mixed: usable, but with identified gaps, unverifiable claims, or dated sections.
- **2** — Significant problems (material errors, strong promotional slant, or major misalignment with cited standards).
- **1** — Unreliable: fails the criterion outright.
- **N/V** — Not verifiable with available sources. N/V is a legitimate result; never guess a number to avoid it.

Example anchors for C1 (provider credibility): 5 = standards body / government / recognized certification body; 4 = established professional association, accredited academic institution; 3 = established commercial vendor or consultancy with domain track record; 2 = individual or entity with limited verifiable footprint; 1 = provider cannot be identified or has documented credibility problems.

## Source priority for verification (descending)

1. Standards bodies (ISO, IEC, CEN/CENELEC, national bodies)
2. Government / regulators (e.g., EU Commission, NIST, national DPAs)
3. Authoritative non-profits / professional bodies (e.g., IAPP, OECD, accredited certification bodies)
4. Peer-reviewed academic sources
5. Established industry publications and vendor documentation
6. Forums, news aggregators, blogs — **only when nothing above is available**, and label the evidence accordingly.

## Evidence typing

The rubric must state: every score is backed by evidence labeled **direct** (the source explicitly supports the claim) or **indirect** (inferred, e.g. estimating citation popularity from the provider's prominence). C3 in particular is usually indirect — the rubric must say so explicitly so the report never presents fake precision.

## Weights and overall grade

- Default: equal weights, overall = mean of scored criteria (N/V excluded from the mean but listed).
- Overall grade bands: A ≥ 4.5, B ≥ 3.5, C ≥ 2.5, D < 2.5.
- If the user wants different weights, record them in the rubric with rationale.

## Output format of `work/rubric.md`

1. Project scope (1 short paragraph, from the user's brief)
2. Category list with one-line definitions and the tie-break order
3. Criteria table: ID, name, definition, anchors 1–5, expected evidence type
4. Source priority list
5. Weights and grade bands
6. A line stating: "This rubric was approved by the user on <date>." — filled in only after actual approval.
