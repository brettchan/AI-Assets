# Skill Eval Profile Template

Copy `profile.json` and `cases.csv` into `skills/<slug>/evals/`, then replace the placeholder content.

The versioned surface contains the eval definition and baseline summary. Raw model traces, responses, grader output, and stderr are written to `validation/skill-evals/<slug>/` and remain outside Git.

Supported deterministic checks:

- `max_chars`, `min_chars`
- `contains`, `not_contains`
- `regex`, `not_regex`
- `not_command_regex` for forbidding actual command execution while still allowing the answer to display a command
- `exact`
- `unchanged_from_input`, `changed_from_input`
- `forbidden_scripts` for unrelated Unicode scripts while allowing normal English technical terms

Validate before running:

```bash
python3 scripts/skill_eval.py validate --skill <slug>
```

Run and save a first baseline:

```bash
python3 scripts/skill_eval.py run \
  --skill <slug> \
  --mode quick \
  --model <worker-model> \
  --grader-model <grader-model> \
  --reasoning-effort <low|medium|high> \
  --save-baseline
```

Compare a later raw report with the versioned baseline:

```bash
python3 scripts/skill_eval.py compare \
  --skill <slug> \
  --report validation/skill-evals/<slug>/<run>/report.json
```

Normal `run` commands also include comparison output automatically when a baseline already exists.

The harness is intentionally on-demand. Do not add model-based evaluation to commit or push hooks until its cost, latency, and variance have been accepted explicitly.
