#!/usr/bin/env python3
"""Scan sources/ and write work/inventory.json.

Stdlib-only; uses pypdf for PDF page counts if available, otherwise
falls back to size-based length estimation.

Usage: python3 scripts/inventory.py  (run from the project root)
"""
import json
import sys
from datetime import date
from pathlib import Path

LONG_PAGES = 20        # > this many pages => long document
LONG_BYTES = 2_000_000  # fallback when page count unavailable

PROJECT = Path(__file__).resolve().parent.parent
SOURCES = PROJECT / "sources"
WORK = PROJECT / "work"

try:
    from pypdf import PdfReader  # type: ignore
    HAVE_PYPDF = True
except ImportError:
    try:
        from PyPDF2 import PdfReader  # type: ignore
        HAVE_PYPDF = True
    except ImportError:
        HAVE_PYPDF = False


def pdf_pages(path: Path):
    if not HAVE_PYPDF:
        return None
    try:
        return len(PdfReader(str(path)).pages)
    except Exception as exc:  # noqa: BLE001
        print(f"  WARN: could not read {path.name}: {exc}", file=sys.stderr)
        return None


def main() -> int:
    if not SOURCES.is_dir():
        print("ERROR: sources/ not found. Run from the project root.", file=sys.stderr)
        return 1

    files = sorted(p for p in SOURCES.iterdir() if p.is_file() and not p.name.startswith("."))
    if not files:
        print("ERROR: sources/ is empty.", file=sys.stderr)
        return 1

    docs, problems = [], []
    for i, path in enumerate(files, start=1):
        size = path.stat().st_size
        pages = pdf_pages(path) if path.suffix.lower() == ".pdf" else None
        long_doc = (pages is not None and pages > LONG_PAGES) or (pages is None and size > LONG_BYTES)
        if path.suffix.lower() not in {".pdf", ".md", ".txt", ".html", ".docx", ".pptx", ".xlsx", ".csv"}:
            problems.append(f"{path.name}: unrecognized extension '{path.suffix}'")
        docs.append({
            "doc_id": f"{i:03d}",
            "filename": path.name,
            "size_bytes": size,
            "pages": pages,
            "long_document": long_doc,
        })

    WORK.mkdir(exist_ok=True)
    inventory = {
        "generated_at": date.today().isoformat(),
        "pypdf_available": HAVE_PYPDF,
        "long_threshold": {"pages": LONG_PAGES, "bytes_fallback": LONG_BYTES},
        "document_count": len(docs),
        "documents": docs,
        "problems": problems,
    }
    out = WORK / "inventory.json"
    out.write_text(json.dumps(inventory, indent=2, ensure_ascii=False))

    n_long = sum(d["long_document"] for d in docs)
    total_mb = sum(d["size_bytes"] for d in docs) / 1e6
    print(f"Inventory written to {out}")
    print(f"  documents: {len(docs)}  |  long: {n_long}  |  total size: {total_mb:.1f} MB")
    if not HAVE_PYPDF:
        print("  NOTE: pypdf not installed - page counts unavailable, using size fallback.")
    for p in problems:
        print(f"  PROBLEM: {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
