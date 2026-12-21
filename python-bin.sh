#!/usr/bin/env bash
# Print a usable Python executable; never install or change system defaults.
set -euo pipefail
if [[ "$(uname -s)" != Darwin ]]; then
  if /usr/bin/python3 -c 'import tkinter' >/dev/null 2>&1; then
    echo /usr/bin/python3
    exit 0
  fi
  echo 'Python 3 avec Tkinter est nécessaire : sudo apt install python3-tk' >&2
  exit 1
fi

# The Apple-supplied Python can import Tkinter while linking obsolete Tk 8.5.
# Check without creating a GUI (also works in an SSH session).
compatible() {
  [[ -x "$1" ]] && "$1" -c '
import sys, tkinter
tcl = tkinter.Tcl()
ok = sys.version_info >= (3, 10) and tkinter.TkVersion >= 8.6
ok = ok and (tkinter.TkVersion >= 9 or tcl.eval("package vcompare [info patchlevel] 8.6.9") != "-1")
sys.exit(0 if ok else 1)
' >/dev/null 2>&1
}

# Prefer the user's environment; then look for common macOS installations,
# including versioned Homebrew Python not exposed as python3 on PATH.
candidates=("$(command -v python3 || true)" /opt/homebrew/bin/python3 /usr/local/bin/python3)
for prefix in /opt/homebrew /usr/local; do
  for candidate in "$prefix"/opt/python@*/libexec/bin/python3 "$prefix"/opt/python/libexec/bin/python3; do
    candidates+=("$candidate")
  done
done
for candidate in /Library/Frameworks/Python.framework/Versions/*/bin/python3; do
  candidates+=("$candidate")
done
for candidate in "${candidates[@]}"; do
  if compatible "$candidate"; then
    printf '%s\n' "$candidate"
    exit 0
  fi
done
printf '%s\n' 'Mac : Python 3.10+ avec Tcl/Tk 8.6.9+ est nécessaire.' \
  'Installe Python avec Tkinter via python.org ou Homebrew, puis relance.' >&2
exit 1
