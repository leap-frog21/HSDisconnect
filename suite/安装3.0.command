#!/bin/bash
set -euo pipefail
package_root="$(cd "$(dirname "$0")" && pwd)"

find_python() {
  local candidates=()
  [[ -n "${HS_SUITE_PYTHON:-}" ]] && candidates+=("$HS_SUITE_PYTHON")
  command -v python3 >/dev/null 2>&1 && candidates+=("$(command -v python3)")
  candidates+=(
    "/opt/homebrew/bin/python3"
    "/usr/local/bin/python3"
    "$HOME/miniconda3/bin/python3"
    "$HOME/anaconda3/bin/python3"
    "/usr/bin/python3"
  )
  for py in "${candidates[@]}"; do
    if [[ -x "$py" ]] && "$py" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
      echo "$py"
      return 0
    fi
  done
  return 1
}

if ! suite_python="$(find_python)"; then
  echo "未找到 Python 3.10+。请先安装 Python（例如 brew install python），或通过 HS_SUITE_PYTHON=/path/to/python3 指定。"
  exit 1
fi
exec "$suite_python" "$package_root/install.py" --install
