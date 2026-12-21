#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
py="$(bash python-bin.sh)"
exec "$py" nihongo.py "$@"
