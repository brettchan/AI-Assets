#!/usr/bin/env python3
"""Validate the governed, version-controlled surface of an Agent Skill/Prompt KB.

This intentionally does not make lifecycle decisions for intake/pending.
It uses only the Python standard library so Git hooks can run without setup.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set, Tuple


SKILL_FIELDS = {
    "name",
    "slug",
    "type",
    "skill_type",
    "source",
    "platform",
    "status",
    "confidence",
    "tags",
    "imported",
    "installed",
}
PROMPT_FIELDS = {
    "name",
    "slug",
    "type",
    "prompt_type",
    "source",
    "platform",
    "status",
    "confidence",
    "tags",
    "imported",
}
WIKI_LINK_RE = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]+)?(?:\|[^\]]+)?\]\]")


def parse_frontmatter(path: Path) -> Dict[str, object]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return {}
    parts = re.split(r"^---\s*$", text, maxsplit=2, flags=re.MULTILINE)
    if len(parts) < 3:
        return {}

    result: Dict[str, object] = {}
    for line in parts[1].splitlines():
        if not line or line[0].isspace() or line.lstrip().startswith("#"):
            continue
        match = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):\s*(.*?)\s*$", line)
        if not match:
            continue
        key, raw = match.groups()
        raw = re.sub(r"\s+#.*$", "", raw).strip()
        if raw in {"true", "false"}:
            value: object = raw == "true"
        elif len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in {'"', "'"}:
            value = raw[1:-1]
        else:
            value = raw
        result[key] = value
    return result


def section(path: Path, heading: str) -> str:
    text = path.read_text(encoding="utf-8")
    match = re.search(
        rf"^## {re.escape(heading)}\s*$\n(.*?)(?=^## |\Z)",
        text,
        flags=re.MULTILINE | re.DOTALL,
    )
    return match.group(1).strip() if match else ""


def tracked_files(root: Path) -> Set[str]:
    result = subprocess.run(
        ["git", "ls-files"], cwd=root, check=True, text=True, capture_output=True
    )
    return {line for line in result.stdout.splitlines() if line}


def untracked_governed_files(root: Path) -> List[str]:
    result = subprocess.run(
        [
            "git",
            "status",
            "--porcelain=v1",
            "--untracked-files=all",
            "--",
            "skills",
            "prompts",
            "registry",
        ],
        cwd=root,
        check=True,
        text=True,
        capture_output=True,
    )
    return [line[3:] for line in result.stdout.splitlines() if line.startswith("?? ")]


def package_dirs(root: Path, area: str) -> Iterable[Path]:
    base = root / area
    return sorted(path for path in base.iterdir() if path.is_dir()) if base.exists() else []


def validate_packages(root: Path, tracked: Set[str]) -> List[str]:
    errors: List[str] = []

    for package in package_dirs(root, "skills"):
        meta_path = package / "META.md"
        notes_path = package / "NOTES.md"
        skill_path = package / "SKILL.md"
        rel = package.relative_to(root)

        for required in (meta_path, notes_path):
            if not required.is_file():
                errors.append(f"{rel}: missing {required.name}")
        if not meta_path.is_file():
            continue

        meta = parse_frontmatter(meta_path)
        missing = sorted(SKILL_FIELDS - meta.keys())
        if missing:
            errors.append(f"{meta_path.relative_to(root)}: missing fields {', '.join(missing)}")
        if meta.get("slug") != package.name:
            errors.append(
                f"{meta_path.relative_to(root)}: slug {meta.get('slug')!r} != folder {package.name!r}"
            )
        if meta.get("type") != "skill":
            errors.append(f"{meta_path.relative_to(root)}: type must be 'skill'")
        if meta.get("status") not in {"active", "archived"}:
            errors.append(f"{meta_path.relative_to(root)}: invalid status {meta.get('status')!r}")
        if not isinstance(meta.get("installed"), bool):
            errors.append(f"{meta_path.relative_to(root)}: installed must be true or false")

        is_hub = meta.get("family_role") == "hub" and meta.get("installed") is False
        if not skill_path.is_file() and not is_hub:
            errors.append(f"{rel}: missing SKILL.md and not a documented family hub")

        if notes_path.is_file() and meta.get("status") == "active":
            notes_meta = parse_frontmatter(notes_path)
            if notes_meta.get("status") != "active":
                errors.append(
                    f"{notes_path.relative_to(root)}: active package NOTES status is {notes_meta.get('status')!r}"
                )
            recommendation = section(notes_path, "Recommendation")
            if re.search(r"保留\s*pending|需人工複審|\breject(?:ed)?\b", recommendation, re.I):
                errors.append(
                    f"{notes_path.relative_to(root)}: active package has a pending/reject recommendation"
                )

        for required in (meta_path, notes_path, skill_path):
            if required.is_file() and str(required.relative_to(root)) not in tracked:
                errors.append(f"{required.relative_to(root)}: required file is not tracked by Git")

    for package in package_dirs(root, "prompts"):
        meta_path = package / "META.md"
        notes_path = package / "NOTES.md"
        prompt_path = package / "PROMPT.md"
        rel = package.relative_to(root)

        for required in (meta_path, notes_path, prompt_path):
            if not required.is_file():
                errors.append(f"{rel}: missing {required.name}")
        if not meta_path.is_file():
            continue

        meta = parse_frontmatter(meta_path)
        missing = sorted(PROMPT_FIELDS - meta.keys())
        if missing:
            errors.append(f"{meta_path.relative_to(root)}: missing fields {', '.join(missing)}")
        if meta.get("slug") != package.name:
            errors.append(
                f"{meta_path.relative_to(root)}: slug {meta.get('slug')!r} != folder {package.name!r}"
            )
        if meta.get("type") != "prompt":
            errors.append(f"{meta_path.relative_to(root)}: type must be 'prompt'")
        if meta.get("status") not in {"active", "archived"}:
            errors.append(f"{meta_path.relative_to(root)}: invalid status {meta.get('status')!r}")

        for required in (meta_path, notes_path, prompt_path):
            if required.is_file() and str(required.relative_to(root)) not in tracked:
                errors.append(f"{required.relative_to(root)}: required file is not tracked by Git")

    for path in untracked_governed_files(root):
        errors.append(f"{path}: untracked file in a governed area")

    return errors


def validate_wiki_links(root: Path) -> List[str]:
    errors: List[str] = []
    markdown = list(root.rglob("*.md"))
    by_basename: Dict[str, List[Path]] = {}
    for path in markdown:
        by_basename.setdefault(path.stem, []).append(path)

    governed = list((root / "registry").glob("*.md"))
    governed += list((root / "skills").glob("*/META.md"))
    governed += list((root / "skills").glob("*/NOTES.md"))
    governed += list((root / "prompts").glob("*/META.md"))
    governed += list((root / "prompts").glob("*/NOTES.md"))

    for source in governed:
        for target in WIKI_LINK_RE.findall(source.read_text(encoding="utf-8")):
            target = target.strip()
            if "/" in target:
                direct = root / target
                resolved = direct.is_file() or (root / f"{target}.md").is_file()
            else:
                resolved = target in by_basename
            if not resolved:
                errors.append(f"{source.relative_to(root)}: unresolved wiki link [[{target}]]")
    return errors


def validate_registry_contract(root: Path) -> List[str]:
    path = root / "registry" / "index.md"
    if not path.is_file():
        return ["registry/index.md: missing"]
    text = path.read_text(encoding="utf-8")
    required_fragments = (
        "installed = true",
        "installed = false",
        "family_role",
        "last_tested",
        "SORT name ASC",
    )
    return [
        f"registry/index.md: missing governance query fragment {fragment!r}"
        for fragment in required_fragments
        if fragment not in text
    ]


def find_root(explicit: Optional[str]) -> Path:
    if explicit:
        return Path(explicit).expanduser().resolve()
    return Path(__file__).resolve().parent.parent


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", help="KB project root; defaults to the directory containing scripts/")
    args = parser.parse_args()
    root = find_root(args.root)

    try:
        tracked = tracked_files(root)
        errors = validate_packages(root, tracked)
        errors += validate_wiki_links(root)
        errors += validate_registry_contract(root)
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f"KB lint could not run: {exc}", file=sys.stderr)
        return 2

    if errors:
        print(f"KB lint failed with {len(errors)} issue(s):")
        for error in errors:
            print(f"ERROR {error}")
        return 1

    skill_count = len(list(package_dirs(root, "skills")))
    prompt_count = len(list(package_dirs(root, "prompts")))
    print(f"KB lint passed: {skill_count} skills, {prompt_count} prompts, registry links valid.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
