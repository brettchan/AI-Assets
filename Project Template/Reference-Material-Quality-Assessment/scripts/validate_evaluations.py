#!/usr/bin/env python3
"""Mechanical completeness check of work/evaluations/*.json against
work/inventory.json and the schema in rules/evaluation-rules.md.

Checks: every inventoried doc has exactly one evaluation; required keys
present; scores are 1-5 or "N/V"; evidence non-empty with valid type;
verification sources present unless degraded_mode.

Exit code 0 = clean, 1 = problems found.
Usage: python3 scripts/validate_evaluations.py
"""
import json
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
WORK = PROJECT / "work"
EVAL_DIR = WORK / "evaluations"

REQUIRED_TOP = [
    "doc_id", "filename", "evaluated_at", "category", "category_rationale",
    "provider", "publication_date", "long_document", "degraded_mode",
    "scores", "overall", "verification_sources", "key_findings",
]
PROVIDER_TYPES = {
    "standards-body", "government", "nonprofit-professional",
    "academic", "commercial", "individual", "unknown",
}
GRADES = {"A", "B", "C", "D"}


def err(problems, doc, msg):
    problems.append(f"[{doc}] {msg}")


def check_file(path: Path, problems: list):
    doc = path.name
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError as exc:
        err(problems, doc, f"invalid JSON: {exc}")
        return None

    for key in REQUIRED_TOP:
        if key not in data:
            err(problems, doc, f"missing key: {key}")
    if "provider" in data:
        ptype = data["provider"].get("type")
        if ptype not in PROVIDER_TYPES:
            err(problems, doc, f"invalid provider.type: {ptype!r}")

    scores = data.get("scores", {})
    if not scores:
        err(problems, doc, "scores is empty")
    numeric = []
    for cid, entry in scores.items():
        if not isinstance(entry, dict):
            err(problems, doc, f"{cid}: entry must be an object")
            continue
        s = entry.get("score")
        if s == "N/V":
            pass
        elif isinstance(s, (int, float)) and 1 <= s <= 5:
            numeric.append(float(s))
        else:
            err(problems, doc, f"{cid}: score must be 1-5 or \"N/V\", got {s!r}")
        if not str(entry.get("evidence", "")).strip():
            err(problems, doc, f"{cid}: evidence is empty")
        if entry.get("evidence_type") not in {"direct", "indirect"}:
            err(problems, doc, f"{cid}: evidence_type must be direct|indirect")

    overall = data.get("overall", {})
    if numeric and isinstance(overall.get("score"), (int, float)):
        mean = sum(numeric) / len(numeric)
        if abs(overall["score"] - mean) > 0.11:
            err(problems, doc,
                f"overall.score {overall['score']} != mean of numeric scores {mean:.2f}")
    if overall.get("grade") not in GRADES:
        err(problems, doc, f"invalid grade: {overall.get('grade')!r}")

    if not data.get("degraded_mode"):
        srcs = data.get("verification_sources", [])
        if not srcs:
            err(problems, doc, "verification_sources empty but degraded_mode is false")
        for s in srcs:
            if not s.get("url", "").startswith("http"):
                err(problems, doc, f"verification source without valid url: {s}")
    if not str(data.get("key_findings", "")).strip():
        err(problems, doc, "key_findings is empty")
    return data


def main() -> int:
    inv_path = WORK / "inventory.json"
    if not inv_path.exists():
        print("ERROR: work/inventory.json missing - run scripts/inventory.py first.")
        return 1
    inventory = json.loads(inv_path.read_text())
    inv_ids = {d["doc_id"]: d["filename"] for d in inventory["documents"]}

    problems: list = []
    eval_files = sorted(EVAL_DIR.glob("*.json")) if EVAL_DIR.is_dir() else []
    seen = {}
    for path in eval_files:
        data = check_file(path, problems)
        if data and "doc_id" in data:
            if data["doc_id"] in seen:
                err(problems, path.name, f"duplicate doc_id {data['doc_id']}")
            seen[data["doc_id"]] = data.get("filename")

    for doc_id, fname in inv_ids.items():
        if doc_id not in seen:
            problems.append(f"[inventory] doc {doc_id} ({fname}) has no evaluation")
        elif seen[doc_id] != fname:
            problems.append(
                f"[inventory] doc {doc_id}: filename mismatch "
                f"(inventory: {fname}, evaluation: {seen[doc_id]})")
    for doc_id in seen:
        if doc_id not in inv_ids:
            problems.append(f"[evaluations] doc_id {doc_id} not in inventory")

    if problems:
        print(f"FAIL: {len(problems)} problem(s):")
        for p in problems:
            print(f"  - {p}")
        return 1
    print(f"OK: {len(seen)}/{len(inv_ids)} evaluations complete and schema-valid.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
