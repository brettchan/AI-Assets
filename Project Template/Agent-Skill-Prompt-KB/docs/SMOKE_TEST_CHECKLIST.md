# Smoke Test Checklist

- Confirm required scaffold files exist: `AGENTS.md`, `README.md`, `STATUS.md`
- Confirm core directories exist: `skills/`, `prompts/`, `intake/`, `registry/`, `templates/`
- Confirm optional shells exist: `.agents/skills/`, `dist/`, `validation/`, `PRD/`, `docs/`
- Confirm `STATUS.md` contains a current snapshot and resume instructions
- Confirm `AGENTS.md` contains lifecycle, Quick Review, Registry, checkpoint, and eval boundaries
- Confirm `registry/collections.md` contains no links to omitted source-project assets
- Run `python3 scripts/kb_lint.py`
- Run `python3 scripts/installed_audit.py`
- Run `python3 -m unittest tests.test_skill_eval`
