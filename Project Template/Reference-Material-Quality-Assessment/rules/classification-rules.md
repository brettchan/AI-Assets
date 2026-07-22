# Classification Rules

## Core rule

Every document gets **exactly one** category. If a document plausibly fits two, apply the tie-break below and record the reasoning in `category_rationale`. Never invent categories not in the rubric.

## Tie-break: most specific wins

Order categories from most specific to most general in the rubric. A document matching a more specific category goes there even if it also matches a general one.

Example (the default set for AI-governance projects):

```
ISO42001  >  AIGP  >  AI Governance  >  Others
```

- **ISO42001** — the document's primary subject is ISO/IEC 42001 (AIMS): the standard itself, implementation guides, checklists, auditor training, gap analyses, or its mapping to other ISO standards (27001, 27701) *where 42001 is the anchor*.
- **AIGP** — the primary subject is the IAPP AIGP certification: study guides, exam questions, participant guides, study supplements, body-of-knowledge material.
- **AI Governance** — general AI governance content (frameworks, toolkits, regulation overviews, EU AI Act, NIST AI RMF) that is not anchored to ISO 42001 or the AIGP exam.
- **Others** — everything else, including documents whose primary subject is a different standard (e.g., a pure ISO 27001 guide with no AI/42001 anchor).

## How to decide "primary subject"

Judge by, in order: (1) title and stated purpose, (2) the dominant share of content, (3) the intended audience/use. A document that *mentions* ISO 42001 in one chapter but is 90% AIGP exam prep is AIGP. A 42001-vs-27001 mapping whose anchor is implementing 42001 is ISO42001.

## Required output

For each document, the evaluation JSON must contain:

- `category` — one label from the rubric's list
- `category_rationale` — 1–3 sentences: what the primary subject is, and if a second category was plausible, why it lost the tie-break.
