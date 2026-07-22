#!/usr/bin/env python3
"""Lightweight wiki sensors (Python port of wiki_sensors.ps1).

Checks:
  1. broken-link       : unresolved [[wiki links]] across the wiki layer
  2. missing-section   : required sections on source pages
  3. missing-provenance: Source section must declare raw file (or consolidated
                         note), source type, and ingest date
  4. index-coverage    : every navigable page is listed in wiki/index.md
  5. overview-coverage : every topic / entity page is listed in wiki/overview.md
  6. orphan-page       : navigable pages with no inbound semantic references
  7. weak-linkage      : concept/topic/entity/note pages with <2 semantic connections
  8. freshness         : index / overview / log staleness vs newest content,
                         and log date coverage vs newest ingest date
  9. secret-scan       : secret patterns in wiki + STATUS.md (full pattern set)
                         and raw/ (high-confidence patterns only)
 10. entity-gap        : watchlisted named tools/systems substantively discussed
                         by >= 3 source pages must have an entity page
                         (watchlist: scripts/entity_watchlist.txt)
  11. folder-boundary   : root folders and references roles must follow the
                         repository folder contract; wiki must not depend on
                         output/ or tmp/. personal-hold/ is recognized at the
                         root but its contents are never traversed or processed.

Usage:
  python3 scripts/wiki_sensors.py [--json]

Exit code 0 when clean, 1 when issues found.
"""

import argparse
import datetime as dt
import json
import os
import re
import sys
import unicodedata
import urllib.parse

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WIKI_ROOT = os.path.join(REPO_ROOT, "wiki")

EXCLUDED_NAMES = {"README.md", "SOURCE_PAGE_TEMPLATE.md"}
ENTRY_PAGE_KEYS = {"index", "overview", "log"}
SEMANTIC_KINDS = {"sources", "concepts", "topics", "entities", "notes"}
WEAK_LINKAGE_KINDS = {"concepts", "topics", "entities", "notes"}

ALLOWED_ROOT_DIRS = {
    ".git",
    ".obsidian",
    "PRD",
    "guides",
    "output",
    "personal-hold",
    "raw",
    "references",
    "scripts",
    "wiki",
}
ALLOWED_ROOT_FILES = {
    ".editorconfig",
    ".gitignore",
    "AGENTS.md",
    "CHANGELOG.md",
    "CONTRIBUTING.md",
    "INGEST_CHECKLIST.md",
    "LICENSE",
    "LICENSE.md",
    "README.md",
    "STATUS.archive.md",
    "STATUS.md",
    "USER_PROFILE_TEMPLATE.md",
}
ALLOWED_REFERENCE_DIRS = {"derived", "external"}
BASELINE_PATH = os.path.join(REPO_ROOT, "scripts", "wiki_sensor_baseline.json")
IGNORED_ROOT_DIRS = {"personal-hold"}
IGNORED_METADATA_NAMES = {".DS_Store"}

LINK_RE = re.compile(r"\[\[([^\]]+)\]\]")
MARKDOWN_LINK_RE = re.compile(r"!?\[[^\]]*\]\((<[^>]+>|[^)\s]+)(?:\s+[\"'][^\"']*[\"'])?\)")

REQUIRED_SOURCE_SECTIONS = [
    "Summary",
    "Key Takeaways",
    "Important Details",
    "Related Pages",
    "Why It Matters",
    "Source",
]

# Full pattern set: applied to wiki layer + STATUS.md (parity with the ps1).
SECRET_PATTERNS_FULL = [
    ("google-api-key", re.compile(r"AIza[0-9A-Za-z\-_]{20,}")),
    ("notion-token", re.compile(r"ntn_[A-Za-z0-9_]{10,}")),
    ("openai-style-key", re.compile(r"\bsk-[A-Za-z0-9\-_]{20,}")),
    ("ssh-public-key", re.compile(r"ssh-ed25519\s+[A-Za-z0-9+/=]{20,}")),
    ("private-key-block", re.compile(r"BEGIN [A-Z ]*PRIVATE KEY")),
    (
        "credential-assignment",
        re.compile(r"(?i)\b(password|passwd|api[_ -]?key|apikey|token|secret)\b\s*[:=]\s*\S{8,}"),
    ),
    ("ipv4", re.compile(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.])")),
    ("email-address", re.compile(r"(?i)[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}")),
]

# High-confidence subset: applied to raw/ (raw is immutable and noisy, so only
# flag findings that almost certainly require credential rotation).
SECRET_PATTERNS_HIGH_CONFIDENCE = [
    p for p in SECRET_PATTERNS_FULL
    if p[0] in {"google-api-key", "notion-token", "openai-style-key", "ssh-public-key", "private-key-block"}
]

PROVENANCE_SKIP_LINE = re.compile(r"^\s*-\s+(Raw file|Source type|Ingested on|原始檔案|來源類型|Ingest 日期)\s*[:：]")


