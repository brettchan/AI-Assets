#!/bin/sh
set -eu

ROOT=$(git rev-parse --show-toplevel)
cd "$ROOT"

git config core.hooksPath .githooks
chmod +x .githooks/pre-commit .githooks/pre-push scripts/kb_lint.py scripts/installed_audit.py

echo "Git hooks enabled for $ROOT"
echo "Running initial checks..."
python3 scripts/kb_lint.py --root "$ROOT"
python3 scripts/installed_audit.py --root "$ROOT"
echo "Setup complete. Future commits and pushes in this repo will run the checks automatically."
