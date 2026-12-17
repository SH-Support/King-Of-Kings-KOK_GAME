#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PYTHON=""

if [[ -n "${VIRTUAL_ENV:-}" && -x "${VIRTUAL_ENV}/bin/python" ]]; then
  PYTHON="${VIRTUAL_ENV}/bin/python"
elif [[ -x "${HOME}/virtualenv/kok_game/3.11/bin/python" ]]; then
  PYTHON="${HOME}/virtualenv/kok_game/3.11/bin/python"
elif [[ -x "${HOME}/virtualenv/public_html/3.11/bin/python" ]]; then
  PYTHON="${HOME}/virtualenv/public_html/3.11/bin/python"
elif [[ -x "${HOME}/virtualenv/king-of-kings/3.11/bin/python" ]]; then
  PYTHON="${HOME}/virtualenv/king-of-kings/3.11/bin/python"
elif command -v python3 >/dev/null 2>&1; then
  PYTHON="$(command -v python3)"
else
  echo "Python 3 was not found. Activate the cPanel Python 3.11 virtualenv first." >&2
  exit 1
fi

exec "$PYTHON" "$ROOT/update_cpanel.py" "$@"
