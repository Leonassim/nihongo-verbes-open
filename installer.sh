#!/usr/bin/env bash
set -euo pipefail
src="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
data="${XDG_DATA_HOME:-$HOME/.local/share}"
app="$data/nihongo-verbes-open"
py="/usr/bin/python3"
if [[ "$(uname -s)" == Darwin ]]; then
  py="$(command -v python3 || true)"
fi
if [[ -z "$py" ]] || ! "$py" -c 'import tkinter' 2>/dev/null; then
  printf '%s\n' 'Python 3 avec Tkinter est nécessaire.' 'Ubuntu : sudo apt install python3-tk' 'Mac : vérifie avec python3 -m tkinter.' >&2
  exit 1
fi
"$py" "$src/nihongo.py" --check
mkdir -p "$app" "$HOME/.local/bin"
{
  printf '%s\n' '#!/usr/bin/env bash' 'set -euo pipefail'
  printf '%s\n' 'export BAMF_DESKTOP_FILE_HINT="${XDG_DATA_HOME:-$HOME/.local/share}/applications/nihongo-verbes-open.desktop"'
  printf 'export NIHONGO_OPEN_PROFILE=%q\n' "${NIHONGO_OPEN_PROFILE:-default}"
  printf 'exec %q %q "$@"\n' "$py" "$src/nihongo.py"
} > "$HOME/.local/bin/nihongo-verbes-open"
chmod +x "$HOME/.local/bin/nihongo-verbes-open"
if [[ "$(uname -s)" != Darwin ]]; then
  mkdir -p "$data/applications" "$data/icons/hicolor/512x512/apps" "$data/pixmaps"
  install -m 644 "$src/nihongo-icon.png" "$data/icons/hicolor/512x512/apps/nihongo-verbes-open.png"
  install -m 644 "$src/nihongo-icon.png" "$data/pixmaps/nihongo-verbes-open.png"
  desktop_exec="$HOME/.local/bin/nihongo-verbes-open"
  desktop_exec="${desktop_exec//\\/\\\\}"
  desktop_exec="${desktop_exec//\"/\\\"}"
  desktop_exec="${desktop_exec//%/%%}"
  cat > "$data/applications/nihongo-verbes-open.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Nihongo Verbes Open (bêta)
Comment=Entraînement aux conjugaisons japonaises
Exec="$desktop_exec"
Icon=nihongo-verbes-open
Terminal=false
StartupNotify=true
StartupWMClass=Nihongoverbes
Categories=Education;Languages;
DESKTOP
  chmod 644 "$data/applications/nihongo-verbes-open.desktop"
  if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$data/applications" || true
  fi
  if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -f -t "$data/icons/hicolor" || true
  fi
fi
printf '%s\n' 'Installation Git terminée. Progression locale conservée.' 'Lancer : ~/.local/bin/nihongo-verbes-open' 'Mettre à jour : ~/.local/bin/nihongo-verbes-open --update'
