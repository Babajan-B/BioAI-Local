#!/usr/bin/env bash
# Use a project-local data and model directory. No cloud inference.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$PWD"
mkdir -p .local/{ollama-home,models,data,matplotlib}
if ! test -x .venv/bin/bioai; then
  echo "Run PYTHON=python3.12 bash scripts/install.sh first."
  exit 1
fi
PORT="${BIOAI_OLLAMA_PORT:-11435}"
if ! [[ "$PORT" =~ ^[0-9]+$ ]] || (( 10#$PORT < 1 || 10#$PORT > 65535 )); then
  echo "Invalid local Ollama port."
  exit 1
fi
if curl -fsS --max-time 2 "http://127.0.0.1:$PORT/api/tags" >/dev/null 2>&1; then
  echo "A server is already running on the dedicated port $PORT. Stop the previous BioAI-Local launcher first."
  exit 1
fi
HOME="$ROOT/.local/ollama-home" OLLAMA_MODELS="$ROOT/.local/models" OLLAMA_NO_CLOUD=1 OLLAMA_HOST="127.0.0.1:$PORT" ollama serve > .local/ollama.log 2>&1 &
OLLAMA_PID=$!
trap 'kill "$OLLAMA_PID" 2>/dev/null || true' EXIT
for i in {1..30}; do
  if curl -fsS --max-time 2 "http://127.0.0.1:$PORT/api/tags" >/dev/null 2>&1; then break; fi
  sleep 1
done
if ! curl -fsS --max-time 2 "http://127.0.0.1:$PORT/api/tags" >/dev/null 2>&1; then
  echo "Project Ollama server failed to start. See .local/ollama.log."
  exit 1
fi
echo "Open http://127.0.0.1:8765. Select an installed model from the Active AI model menu."
BIOAI_OLLAMA_PORT="$PORT" BIOAI_DATA_DIR="$ROOT/.local/data" MPLCONFIGDIR="$ROOT/.local/matplotlib" .venv/bin/bioai serve
