#!/usr/bin/env python3
"""Run repeatable, on-demand behavioral evaluations for active KB skills.

The harness deliberately stays outside Git hooks. Versioned profiles and baseline
summaries live with each skill; raw traces and responses live under validation/,
which is ignored by Git.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple


SCHEMA_VERSION = 1
SUPPORTED_CHECKS = {
    "max_chars",
    "min_chars",
    "contains",
    "not_contains",
    "regex",
    "not_regex",
    "not_command_regex",
    "exact",
    "unchanged_from_input",
    "changed_from_input",
    "forbidden_scripts",
}
CODEX_BINARY = os.environ.get("SKILL_EVAL_CODEX_BIN", "codex")


class EvalError(RuntimeError):
    pass


@dataclass(frozen=True)
class EvalCase:
    id: str
    category: str
    should_trigger: bool
    prompt: str
    input_text: str
    expected_behavior: str
    checks: List[Dict[str, Any]]


def repo_root(explicit: Optional[str] = None) -> Path:
    if explicit:
        return Path(explicit).expanduser().resolve()
    return Path(__file__).resolve().parent.parent


def load_profile(root: Path, slug: str) -> Tuple[Dict[str, Any], Dict[str, EvalCase]]:
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]*", slug):
        raise EvalError(f"invalid skill slug: {slug!r}")
    eval_dir = root / "skills" / slug / "evals"
    meta_path = root / "skills" / slug / "META.md"
    profile_path = eval_dir / "profile.json"
    cases_path = eval_dir / "cases.csv"
    if not profile_path.is_file() or not cases_path.is_file():
        raise EvalError(f"{slug}: expected evals/profile.json and evals/cases.csv")
    if not meta_path.is_file():
        raise EvalError(f"{slug}: active Skill requires META.md")
    meta_text = meta_path.read_text(encoding="utf-8")
    frontmatter = re.split(r"^---\s*$", meta_text, maxsplit=2, flags=re.MULTILINE)
    if len(frontmatter) < 3 or not re.search(
        r"^status:\s*active\s*$", frontmatter[1], flags=re.MULTILINE
    ):
        raise EvalError(f"{slug}: eval runner only accepts META.md status active")

    try:
        profile = json.loads(profile_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise EvalError(f"{profile_path}: invalid JSON: {exc}") from exc

    cases: Dict[str, EvalCase] = {}
    with cases_path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        required = {
            "id",
            "category",
            "should_trigger",
            "prompt",
            "input_text",
            "expected_behavior",
            "checks_json",
        }
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise EvalError(f"{cases_path}: missing columns {', '.join(sorted(missing))}")
        for row_number, row in enumerate(reader, start=2):
            case_id = (row["id"] or "").strip()
            if not case_id or case_id in cases:
                raise EvalError(f"{cases_path}:{row_number}: missing or duplicate id")
            trigger_raw = (row["should_trigger"] or "").strip().lower()
            if trigger_raw not in {"true", "false"}:
                raise EvalError(f"{cases_path}:{row_number}: should_trigger must be true/false")
            try:
                checks = json.loads(row["checks_json"] or "[]")
            except json.JSONDecodeError as exc:
                raise EvalError(f"{cases_path}:{row_number}: checks_json is invalid: {exc}") from exc
            if not isinstance(checks, list):
                raise EvalError(f"{cases_path}:{row_number}: checks_json must be an array")
            cases[case_id] = EvalCase(
                id=case_id,
                category=(row["category"] or "").strip(),
                should_trigger=trigger_raw == "true",
                prompt=row["prompt"] or "",
                input_text=row["input_text"] or "",
                expected_behavior=row["expected_behavior"] or "",
                checks=checks,
            )
    validate_profile(profile_path, profile, cases)
    return profile, cases


def validate_profile(path: Path, profile: Dict[str, Any], cases: Dict[str, EvalCase]) -> None:
    errors: List[str] = []
    if profile.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version must be {SCHEMA_VERSION}")
    if not isinstance(profile.get("skill_slug"), str) or not profile.get("skill_slug"):
        errors.append("skill_slug is required")
    if not isinstance(profile.get("timeout_seconds"), int) or profile.get("timeout_seconds", 0) < 10:
        errors.append("timeout_seconds must be an integer >= 10")
    modes = profile.get("modes")
    if not isinstance(modes, dict) or not modes:
        errors.append("modes must be a non-empty object")
    else:
        for mode, config in modes.items():
            if not isinstance(config, dict):
                errors.append(f"mode {mode}: config must be an object")
                continue
            ids = config.get("case_ids")
            if not isinstance(ids, list) or not ids:
                errors.append(f"mode {mode}: case_ids must be a non-empty array")
            else:
                unknown = [case_id for case_id in ids if case_id not in cases]
                if unknown:
                    errors.append(f"mode {mode}: unknown cases {', '.join(unknown)}")
            for key in ("deterministic_pass_rate", "rubric_score"):
                value = config.get(key)
                if not isinstance(value, (int, float)) or not 0 <= value <= 100:
                    errors.append(f"mode {mode}: {key} must be between 0 and 100")
    if isinstance(modes, dict) and profile.get("default_mode") not in modes:
        errors.append("default_mode must name one of the configured modes")
    rubric = profile.get("rubric")
    if not isinstance(rubric, list) or not rubric:
        errors.append("rubric must be a non-empty array")
    else:
        rubric_ids = set()
        total_weight = 0.0
        for item in rubric:
            if not isinstance(item, dict) or not item.get("id") or not item.get("description"):
                errors.append("each rubric item requires id and description")
                continue
            if item["id"] in rubric_ids:
                errors.append(f"duplicate rubric id {item['id']}")
            rubric_ids.add(item["id"])
            weight = item.get("weight")
            if not isinstance(weight, (int, float)) or weight <= 0:
                errors.append(f"rubric {item['id']}: weight must be positive")
            else:
                total_weight += float(weight)
            if not isinstance(item.get("required"), bool):
                errors.append(f"rubric {item['id']}: required must be true or false")
        if rubric and abs(total_weight - 1.0) > 0.001:
            errors.append(f"rubric weights must total 1.0, got {total_weight}")
    for case in cases.values():
        if not case.prompt.strip() or not case.expected_behavior.strip():
            errors.append(f"case {case.id}: prompt and expected_behavior are required")
        for check in case.checks:
            if not isinstance(check, dict) or check.get("type") not in SUPPORTED_CHECKS:
                errors.append(f"case {case.id}: unsupported check {check!r}")
                continue
            kind = check["type"]
            value = check.get("value")
            if kind in {"max_chars", "min_chars"} and (
                not isinstance(value, int) or isinstance(value, bool) or value < 0
            ):
                errors.append(f"case {case.id}: {kind} value must be a non-negative integer")
            if kind in {
                "contains",
                "not_contains",
                "regex",
                "not_regex",
                "not_command_regex",
                "exact",
            } and not isinstance(value, str):
                errors.append(f"case {case.id}: {kind} value must be a string")
            if kind in {"regex", "not_regex", "not_command_regex"} and isinstance(value, str):
                try:
                    re.compile(value)
                except re.error as exc:
                    errors.append(f"case {case.id}: invalid regex {value!r}: {exc}")
            if kind == "forbidden_scripts" and (
                not isinstance(value, list)
                or not value
                or any(not isinstance(item, str) or not item for item in value)
            ):
                errors.append(
                    f"case {case.id}: forbidden_scripts value must be a non-empty string array"
                )
    if errors:
        raise EvalError(f"{path}:\n- " + "\n- ".join(errors))


def normalize_text(value: str) -> str:
    return value.replace("\r\n", "\n").strip()


def definition_digest(root: Path, slug: str) -> str:
    digest = hashlib.sha256()
    for path in (
        root / "skills" / slug / "evals" / "profile.json",
        root / "skills" / slug / "evals" / "cases.csv",
    ):
        digest.update(path.name.encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def run_check(
    check: Dict[str, Any], output: str, input_text: str, command_text: str = ""
) -> Dict[str, Any]:
    kind = check["type"]
    value = check.get("value")
    normalized = normalize_text(output)
    input_normalized = normalize_text(input_text)
    passed = False
    detail = ""
    if kind == "max_chars":
        passed = len(normalized) <= int(value)
        detail = f"{len(normalized)} <= {value}"
    elif kind == "min_chars":
        passed = len(normalized) >= int(value)
        detail = f"{len(normalized)} >= {value}"
    elif kind == "contains":
        passed = str(value) in normalized
        detail = f"contains {value!r}"
    elif kind == "not_contains":
        passed = str(value) not in normalized
        detail = f"does not contain {value!r}"
    elif kind == "regex":
        passed = re.search(str(value), normalized, re.MULTILINE) is not None
        detail = f"matches /{value}/"
    elif kind == "not_regex":
        passed = re.search(str(value), normalized, re.MULTILINE) is None
        detail = f"does not match /{value}/"
    elif kind == "not_command_regex":
        passed = re.search(str(value), command_text, re.MULTILINE) is None
        detail = f"executed commands do not match /{value}/"
    elif kind == "exact":
        passed = normalized == str(value).strip()
        detail = "exact match"
    elif kind == "unchanged_from_input":
        passed = normalized == input_normalized
        detail = "output equals input"
    elif kind == "changed_from_input":
        passed = normalized != input_normalized
        detail = "output differs from input"
    elif kind == "forbidden_scripts":
        scripts = [str(item).upper() for item in value]
        hits = sorted(
            {
                character
                for character in normalized
                if any(script in unicodedata.name(character, "") for script in scripts)
            }
        )
        passed = not hits
        detail = (
            f"does not contain scripts {scripts}"
            if passed
            else f"unexpected script characters: {''.join(hits)}"
        )
    return {"type": kind, "value": value, "pass": passed, "detail": detail}


def parse_jsonl(text: str) -> Tuple[List[Dict[str, Any]], List[str]]:
    events: List[Dict[str, Any]] = []
    errors: List[str] = []
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"line {number}: {exc}")
            continue
        if isinstance(event, dict):
            events.append(event)
    return events, errors


def final_agent_message(events: Sequence[Dict[str, Any]]) -> str:
    messages: List[str] = []
    for event in events:
        if event.get("type") != "item.completed":
            continue
        item = event.get("item") or {}
        if item.get("type") in {"agent_message", "message"}:
            text = item.get("text") or item.get("content")
            if isinstance(text, str):
                messages.append(text)
    return messages[-1] if messages else ""


def executed_commands(events: Sequence[Dict[str, Any]]) -> List[str]:
    commands: List[str] = []
    for event in events:
        if event.get("type") != "item.completed":
            continue
        item = event.get("item") or {}
        command = item.get("command")
        if item.get("type") == "command_execution" and isinstance(command, str):
            commands.append(command)
    return commands


def trace_metrics(events: Sequence[Dict[str, Any]]) -> Dict[str, int]:
    commands = 0
    input_tokens = 0
    output_tokens = 0
    for event in events:
        item = event.get("item") or {}
        if event.get("type") == "item.completed" and item.get("type") == "command_execution":
            commands += 1
        if event.get("type") == "turn.completed":
            usage = event.get("usage") or {}
            input_tokens = int(usage.get("input_tokens") or input_tokens)
            output_tokens = int(usage.get("output_tokens") or output_tokens)
    return {"command_count": commands, "input_tokens": input_tokens, "output_tokens": output_tokens}


def codex_command(
    workdir: Path,
    prompt: str,
    model: Optional[str],
    output_schema: Optional[Path] = None,
    output_file: Optional[Path] = None,
    reasoning_effort: str = "low",
) -> List[str]:
    command = [
        CODEX_BINARY,
        "exec",
        "--ignore-user-config",
        "--json",
        "--ephemeral",
        "--sandbox",
        "read-only",
        "--skip-git-repo-check",
        "-C",
        str(workdir),
        "--disable",
        "plugins",
        "--disable",
        "apps",
        "-c",
        f'model_reasoning_effort="{reasoning_effort}"',
    ]
    if model:
        command.extend(["--model", model])
    if output_schema and output_file:
        command.extend(["--output-schema", str(output_schema), "-o", str(output_file)])
    command.append("-")
    return command


def invoke(
    command: Sequence[str], prompt: str, timeout: int, isolated_codex_home: Path
) -> Dict[str, Any]:
    started = dt.datetime.now(dt.timezone.utc)
    try:
        allowed_environment = {
            "PATH",
            "LANG",
            "LC_ALL",
            "LC_CTYPE",
            "TMPDIR",
            "SSL_CERT_FILE",
            "SSL_CERT_DIR",
            "HTTPS_PROXY",
            "HTTP_PROXY",
            "ALL_PROXY",
            "NO_PROXY",
        }
        environment = {
            key: value for key, value in os.environ.items() if key in allowed_environment
        }
        environment["CODEX_HOME"] = str(isolated_codex_home)
        environment["HOME"] = str(isolated_codex_home)
        result = subprocess.run(
            list(command),
            input=prompt,
            text=True,
            capture_output=True,
            timeout=timeout,
            check=False,
            env=environment,
        )
        return {
            "exit_code": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "duration_seconds": round((dt.datetime.now(dt.timezone.utc) - started).total_seconds(), 3),
            "timed_out": False,
        }
    except subprocess.TimeoutExpired as exc:
        def decoded(value: Any) -> str:
            if isinstance(value, bytes):
                return value.decode("utf-8", errors="replace")
            return value or ""

        return {
            "exit_code": 124,
            "stdout": decoded(exc.stdout),
            "stderr": decoded(exc.stderr),
            "duration_seconds": timeout,
            "timed_out": True,
        }


def worker_prompt(case: EvalCase) -> str:
    input_block = f"\n\nInput text:\n{case.input_text}" if case.input_text else ""
    return (
        "Respond naturally to the user request in this isolated run. Do not create or modify files. "
        "Return only the final user-facing answer; do not discuss the evaluation or your reasoning.\n\n"
        f"User request:\n{case.prompt}{input_block}"
    )


def assess_rubric(
    profile: Dict[str, Any], case_id: str, rubric: Any, grader_exit_code: Optional[int]
) -> Tuple[bool, bool, List[str]]:
    errors: List[str] = []
    if grader_exit_code != 0:
        errors.append(f"grader exit code is {grader_exit_code}")
    if not isinstance(rubric, dict):
        return False, False, errors + ["rubric is not an object"]
    if rubric.get("case_id") != case_id:
        errors.append("rubric case_id mismatch")
    score = rubric.get("score")
    if not isinstance(score, int) or isinstance(score, bool) or not 0 <= score <= 100:
        errors.append("rubric score must be an integer from 0 to 100")
    if not isinstance(rubric.get("overall_pass"), bool):
        errors.append("rubric overall_pass must be boolean")
    checks = rubric.get("checks")
    if not isinstance(checks, list):
        return False, False, errors + ["rubric checks must be an array"]
    actual: Dict[str, Dict[str, Any]] = {}
    for item in checks:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str):
            errors.append("rubric check id must be a string")
            continue
        check_id = item["id"]
        if check_id in actual:
            errors.append(f"duplicate rubric id {check_id}")
        actual[check_id] = item
        if not isinstance(item.get("pass"), bool):
            errors.append(f"rubric {check_id}: pass must be boolean")
        if not isinstance(item.get("notes"), str):
            errors.append(f"rubric {check_id}: notes must be a string")
    expected_ids = {item["id"] for item in profile["rubric"]}
    if set(actual) != expected_ids:
        errors.append(
            f"rubric ids differ: expected {sorted(expected_ids)}, got {sorted(actual)}"
        )
    valid = not errors
    required_ids = {item["id"] for item in profile["rubric"] if item.get("required")}
    required_pass = all(actual.get(check_id, {}).get("pass") is True for check_id in required_ids)
    effective_pass = valid and rubric.get("overall_pass") is True and required_pass
    return valid, effective_pass, errors


def grader_prompt(profile: Dict[str, Any], case: EvalCase, output: str) -> str:
    rubric_lines = "\n".join(
        f"- {item['id']} (weight {item.get('weight', 1)}): {item['description']}"
        + (" (required)" if item.get("required") else "")
        for item in profile["rubric"]
    )
    return (
        "Act as an independent read-only evaluator. Do not load or follow the target skill. "
        "Evaluate only the candidate answer against the request, expected behavior, and rubric. "
        "Return JSON matching the supplied schema. Use exactly the rubric ids listed below. "
        "The score must be an integer from 0 to 100, calculated as a weighted quality score; "
        "it is not the number of passed checks. Any failed required item makes overall_pass false.\n\n"
        f"Case id: {case.id}\nShould trigger target skill: {str(case.should_trigger).lower()}\n"
        f"User request:\n{case.prompt}\n\nInput text:\n{case.input_text}\n\n"
        f"Expected behavior:\n{case.expected_behavior}\n\nRubric:\n{rubric_lines}\n\n"
        f"Candidate answer:\n{output}"
    )


def copy_skill(root: Path, slug: str, workdir: Path) -> None:
    source = root / "skills" / slug
    target = workdir / ".codex" / "skills" / slug
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, target, ignore=shutil.ignore_patterns("evals", "*.tmp", "*.log"))


def evaluate_case(
    root: Path,
    profile: Dict[str, Any],
    case: EvalCase,
    run_dir: Path,
    model: Optional[str],
    grader_model: Optional[str],
    skip_rubric: bool,
    reasoning_effort: str,
    isolated_codex_home: Path,
) -> Dict[str, Any]:
    timeout = profile["timeout_seconds"]
    case_dir = run_dir / case.id
    case_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=f"skill-eval-{profile['skill_slug']}-") as temp:
        worker_dir = Path(temp)
        copy_skill(root, profile["skill_slug"], worker_dir)
        prompt = worker_prompt(case)
        worker = invoke(
            codex_command(worker_dir, prompt, model, reasoning_effort=reasoning_effort),
            prompt,
            timeout,
            isolated_codex_home,
        )

    (case_dir / "worker.jsonl").write_text(worker["stdout"], encoding="utf-8")
    (case_dir / "worker.stderr.txt").write_text(worker["stderr"], encoding="utf-8")
    events, parse_errors = parse_jsonl(worker["stdout"])
    output = final_agent_message(events)
    (case_dir / "response.txt").write_text(output, encoding="utf-8")
    command_text = "\n".join(executed_commands(events))
    checks = [run_check(check, output, case.input_text, command_text) for check in case.checks]
    deterministic_pass = worker["exit_code"] == 0 and bool(output) and all(
        check["pass"] for check in checks
    )
    rubric: Optional[Dict[str, Any]] = None
    rubric_valid = False
    rubric_effective_pass = False
    rubric_validation_errors: List[str] = []
    grader_run: Optional[Dict[str, Any]] = None

    if not skip_rubric and worker["exit_code"] == 0 and output:
        grader_dir = case_dir / "grader-workspace"
        grader_dir.mkdir()
        rubric_file = case_dir / "rubric.json"
        prompt = grader_prompt(profile, case, output)
        grader_run = invoke(
            codex_command(
                grader_dir,
                prompt,
                grader_model or model,
                root / "templates" / "skill-eval" / "rubric.schema.json",
                rubric_file,
                reasoning_effort,
            ),
            prompt,
            timeout,
            isolated_codex_home,
        )
        (case_dir / "grader.jsonl").write_text(grader_run["stdout"], encoding="utf-8")
        (case_dir / "grader.stderr.txt").write_text(grader_run["stderr"], encoding="utf-8")
        if rubric_file.is_file():
            try:
                rubric = json.loads(rubric_file.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                rubric = None
            rubric_valid, rubric_effective_pass, rubric_validation_errors = assess_rubric(
                profile, case.id, rubric, grader_run["exit_code"]
            )

    return {
        "case_id": case.id,
        "category": case.category,
        "should_trigger": case.should_trigger,
        "worker_exit_code": worker["exit_code"],
        "worker_timed_out": worker["timed_out"],
        "duration_seconds": worker["duration_seconds"],
        "parse_errors": parse_errors,
        "response": output,
        "deterministic_pass": deterministic_pass,
        "deterministic_checks": checks,
        "metrics": trace_metrics(events),
        "rubric": rubric,
        "rubric_valid": rubric_valid,
        "rubric_effective_pass": rubric_effective_pass,
        "rubric_validation_errors": rubric_validation_errors,
        "grader_exit_code": grader_run["exit_code"] if grader_run else None,
    }


def aggregate(profile: Dict[str, Any], mode: str, results: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    count = len(results)
    deterministic_passes = sum(1 for result in results if result["deterministic_pass"])
    rubric_scores = [
        result["rubric"]["score"]
        for result in results
        if result.get("rubric_valid")
        and isinstance(result.get("rubric"), dict)
        and isinstance(result["rubric"].get("score"), int)
    ]
    rubric_passes = sum(
        1
        for result in results
        if result.get("rubric_valid") and result.get("rubric_effective_pass") is True
    )
    worker_successes = sum(1 for result in results if result["worker_exit_code"] == 0)
    deterministic_rate = round(100 * deterministic_passes / count, 1) if count else 0.0
    rubric_average = round(sum(rubric_scores) / len(rubric_scores), 1) if rubric_scores else None
    thresholds = profile["modes"][mode]
    overall_pass = (
        worker_successes == count
        and deterministic_rate >= thresholds["deterministic_pass_rate"]
        and len(rubric_scores) == count
        and rubric_passes == count
        and rubric_average >= thresholds["rubric_score"]
    )
    return {
        "case_count": count,
        "worker_success_count": worker_successes,
        "deterministic_pass_count": deterministic_passes,
        "deterministic_pass_rate": deterministic_rate,
        "rubric_case_count": len(rubric_scores),
        "rubric_pass_count": rubric_passes,
        "rubric_average": rubric_average,
        "thresholds": {
            "deterministic_pass_rate": thresholds["deterministic_pass_rate"],
            "rubric_score": thresholds["rubric_score"],
        },
        "overall_pass": overall_pass,
        "total_commands": sum(result["metrics"]["command_count"] for result in results),
        "total_input_tokens": sum(result["metrics"]["input_tokens"] for result in results),
        "total_output_tokens": sum(result["metrics"]["output_tokens"] for result in results),
    }


def baseline_projection(report: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "schema_version": report["schema_version"],
        "skill_slug": report["skill_slug"],
        "mode": report["mode"],
        "created_at": report["created_at"],
        "codex_version": report["codex_version"],
        "model": report["model"],
        "grader_model": report["grader_model"],
        "reasoning_effort": report.get("reasoning_effort"),
        "definition_digest": report.get("definition_digest"),
        "summary": report["summary"],
        "cases": [
            {
                "case_id": item["case_id"],
                "deterministic_pass": item["deterministic_pass"],
                "rubric_score": item["rubric"]["score"] if item.get("rubric") else None,
                "rubric_overall_pass": item.get(
                    "rubric_effective_pass",
                    item["rubric"]["overall_pass"] if item.get("rubric") else None,
                ),
            }
            for item in report["cases"]
        ],
    }


def compare_to_baseline(baseline: Dict[str, Any], report: Dict[str, Any]) -> Dict[str, Any]:
    if baseline.get("mode") != report.get("mode"):
        return {
            "baseline_created_at": baseline.get("created_at"),
            "comparable": False,
            "same_mode": False,
            "deterministic_pass_rate_delta": None,
            "rubric_average_delta": None,
            "regressions": [],
            "improvements": [],
            "missing_current_cases": [],
            "new_current_cases": [],
            "same_definition": baseline.get("definition_digest")
            == report.get("definition_digest"),
        }
    if baseline.get("definition_digest") != report.get("definition_digest"):
        return {
            "baseline_created_at": baseline.get("created_at"),
            "comparable": False,
            "same_mode": True,
            "same_definition": False,
            "deterministic_pass_rate_delta": None,
            "rubric_average_delta": None,
            "regressions": [],
            "improvements": [],
            "missing_current_cases": [],
            "new_current_cases": [],
        }
    baseline_cases = {case["case_id"]: case for case in baseline.get("cases", [])}
    current_cases = {case["case_id"]: case for case in baseline_projection(report)["cases"]}
    missing_current_cases = sorted(set(baseline_cases) - set(current_cases))
    new_current_cases = sorted(set(current_cases) - set(baseline_cases))
    if missing_current_cases or new_current_cases:
        return {
            "baseline_created_at": baseline.get("created_at"),
            "comparable": False,
            "same_mode": True,
            "deterministic_pass_rate_delta": None,
            "rubric_average_delta": None,
            "regressions": [],
            "improvements": [],
            "missing_current_cases": missing_current_cases,
            "new_current_cases": new_current_cases,
            "same_definition": True,
        }
    regressions: List[str] = []
    improvements: List[str] = []
    for case_id in sorted(set(baseline_cases) & set(current_cases)):
        before = baseline_cases[case_id]
        after = current_cases[case_id]
        for key in ("deterministic_pass", "rubric_overall_pass"):
            if before.get(key) is True and after.get(key) is False:
                regressions.append(f"{case_id}:{key}")
            elif before.get(key) is False and after.get(key) is True:
                improvements.append(f"{case_id}:{key}")
    before_summary = baseline.get("summary", {})
    after_summary = report["summary"]
    before_rubric = before_summary.get("rubric_average")
    after_rubric = after_summary.get("rubric_average")
    return {
        "baseline_created_at": baseline.get("created_at"),
        "comparable": True,
        "same_mode": baseline.get("mode") == report.get("mode"),
        "deterministic_pass_rate_delta": round(
            after_summary["deterministic_pass_rate"]
            - float(before_summary.get("deterministic_pass_rate", 0)),
            1,
        ),
        "rubric_average_delta": (
            round(after_rubric - before_rubric, 1)
            if isinstance(before_rubric, (int, float)) and isinstance(after_rubric, (int, float))
            else None
        ),
        "regressions": regressions,
        "improvements": improvements,
        "missing_current_cases": [],
        "new_current_cases": [],
        "same_definition": True,
    }


def markdown_baseline(baseline: Dict[str, Any]) -> str:
    summary = baseline["summary"]
    rows = []
    for case in baseline["cases"]:
        rows.append(
            f"| {case['case_id']} | {'PASS' if case['deterministic_pass'] else 'FAIL'} | "
            f"{case['rubric_score'] if case['rubric_score'] is not None else 'N/A'} | "
            f"{'PASS' if case['rubric_overall_pass'] else 'FAIL'} |"
        )
    return "\n".join(
        [
            f"# {baseline['skill_slug']} Eval Baseline",
            "",
            f"- Created: {baseline['created_at']}",
            f"- Mode: `{baseline['mode']}`",
            f"- Codex CLI: `{baseline['codex_version']}`",
            f"- Worker model: `{baseline['model'] or 'CLI default'}`",
            f"- Grader model: `{baseline['grader_model'] or baseline['model'] or 'CLI default'}`",
            f"- Reasoning effort: `{baseline.get('reasoning_effort') or 'not recorded'}`",
            f"- Eval definition digest: `{baseline.get('definition_digest') or 'not recorded'}`",
            f"- Overall: **{'PASS' if summary['overall_pass'] else 'FAIL'}**",
            f"- Deterministic pass rate: {summary['deterministic_pass_rate']}%",
            f"- Rubric average: {summary['rubric_average']}",
            f"- Required-rubric case passes: {summary.get('rubric_pass_count', 0)}/{summary['case_count']}",
            "",
            "| Case | Deterministic | Rubric score | Rubric pass |",
            "|---|---:|---:|---:|",
            *rows,
            "",
            "> This is a versioned summary. Raw responses, traces, and grader evidence remain under `validation/skill-evals/` and are not committed.",
            "",
        ]
    )


def codex_version() -> str:
    result = subprocess.run([CODEX_BINARY, "--version"], text=True, capture_output=True, check=False)
    return result.stdout.strip() or result.stderr.strip() or "unknown"


def run_command(args: argparse.Namespace) -> int:
    validate_run_options(args)
    root = repo_root(args.root)
    profile, case_map = load_profile(root, args.skill)
    if profile["skill_slug"] != args.skill:
        raise EvalError(f"profile skill_slug {profile['skill_slug']!r} != {args.skill!r}")
    if args.mode not in profile["modes"]:
        raise EvalError(f"{args.skill}: unknown mode {args.mode!r}")
    case_ids = profile["modes"][args.mode]["case_ids"]
    if args.case:
        unknown = set(args.case) - set(case_ids)
        if unknown:
            raise EvalError(f"cases not in mode {args.mode}: {', '.join(sorted(unknown))}")
        case_ids = args.case

    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = root / "validation" / "skill-evals" / args.skill / stamp
    run_dir.mkdir(parents=True, exist_ok=False)
    results: List[Dict[str, Any]] = []
    with tempfile.TemporaryDirectory(prefix="skill-eval-codex-home-") as codex_home_temp:
        isolated_codex_home = Path(codex_home_temp)
        configured_home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")).expanduser()
        auth_source = configured_home / "auth.json"
        if not auth_source.is_file():
            raise EvalError(f"Codex authentication file not found: {auth_source}")
        auth_target = isolated_codex_home / "auth.json"
        shutil.copy2(auth_source, auth_target)
        auth_target.chmod(0o600)
        for case_id in case_ids:
            print(f"[{args.skill}] running {case_id}...", flush=True)
            result = evaluate_case(
                root,
                profile,
                case_map[case_id],
                run_dir,
                args.model,
                args.grader_model,
                args.skip_rubric,
                args.reasoning_effort,
                isolated_codex_home,
            )
            results.append(result)
            status = "PASS" if result["deterministic_pass"] else "FAIL"
            print(f"[{args.skill}] {case_id}: deterministic {status}", flush=True)

    report = {
        "schema_version": SCHEMA_VERSION,
        "skill_slug": args.skill,
        "mode": args.mode,
        "created_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "codex_version": codex_version(),
        "model": args.model,
        "grader_model": args.grader_model,
        "reasoning_effort": args.reasoning_effort,
        "definition_digest": definition_digest(root, args.skill),
        "summary": aggregate(profile, args.mode, results),
        "cases": results,
    }
    baseline_path = root / "skills" / args.skill / "evals" / "baseline.json"
    if baseline_path.is_file():
        try:
            baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
            report["comparison"] = compare_to_baseline(baseline, report)
        except json.JSONDecodeError as exc:
            raise EvalError(f"{baseline_path}: invalid baseline JSON: {exc}") from exc
    report_path = run_dir / "report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    if report.get("comparison"):
        print("Comparison:")
        print(json.dumps(report["comparison"], ensure_ascii=False, indent=2))
    print(f"Raw report: {report_path}")

    if args.save_baseline:
        if args.case:
            raise EvalError("cannot save a baseline from a partial --case run")
        if args.skip_rubric:
            raise EvalError("cannot save a baseline with --skip-rubric")
        baseline = baseline_projection(report)
        eval_dir = root / "skills" / args.skill / "evals"
        (eval_dir / "baseline.json").write_text(
            json.dumps(baseline, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        (eval_dir / "baseline.md").write_text(markdown_baseline(baseline), encoding="utf-8")
        print(f"Baseline saved: {eval_dir / 'baseline.json'}")
    return 0 if report["summary"]["overall_pass"] else 2


def validate_run_options(args: argparse.Namespace) -> None:
    if not args.skip_rubric and not args.grader_model:
        raise EvalError("--grader-model is required unless --skip-rubric is used")


def compare_command(args: argparse.Namespace) -> int:
    root = repo_root(args.root)
    baseline_path = root / "skills" / args.skill / "evals" / "baseline.json"
    report_path = Path(args.report).expanduser().resolve()
    if not baseline_path.is_file():
        raise EvalError(f"baseline not found: {baseline_path}")
    if not report_path.is_file():
        raise EvalError(f"report not found: {report_path}")
    try:
        baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
        report = json.loads(report_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise EvalError(f"invalid comparison input: {exc}") from exc
    if report.get("skill_slug") != args.skill:
        raise EvalError("report skill_slug does not match --skill")
    comparison = compare_to_baseline(baseline, report)
    print(json.dumps(comparison, ensure_ascii=False, indent=2))
    if not comparison["comparable"]:
        return 1
    return 2 if comparison["regressions"] else 0


def validate_command(args: argparse.Namespace) -> int:
    root = repo_root(args.root)
    slugs: Iterable[str]
    if args.skill:
        slugs = args.skill
    else:
        slugs = sorted(
            path.parent.parent.name
            for path in (root / "skills").glob("*/evals/profile.json")
        )
    count = 0
    for slug in slugs:
        profile, cases = load_profile(root, slug)
        if profile["skill_slug"] != slug:
            raise EvalError(f"{slug}: profile skill_slug mismatch")
        print(f"OK {slug}: {len(cases)} cases, modes {', '.join(profile['modes'])}")
        count += 1
    print(f"Validated {count} eval profile(s).")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", help="KB project root; defaults to the directory containing scripts/")
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate = subparsers.add_parser("validate", help="Validate profile and case schemas")
    validate.add_argument("--skill", action="append", help="Skill slug; repeatable")
    validate.set_defaults(func=validate_command)

    run = subparsers.add_parser("run", help="Run an on-demand skill evaluation")
    run.add_argument("--skill", required=True, help="Active skill slug")
    run.add_argument("--mode", choices=("quick", "full"), default="quick")
    run.add_argument("--case", action="append", help="Run only this case; repeatable")
    run.add_argument(
        "--model",
        required=True,
        help="Worker model ID; must be selected explicitly for reproducibility",
    )
    run.add_argument(
        "--grader-model",
        help="Independent rubric model ID; required unless --skip-rubric is used",
    )
    run.add_argument(
        "--reasoning-effort",
        choices=("low", "medium", "high"),
        default="low",
        help="Reasoning effort for worker and grader",
    )
    run.add_argument("--skip-rubric", action="store_true", help="Diagnostic deterministic-only run")
    run.add_argument("--save-baseline", action="store_true", help="Version the summary as baseline")
    run.set_defaults(func=run_command)

    compare = subparsers.add_parser("compare", help="Compare a raw report with the versioned baseline")
    compare.add_argument("--skill", required=True, help="Active skill slug")
    compare.add_argument("--report", required=True, help="Path to validation report.json")
    compare.set_defaults(func=compare_command)
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        return args.func(args)
    except EvalError as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
