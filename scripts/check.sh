#!/usr/bin/env bash
# ./scripts/check.sh          lint the Python code with ruff (rules live in ruff.toml)
# ./scripts/check.sh --fix    also apply the fixes ruff considers safe
# Any other arguments are passed straight to `ruff check`.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")/.."

# No ruff here? Re-run inside the flake's shell.
if ! command -v ruff >/dev/null 2>&1; then
  exec nix develop "path:$PWD" --command "$PWD/scripts/check.sh" "$@"
fi

exec ruff check "$@"
