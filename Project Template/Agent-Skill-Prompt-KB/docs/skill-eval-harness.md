# Skill Eval Harness

This repository implements the lightweight loop described in OpenAI's [Testing Agent Skills Systematically with Evals](https://developers.openai.com/blog/eval-skills):

```text
prompt -> isolated skill run -> JSONL trace + response -> deterministic checks
       -> independent rubric grader -> baseline summary -> later comparison
```

## Scope

The harness evaluates the observable behavior of active Skill packages. It does not make intake, installation, confidence, status, or Registry decisions.

V1 is intentionally on-demand:

- no model calls in Git hooks;
- no automatic execution of pending candidates;
- no writes to installed Skill copies;
- no automatic Skill edits after a failed case;
- no claim that one model run proves stable behavior.

## Versioned and Local Evidence

| Surface | Location | Git |
|---|---|---:|
| Profile and case definitions | `skills/<slug>/evals/` | Yes |
| Baseline summary | `skills/<slug>/evals/baseline.json` and `.md` | Yes |
| Common runner | `scripts/skill_eval.py` | Yes |
| Reusable templates | `templates/skill-eval/` | Yes |
| Raw response, JSONL, grader evidence, stderr | `validation/skill-evals/<slug>/<run>/` | No |

The baseline is a compact record of observed behavior, not a certification. It stores a SHA-256 digest of `profile.json` and `cases.csv`; comparison is refused when the evaluation definition changes. Raw evidence remains local because it is large, model-specific, and may contain supplied test content.

## Modes

- `quick`: four representative cases for normal regression checks.
- `full`: approximately ten cases for deliberate release-level evaluation.

Profiles define case membership and thresholds. `full` is never inferred from the presence of executable files or review triggers; it is an explicit evaluation choice, separate from intake `Full Review`.

## Isolation and Permissions

For every case, the runner:

1. creates a temporary work directory;
2. copies only the target active Skill into `.codex/skills/<slug>`;
3. creates a temporary `CODEX_HOME` with a copied authentication file;
4. ignores user configuration and disables apps and plugins;
5. runs Codex ephemerally with a read-only sandbox;
6. sends the prompt through stdin and stores stdout JSONL separately from stderr;
7. can evaluate completed command-execution traces against forbidden command patterns;
8. deletes the temporary work directory and temporary Codex home after the run.

The child process receives an environment-variable allow list rather than the full parent environment. This reduces cross-Skill, user-configuration, and accidental secret contamination. The read-only sandbox is write isolation, not confidentiality isolation: a trusted active Skill may still read host files that the sandbox permits. V1 therefore does not run pending or untrusted candidates. It also does not remove model variance or the base Codex system prompt cost.

## Commands

Validate all profiles:

```bash
python3 scripts/skill_eval.py validate
```

Run a quick evaluation and save the first baseline:

```bash
python3 scripts/skill_eval.py run \
  --skill <slug> \
  --mode quick \
  --model <worker-model> \
  --grader-model <grader-model> \
  --reasoning-effort <low|medium|high> \
  --save-baseline
```

When the default CLI is older than the selected model, point the harness at a
compatible binary without replacing the global installation:

```bash
SKILL_EVAL_CODEX_BIN=/path/to/newer/codex \
  python3 scripts/skill_eval.py run \
  --skill <slug> \
  --mode quick \
  --model <worker-model> \
  --grader-model <grader-model> \
  --reasoning-effort <low|medium|high>
```

Compare a later report:

```bash
python3 scripts/skill_eval.py compare \
  --skill <slug> \
  --report validation/skill-evals/<slug>/<run>/report.json
```

Worker and grader models must be selected explicitly for each run. Model
availability and CLI compatibility are runtime preconditions, not permanent
template defaults. Record the actual model IDs, reasoning effort, CLI version,
date, and evaluation-definition digest in every baseline.

## Reading Failures

A red case can mean one of three things:

1. the Skill behavior failed;
2. the case or deterministic check is too brittle;
3. the worker or grader varied on this run.

Inspect `response.txt`, failed deterministic checks, `rubric.json`, and `worker.jsonl` before changing anything. A failed baseline records current behavior; it must not automatically lower `confidence`, alter `installed`, reject a package, or modify the Skill.

## Historical Reference

The source project's dated pilot results are preserved separately at
`docs/reference/skill-eval-pilot-results-2026-07-19.md`. They demonstrate how
to interpret variance, timeouts, definition changes, and deterministic/rubric
disagreement. They are not this project's baseline, current model recommendation,
or acceptance standard.
