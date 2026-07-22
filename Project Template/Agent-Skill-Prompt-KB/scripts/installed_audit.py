#!/usr/bin/env python3
"""Compare META.md installed flags with this computer's Codex skill locations."""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path
from typing import Dict, List, Optional, Set

from kb_lint import package_dirs, parse_frontmatter


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def plugin_skills(cache: Path) -> Dict[str, List[Path]]:
    found: Dict[str, List[Path]] = {}
    if not cache.is_dir():
        return found
    for path in cache.rglob("SKILL.md"):
        if path.parent.parent.name != "skills":
            continue
        found.setdefault(path.parent.name, []).append(path)
    return found


def find_root(explicit: Optional[str]) -> Path:
    if explicit:
        return Path(explicit).expanduser().resolve()
    return Path(__file__).resolve().parent.parent


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", help="KB project root; defaults to the directory containing scripts/")
    parser.add_argument("--home", help="Home directory override for deterministic testing")
    parser.add_argument(
        "--strict-content",
        action="store_true",
        help="Treat KB/installed SKILL.md content differences as errors",
    )
    args = parser.parse_args()

    root = find_root(args.root)
    home = Path(args.home).expanduser().resolve() if args.home else Path.home()
    user_skills = home / ".codex" / "skills"
    plugin_cache = home / ".codex" / "plugins" / "cache"
    plugin_map = plugin_skills(plugin_cache)

    errors: List[str] = []
    warnings: List[str] = []
    installed_count = 0
    kb_only_count = 0

    for package in package_dirs(root, "skills"):
        meta_path = package / "META.md"
        if not meta_path.is_file():
            continue
        meta = parse_frontmatter(meta_path)
        declared = meta.get("installed")
        slug = package.name

        direct_evidence: List[Path] = []
        for candidate in (
            user_skills / slug / "SKILL.md",
            root / ".agents" / "skills" / slug / "SKILL.md",
        ):
            if candidate.is_file():
                direct_evidence.append(candidate)
        plugin_evidence = plugin_map.get(slug, [])
        evidence = direct_evidence + plugin_evidence

        if declared is True:
            installed_count += 1
            if not evidence:
                errors.append(f"{slug}: installed=true but no accepted installation evidence exists")
                continue
        elif declared is False:
            kb_only_count += 1
            if evidence:
                locations = ", ".join(str(path) for path in evidence)
                errors.append(f"{slug}: installed=false but found {locations}")
            continue
        else:
            errors.append(f"{slug}: installed must be true or false")
            continue

        kb_entry = package / "SKILL.md"
        if not kb_entry.is_file():
            continue
        kb_hash = sha256(kb_entry)
        # Prefer the explicitly installed user/workspace copy for content drift.
        # Plugin caches may expose a namespaced skill with the same folder slug
        # but a different workflow (for example product-design:image-to-code).
        comparison_evidence = direct_evidence if direct_evidence else plugin_evidence
        different = [path for path in comparison_evidence if sha256(path) != kb_hash]
        if different:
            message = f"{slug}: installed SKILL.md differs from KB copy: " + ", ".join(
                str(path) for path in different
            )
            if args.strict_content:
                errors.append(message)
            else:
                warnings.append(message)

    for warning in warnings:
        print(f"WARNING {warning}")
    if errors:
        print(f"Installed audit failed with {len(errors)} issue(s):")
        for error in errors:
            print(f"ERROR {error}")
        return 1

    print(
        "Installed audit passed: "
        f"{installed_count} installed, {kb_only_count} KB-only"
        + (f", {len(warnings)} content warning(s)." if warnings else ".")
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
