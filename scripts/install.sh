#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
PYTHON="${PYTHON:-python3}"
"$PYTHON" -c 'import sys; assert (3,11)<=sys.version_info[:2]<(3,14), "Use Python 3.11–3.13"'
"$PYTHON" -m venv .venv
.venv/bin/python -m pip install -e '.[test]'
if [[ "${1:-}" == "--no-models" ]]; then
  echo "Skipping model downloads."
elif command -v ollama >/dev/null 2>&1; then
  echo "Installing hardware-appropriate models (requires internet and disk space)."
  .venv/bin/bioai setup-models "$@" || echo "Model setup incomplete. Rerun .venv/bin/bioai setup-models after resolving the reported issue."
else
  echo "Install Ollama from https://ollama.com/download, then run .venv/bin/bioai setup-models."
fi
echo "Launch: .venv/bin/bioai workstation"
echo "Non-LLM-only launch: .venv/bin/bioai serve"
