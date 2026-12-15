#!/usr/bin/env bash
# ./run.sh                 start the site on http://127.0.0.1:3386  (PORT=8080 ./run.sh to change)
# ./run.sh admin stats     run an admin command against the same data
# ./run.sh test            run the tests
# ./scripts/check.sh       lint with ruff (--fix to apply safe fixes)
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"

# Keep the database and secret key out of the source folder.
export GSICK_DATA="${GSICK_DATA:-${XDG_DATA_HOME:-$HOME/.local/share}/gsick}"

# No Flask here? Re-run inside the flake's shell.
if ! python3 -c 'import flask' 2>/dev/null; then
  exec nix develop "path:$PWD" --command "$PWD/run.sh" "$@"
fi

case "${1:-}" in
  admin) shift; exec python3 admin.py "$@" ;;
  test)  exec env GSICK_DATA= python3 -m pytest -q -p no:cacheprovider tests ;;
  *)     exec python3 app.py ;;
esac
