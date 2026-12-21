#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
if [[ "$(uname -s)" == Darwin ]]; then
  exec python3 nihongo.py "$@"
fi
exec /usr/bin/python3 nihongo.py "$@"
