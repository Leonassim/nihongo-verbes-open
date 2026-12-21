#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
if [[ "$(uname -s)" == Darwin && -x /opt/homebrew/opt/python@3.14/libexec/bin/python3 ]]; then
  py=/opt/homebrew/opt/python@3.14/libexec/bin/python3
else
  py="$(command -v python3)"
fi
export XDG_DATA_HOME="$PWD/.test-data"
exec "$py" nihongo.py "$@"