def nfc(s):
    return unicodedata.normalize("NFC", s)


def read_text(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def rel(path, base=REPO_ROOT):
    return os.path.relpath(path, base).replace(os.sep, "/")


def link_target_key(raw_link):
    target = raw_link.split("|")[0].split("#")[0].strip()
    return nfc(target) if target else None


def key_kind(key):
    return key.split("/")[0] if "/" in key else key


def walk_md(root):
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in (".git", ".obsidian")]
        for fn in sorted(fns):
            if fn.endswith(".md"):
                yield os.path.join(dp, fn)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true")
    parser.add_argument(
        "--regression-only",
        action="store_true",
        help="exit non-zero only for findings not present in wiki_sensor_baseline.json",
    )
    args = parser.parse_args()

    if not os.path.isdir(WIKI_ROOT):
        print(f"wiki directory not found: {WIKI_ROOT}", file=sys.stderr)
        return 2

    issues = []

    def add(category, message):
        issues.append({"category": category, "message": message})

    # 11. Folder boundary contract. This runs early so structural drift remains
    # visible even when the wiki itself is internally consistent.
    for name in sorted(os.listdir(REPO_ROOT)):
        if name in IGNORED_METADATA_NAMES:
            continue
        path = os.path.join(REPO_ROOT, name)
        if os.path.isdir(path):
            if name not in ALLOWED_ROOT_DIRS:
                add("folder-boundary", f"unexpected root directory '{name}/'")
        elif name not in ALLOWED_ROOT_FILES:
            add("folder-boundary", f"unexpected root file '{name}'")

    references_root = os.path.join(REPO_ROOT, "references")
    if os.path.isdir(references_root):
        for name in sorted(os.listdir(references_root)):
            if name in IGNORED_METADATA_NAMES:
                continue
            path = os.path.join(references_root, name)
            if os.path.isdir(path) and name not in ALLOWED_REFERENCE_DIRS:
                add("folder-boundary", f"references/ has unexpected role directory '{name}/'")
            elif os.path.isfile(path) and name != "README.md":
                add("folder-boundary", f"references/ has unexpected root file '{name}'")
        for role in sorted(ALLOWED_REFERENCE_DIRS):
            role_root = os.path.join(references_root, role)
            if not os.path.isdir(role_root):
                add("folder-boundary", f"references/{role}/ is missing")
                continue
            for name in sorted(os.listdir(role_root)):
                if name in IGNORED_METADATA_NAMES:
                    continue
                path = os.path.join(role_root, name)
                if os.path.isfile(path) and name not in {".gitkeep", "README.md"}:
                    add(
                        "folder-boundary",
                        f"references/{role}/ has file '{name}' outside a domain directory",
                    )

    all_wiki_md = list(walk_md(WIKI_ROOT))
    scan_wiki_md = [p for p in all_wiki_md if os.path.basename(p) not in EXCLUDED_NAMES]
    anchor_paths = {os.path.join(WIKI_ROOT, n) for n in ("index.md", "overview.md", "log.md")}
    content_pages = [p for p in scan_wiki_md if p not in anchor_paths]

    linkable = {}  # key (wiki-relative, no .md) -> path
    for p in scan_wiki_md:
        key = nfc(rel(p, WIKI_ROOT)[:-3])
        linkable[key] = p

    # Repo-level file set for resolving cross-folder links (raw/, references/,
    # guides/, PRD/, ...). The user-managed personal-hold/ subtree is pruned
    # before traversal and never inspected. NFC-normalized for macOS.
    repo_files = set()
    for dp, dns, fns in os.walk(REPO_ROOT):
        dns[:] = [d for d in dns if d not in {".git", ".obsidian", *IGNORED_ROOT_DIRS}]
        for fn in fns:
            repo_files.add(nfc(rel(os.path.join(dp, fn))))

    inbound = {k: set() for k in linkable}
    outbound = {k: set() for k in linkable}

    # 1. Broken Obsidian links in the wiki layer.
    for p in scan_wiki_md:
        rel_file = rel(p)
        source_key = nfc(rel(p, WIKI_ROOT)[:-3])
        content = read_text(p)
        if re.search(r"\[\[(?:output|tmp)/", content) or re.search(
            r"!?\[[^\]]*\]\((?:<)?(?:\.\./)*(?:output|tmp)/", content
        ):
            add("folder-boundary", f"{rel_file} depends on non-canonical output/ or tmp/")
        for m in LINK_RE.finditer(content):
            target = link_target_key(m.group(1))
            if target is None:
                continue
            if target in linkable:
                outbound[source_key].add(target)
                inbound[target].add(source_key)
                continue
            # Cross-folder link: resolve against repo root (with or without .md).
            if "/" in target:
                if target in repo_files or (target + ".md") in repo_files:
                    continue
                add("broken-link", f"{rel_file} references missing link [[{target}]]")
                continue
            add("broken-link", f"{rel_file} references missing wiki link [[{target}]]")

    # Support-layer Obsidian links must also resolve, even though references/
    # remains non-canonical and does not participate in wiki linkage counts.
    support_md = []
    if os.path.isdir(references_root):
        support_md = list(walk_md(references_root))
    for p in support_md:
        rel_file = rel(p)
        content = read_text(p)
        for m in LINK_RE.finditer(content):
            target = link_target_key(m.group(1))
            if target is None:
                continue
            if target in linkable:
                continue
            if "/" in target and (target in repo_files or (target + ".md") in repo_files):
                continue
            add("broken-support-link", f"{rel_file} references missing link [[{target}]]")

    # Standard Markdown local links are resolved relative to their containing
    # file. Raw files remain immutable, so missing raw attachments are reported
    # as warnings rather than rewritten in place.
    def scan_markdown_links(path, category):
        content = re.sub(r"```.*?```", "", read_text(path), flags=re.S)
        for m in MARKDOWN_LINK_RE.finditer(content):
            target = m.group(1).strip().strip("<>")
            if not target or target.startswith(("#", "http://", "https://", "mailto:", "data:")):
                continue
            target = urllib.parse.unquote(target).split("#", 1)[0].split("?", 1)[0]
            if not target:
                continue
            resolved = target if os.path.isabs(target) else os.path.normpath(os.path.join(os.path.dirname(path), target))
            if not os.path.exists(resolved):
                add(category, f"{rel(path)} references missing local target '{target}'")

    for p in all_wiki_md + support_md:
        scan_markdown_links(p, "broken-markdown-link")

    raw_root = os.path.join(REPO_ROOT, "raw")
    raw_md = list(walk_md(raw_root)) if os.path.isdir(raw_root) else []
    for p in raw_md:
        scan_markdown_links(p, "raw-attachment-link")

    # 2 + 3. Source page sections and provenance.
    sources_dir = os.path.join(WIKI_ROOT, "sources")
    source_pages = [
        os.path.join(sources_dir, f)
        for f in sorted(os.listdir(sources_dir))
        if f.endswith(".md") and f not in EXCLUDED_NAMES
    ]
    ingest_dates = []
    for p in source_pages:
        rel_file = rel(p)
        content = read_text(p)
        for section in REQUIRED_SOURCE_SECTIONS:
            if not re.search(rf"(?m)^##\s+{re.escape(section)}\b", content):
                add("missing-section", f"{rel_file} is missing required source section '{section}'")
        has_raw = re.search(r"(?m)^\s*-\s+Raw file\s*[:：]", content)
        has_consolidated = re.search(r"(?m)^\s*-\s+Source material\s*[:：]", content) or "無獨立 raw" in content
        if not (has_raw or has_consolidated):
            add("missing-provenance", f"{rel_file} has no 'Raw file:' entry or consolidated-source note")
        if not re.search(r"(?m)^\s*-\s+Source type\s*[:：]", content):
            add("missing-provenance", f"{rel_file} has no 'Source type:' entry")
        m = re.search(r"Ingested on\s*[:：]\s*`?(\d{4}-\d{2}-\d{2})`?", content)
        if m:
            ingest_dates.append(dt.date.fromisoformat(m.group(1)))
        else:
            add("missing-provenance", f"{rel_file} has no 'Ingested on:' date")

    # 4. Index coverage.
    index_path = os.path.join(WIKI_ROOT, "index.md")
    index_content = nfc(read_text(index_path))
    navigable = [k for k in linkable if key_kind(k) in SEMANTIC_KINDS]
    for key in sorted(navigable):
        if not re.search(r"\[\[" + re.escape(key) + r"(\||\]\])", index_content):
            add("index-coverage", f"wiki/index.md does not reference [[{key}]]")

    # 5. Overview coverage for topics / entities.
    overview_path = os.path.join(WIKI_ROOT, "overview.md")
    overview_content = nfc(read_text(overview_path))
    for key in sorted(k for k in linkable if key_kind(k) in {"topics", "entities"}):
        if not re.search(r"\[\[" + re.escape(key) + r"(\||\]\])", overview_content):
            add("overview-coverage", f"wiki/overview.md does not reference [[{key}]]")

    # 6. Orphan pages.
    for key in sorted(navigable):
        semantic_inbound = {s for s in inbound[key] if s not in ENTRY_PAGE_KEYS}
        if not semantic_inbound:
            add("orphan-page", f"[[{key}]] has no inbound references outside index / overview / log")

    # 7. Weak linkage.
    for key in sorted(k for k in linkable if key_kind(k) in WEAK_LINKAGE_KINDS):
        semantic_inbound = {s for s in inbound[key] if s not in ENTRY_PAGE_KEYS}
        semantic_outbound = {
            t for t in outbound[key]
            if t not in ENTRY_PAGE_KEYS and key_kind(t) in SEMANTIC_KINDS
        }
        total = len(semantic_inbound) + len(semantic_outbound)
        if total < 2:
            add(
                "weak-linkage",
                f"[[{key}]] has only {total} semantic connection(s) "
                f"(inbound={len(semantic_inbound)}, outbound={len(semantic_outbound)})",
            )

    # 8. Freshness.
    if content_pages:
        latest_content_mtime = max(os.path.getmtime(p) for p in content_pages)
        for anchor in sorted(anchor_paths):
            if latest_content_mtime - os.path.getmtime(anchor) > 1:
                add("freshness", f"{os.path.basename(anchor)} is older than the newest wiki content file and may be stale")

    log_content = read_text(os.path.join(WIKI_ROOT, "log.md"))
    log_dates = [dt.date.fromisoformat(m.group(1)) for m in re.finditer(r"(?m)^## \[(\d{4}-\d{2}-\d{2})\]", log_content)]
    if ingest_dates and log_dates and max(ingest_dates) > max(log_dates):
        add("log-freshness", "wiki/log.md date coverage is older than the newest source ingest date")

    # 9. Secret scan.
    def scan_file(path, patterns, category):
        rel_file = rel(path)
        try:
            lines = read_text(path).splitlines()
        except OSError:
            return
        for i, line in enumerate(lines, 1):
            if PROVENANCE_SKIP_LINE.match(line):
                continue
            for name, regex in patterns:
                if regex.search(line):
                    add(category, f"{rel_file}:{i} matched {name}")

    for p in all_wiki_md:
        scan_file(p, SECRET_PATTERNS_FULL, "secret-scan")
    scan_file(os.path.join(REPO_ROOT, "STATUS.md"), SECRET_PATTERNS_FULL, "secret-scan")

    for p in raw_md:
        scan_file(p, SECRET_PATTERNS_HIGH_CONFIDENCE, "secret-scan-raw")

    # 10. Entity gap: watchlisted named tools/systems with >= ENTITY_THRESHOLD
    # substantive source-page mentions must have a wiki/entities/<key>.md page.
    ENTITY_THRESHOLD = 3
    SUBSTANTIVE_MENTIONS = 2  # matches per page to count as substantive discussion
    watchlist_path = os.path.join(REPO_ROOT, "scripts", "entity_watchlist.txt")
    if os.path.isfile(watchlist_path):
        entries = []
        for line in read_text(watchlist_path).splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split("|", 2)
            if len(parts) == 3:
                try:
                    entries.append((parts[0].strip(), parts[1].strip(), re.compile(parts[2].strip())))
                except re.error:
                    add("entity-gap", f"invalid regex in entity_watchlist.txt entry '{parts[0]}'")
        source_texts = {p: read_text(p) for p in source_pages}
        for key, display, pattern in entries:
            pages = [p for p, txt in source_texts.items() if len(pattern.findall(txt)) >= SUBSTANTIVE_MENTIONS]
            if len(pages) >= ENTITY_THRESHOLD and not os.path.isfile(os.path.join(WIKI_ROOT, "entities", key + ".md")):
                add(
                    "entity-gap",
                    f"'{display}' is substantively discussed by {len(pages)} source pages "
                    f"but wiki/entities/{key}.md does not exist",
                )

    baseline_keys = set()
    if os.path.isfile(BASELINE_PATH):
        try:
            baseline_data = json.loads(read_text(BASELINE_PATH))
            baseline_keys = {
                (item["category"], item["message"])
                for item in baseline_data.get("issues", [])
            }
        except (OSError, ValueError, KeyError, TypeError) as exc:
            add("sensor-config", f"cannot read scripts/wiki_sensor_baseline.json: {exc}")

    for issue in issues:
        issue["baseline"] = (issue["category"], issue["message"]) in baseline_keys
    regressions = [issue for issue in issues if not issue["baseline"]]
    result = {
        "ok": not regressions if args.regression_only else not issues,
        "mode": "regression-only" if args.regression_only else "all-findings",
        "count": len(issues),
        "baseline_count": len(issues) - len(regressions),
        "regression_count": len(regressions),
        "issues": issues,
    }
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        if not issues:
            print("OK: no wiki sensor issues found.")
        else:
            print(f"Found {len(issues)} wiki sensor issue(s):")
            for issue in issues:
                suffix = " (baseline)" if issue.get("baseline") else ""
                print(f"[{issue['category']}] {issue['message']}{suffix}")
            if args.regression_only:
                print(f"Regression findings: {len(regressions)}")
    return 1 if (regressions if args.regression_only else issues) else 0


if __name__ == "__main__":
    sys.exit(main())
