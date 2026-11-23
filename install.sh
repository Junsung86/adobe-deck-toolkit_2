#!/usr/bin/env bash
# adobe-deck-toolkit 설치: 가상환경 + 패키지 + Playwright Chromium
set -euo pipefail
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"
"$PY" -c 'import sys; assert sys.version_info >= (3, 10), "Python 3.10 이상이 필요합니다"'
[ -d .venv ] || "$PY" -m venv .venv
.venv/bin/pip install --upgrade pip -q
.venv/bin/pip install -r requirements.txt -q
.venv/bin/python -m playwright install chromium
echo "설치 완료. 확인:"
echo "  .venv/bin/python .claude/skills/adobe-deck/scripts/deckkit.py build .claude/skills/adobe-deck/templates/starter.html out/starter.html"
