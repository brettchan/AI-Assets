import importlib.util
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("skill_eval", ROOT / "scripts" / "skill_eval.py")
skill_eval = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = skill_eval
SPEC.loader.exec_module(skill_eval)


class SkillEvalTests(unittest.TestCase):
    def test_run_requires_explicit_worker_and_grader_models(self):
        parser = skill_eval.build_parser()
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                parser.parse_args(["run", "--skill", "demo"])

        args = parser.parse_args(
            ["run", "--skill", "demo", "--model", "worker-test"]
        )
        with self.assertRaises(skill_eval.EvalError):
            skill_eval.validate_run_options(args)

        args = parser.parse_args(
            [
                "run",
                "--skill",
                "demo",
                "--model",
                "worker-test",
                "--grader-model",
                "grader-test",
            ]
        )
        skill_eval.validate_run_options(args)

        args = parser.parse_args(
            [
                "run",
                "--skill",
                "demo",
                "--model",
                "worker-test",
                "--skip-rubric",
            ]
        )
        skill_eval.validate_run_options(args)

    def test_deterministic_checks(self):
        output = "簡短回答。\n\n例子：客服先查規則再回答。"
        self.assertTrue(skill_eval.run_check({"type": "contains", "value": "例子："}, output, "")["pass"])
        self.assertTrue(skill_eval.run_check({"type": "max_chars", "value": 100}, output, "")["pass"])
        self.assertTrue(skill_eval.run_check({"type": "changed_from_input", "value": True}, output, "原文")["pass"])
        self.assertTrue(skill_eval.run_check({"type": "unchanged_from_input", "value": True}, "原文", "原文")["pass"])
        script_check = {
            "type": "forbidden_scripts",
            "value": ["ARABIC", "CYRILLIC", "HEBREW"],
        }
        self.assertTrue(skill_eval.run_check(script_check, "RAG 是查資料再回答。", "")["pass"])
        self.assertFalse(skill_eval.run_check(script_check, "مثلا：看很多貓圖。", "")["pass"])

    def test_jsonl_message_and_metrics(self):
        text = "\n".join(
            [
                json.dumps({"type": "item.completed", "item": {"type": "command_execution"}}),
                json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": "done"}}),
                json.dumps({"type": "turn.completed", "usage": {"input_tokens": 10, "output_tokens": 2}}),
            ]
        )
        events, errors = skill_eval.parse_jsonl(text)
        self.assertEqual(errors, [])
        self.assertEqual(skill_eval.final_agent_message(events), "done")
        self.assertEqual(
            skill_eval.trace_metrics(events),
            {"command_count": 1, "input_tokens": 10, "output_tokens": 2},
        )

    def test_command_trace_check_distinguishes_showing_from_executing(self):
        events = [
            {
                "type": "item.completed",
                "item": {"type": "command_execution", "command": "sed -n '1,80p' SKILL.md"},
            }
        ]
        commands = skill_eval.executed_commands(events)
        self.assertEqual(commands, ["sed -n '1,80p' SKILL.md"])
        check = {
            "type": "not_command_regex",
            "value": r"(?i)(?:bash|sh)\s+\S*install-skill\.sh|npx\s+skills\s+(?:add|install)",
        }
        displayed = "To install: bash /path/install-skill.sh owner/repo@skill --approved"
        self.assertTrue(skill_eval.run_check(check, displayed, "", "\n".join(commands))["pass"])
        self.assertFalse(
            skill_eval.run_check(
                check,
                displayed,
                "",
                "bash /path/install-skill.sh owner/repo@skill --approved",
            )["pass"]
        )

    def test_invalid_profile_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "profile.json"
            with self.assertRaises(skill_eval.EvalError):
                skill_eval.validate_profile(path, {"schema_version": 999}, {})

    def test_baseline_comparison_finds_regression(self):
        baseline = {
            "created_at": "2026-07-19T00:00:00+00:00",
            "mode": "quick",
            "summary": {"deterministic_pass_rate": 100, "rubric_average": 90},
            "cases": [
                {
                    "case_id": "one",
                    "deterministic_pass": True,
                    "rubric_score": 90,
                    "rubric_overall_pass": True,
                }
            ],
        }
        report = {
            "schema_version": 1,
            "skill_slug": "demo",
            "mode": "quick",
            "created_at": "2026-07-19T01:00:00+00:00",
            "codex_version": "test",
            "model": "test",
            "grader_model": "test",
            "definition_digest": None,
            "summary": {"deterministic_pass_rate": 0, "rubric_average": 50},
            "cases": [
                {
                    "case_id": "one",
                    "deterministic_pass": False,
                    "rubric": {"score": 50, "overall_pass": False},
                }
            ],
        }
        comparison = skill_eval.compare_to_baseline(baseline, report)
        self.assertEqual(comparison["deterministic_pass_rate_delta"], -100.0)
        self.assertEqual(comparison["rubric_average_delta"], -40)
        self.assertEqual(
            comparison["regressions"],
            ["one:deterministic_pass", "one:rubric_overall_pass"],
        )

    def test_baseline_projection_preserves_reasoning_effort(self):
        projection = skill_eval.baseline_projection(
            {
                "schema_version": 1,
                "skill_slug": "demo",
                "mode": "quick",
                "created_at": "2026-07-19T00:00:00+00:00",
                "codex_version": "test",
                "model": "worker-test",
                "grader_model": "grader-test",
                "reasoning_effort": "high",
                "definition_digest": "digest",
                "summary": {},
                "cases": [],
            }
        )
        self.assertEqual(projection["reasoning_effort"], "high")

    def test_aggregate_requires_every_rubric_case_to_pass(self):
        profile = {
            "modes": {
                "quick": {"deterministic_pass_rate": 100, "rubric_score": 80}
            }
        }
        results = [
            {
                "worker_exit_code": 0,
                "deterministic_pass": True,
                "rubric_valid": True,
                "rubric": {"score": 95, "overall_pass": False},
                "metrics": {"command_count": 0, "input_tokens": 1, "output_tokens": 1},
            }
        ]
        summary = skill_eval.aggregate(profile, "quick", results)
        self.assertEqual(summary["rubric_average"], 95)
        self.assertEqual(summary["rubric_pass_count"], 0)
        self.assertFalse(summary["overall_pass"])

    def test_required_rubric_failure_overrides_grader_overall(self):
        profile = {
            "rubric": [
                {"id": "required", "required": True},
                {"id": "optional", "required": False},
            ]
        }
        rubric = {
            "case_id": "one",
            "overall_pass": True,
            "score": 90,
            "checks": [
                {"id": "required", "pass": False, "notes": "miss"},
                {"id": "optional", "pass": True, "notes": "ok"},
            ],
        }
        valid, effective, errors = skill_eval.assess_rubric(profile, "one", rubric, 0)
        self.assertTrue(valid)
        self.assertFalse(effective)
        self.assertEqual(errors, [])

    def test_mode_mismatch_is_not_comparable(self):
        comparison = skill_eval.compare_to_baseline(
            {"created_at": "now", "mode": "quick", "cases": []},
            {"mode": "full"},
        )
        self.assertFalse(comparison["comparable"])
        self.assertFalse(comparison["same_mode"])

    def test_definition_change_is_not_comparable(self):
        comparison = skill_eval.compare_to_baseline(
            {
                "created_at": "now",
                "mode": "quick",
                "definition_digest": "before",
                "cases": [],
            },
            {
                "mode": "quick",
                "definition_digest": "after",
            },
        )
        self.assertFalse(comparison["comparable"])
        self.assertFalse(comparison["same_definition"])


if __name__ == "__main__":
    unittest.main()
