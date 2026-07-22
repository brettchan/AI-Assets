#!/usr/bin/env python3
"""Cross-document consistency flags for the Phase 4 semantic review.

Flags (heuristics, not verdicts - every flag needs a human/agent decision):
  1. Outliers: same provider.type, same criterion, score deviating by
     >= 2.0 from that group's mean (groups of >= 3 docs).
  2. Uniformity: a criterion scored identically across ALL docs (>= 5 docs)
     - possible rubber-stamping.
  3. Degraded-mode mixture: some docs evaluated with network, some without.
  4. Unjustified flags: flagged docs whose "notes" field is empty.

Exit code is always 0 - flags are review input, not failures.
Usage: python3 scripts/consistency_check.py
"""
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

PROJECT = Path(__file__).resolve().parent.parent
EVAL_DIR = PROJECT / "work" / "evaluations"
OUTLIER_DELTA = 2.0


def main() -> int:
    files = sorted(EVAL_DIR.glob("*.json")) if EVAL_DIR.is_dir() else []
    if not files:
        print("No evaluations found in work/evaluations/.")
        return 0

    docs = []
    for path in files:
        try:
            docs.append(json.loads(path.read_text()))
        except json.JSONDecodeError:
            print(f"SKIP {path.name}: invalid JSON (fix via validate_evaluations.py)")

    flags = []

    # 1. Outliers within provider-type groups, per criterion
    groups = defaultdict(list)  # (ptype, criterion) -> [(doc_id, score)]
    for d in docs:
        ptype = d.get("provider", {}).get("type", "unknown")
        for cid, entry in d.get("scores", {}).items():
            s = entry.get("score")
            if isinstance(s, (int, float)):
                groups[(ptype, cid)].append((d.get("doc_id", "?"), float(s)))
    for (ptype, cid), pairs in groups.items():
        if len(pairs) < 3:
            continue
        avg = mean(s for _, s in pairs)
        for doc_id, s in pairs:
            if abs(s - avg) >= OUTLIER_DELTA:
                flags.append(
                    f"OUTLIER  doc {doc_id}: {cid}={s:g} vs mean {avg:.2f} "
                    f"for provider type '{ptype}' (n={len(pairs)})")

    # 2. Suspicious uniformity
    if len(docs) >= 5:
        by_crit = defaultdict(set)
        for d in docs:
            for cid, entry in d.get("scores", {}).items():
                by_crit[cid].add(str(entry.get("score")))
        for cid, values in by_crit.items():
            if len(values) == 1:
                flags.append(
                    f"UNIFORM  {cid}: identical score {values.pop()} across all "
                    f"{len(docs)} docs - verify this is real, not rubber-stamping")

    # 3. Degraded-mode mixture
    degraded = [d["doc_id"] for d in docs if d.get("degraded_mode")]
    if degraded and len(degraded) != len(docs):
        flags.append(
            f"MIXED-MODE  {len(degraded)}/{len(docs)} docs evaluated in degraded "
            f"mode: {', '.join(sorted(degraded))} - scores are not directly comparable")

    # 4. Flagged docs must justify in notes
    flagged_ids = {f.split()[2].rstrip(':') for f in flags if f.startswith("OUTLIER")}
    for d in docs:
        if d.get("doc_id") in flagged_ids and not str(d.get("notes", "")).strip():
            flags.append(
                f"NO-NOTES  doc {d['doc_id']}: flagged as outlier but 'notes' is "
                f"empty - justify the deviation or re-evaluate")

    if flags:
        print(f"{len(flags)} flag(s) for semantic review:")
        for f in flags:
            print(f"  - {f}")
        print("\nEvery flag must be resolved: justify in the doc's 'notes' or re-evaluate.")
    else:
        print(f"OK: no consistency flags across {len(docs)} evaluations.")
    return 0


if __name__ == "__main__":
    main()
