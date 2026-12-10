#!/usr/bin/env bash
# badix-edit-mcp — Codespace setup (Phase 6).
# Run inside a GitHub Codespace created from this repo:
#   bash deploy/codespace-setup.sh
# Then make port 8000 Public in the Codespace Ports tab and add the
# connector in Claude.ai (see README "Phase 6" section).
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== system packages (ffmpeg + fonts) =="
if ! command -v ffmpeg >/dev/null; then
  sudo apt-get update -qq
  sudo apt-get install -y -qq ffmpeg fonts-dejavu-core fonts-noto-core
fi
ffmpeg -version | head -1

echo "== python venv (core tools, Phases 1-4) =="
python3 -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q --timeout 180 \
  "torch>=2.5,<2.10" "torchaudio>=2.5,<2.10" \
  --index-url https://download.pytorch.org/whl/cpu
.venv/bin/pip install -q --timeout 180 -r requirements.txt

if [ "${BADIX_AI:-0}" = "1" ]; then
  echo "== .venv-ai (Phase 5 heavy AI; several GB, slow) =="
  python3 -m venv .venv-ai
  .venv-ai/bin/pip install -q --timeout 180 \
    "torch>=2.5,<2.10" "torchaudio>=2.5,<2.10" \
    --index-url https://download.pytorch.org/whl/cpu
  .venv-ai/bin/pip install -q --timeout 180 -r requirements-ai.txt
  .venv-ai/bin/pip install -q --no-deps audiocraft "xformers==0.0.28.post3"
  if [ ! -d ai/wav2lip-src ]; then
    git clone -q --depth 1 https://github.com/Rudrabha/Wav2Lip ai/wav2lip-src
  fi
  echo "NOTE: Wav2Lip checkpoint must be placed at ai/checkpoints/wav2lip_gan.pth"
fi

echo "== start MCP server (streamable HTTP, port 8000) =="
echo "Connector URL will be: https://<codespace-name>-8000.app.github.dev/mcp"
echo "(make port 8000 Public in the Ports tab first)"
exec .venv/bin/python server.py --transport http --host 0.0.0.0 --port 8000
