#!/usr/bin/env bash
# Install the bundled OFL typefaces so rendering and measuring use the real fonts.
# Linux/macOS. On Windows: select assets/fonts/*.ttf -> right-click -> Install for all users.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
case "$(uname -s)" in
  Darwin) DEST="$HOME/Library/Fonts" ;;
  *)      DEST="$HOME/.fonts" ;;
esac
mkdir -p "$DEST"
cp "$HERE"/assets/fonts/*.ttf "$HERE"/assets/fonts/*.otf "$DEST"/ 2>/dev/null || cp "$HERE"/assets/fonts/*.ttf "$DEST"/
command -v fc-cache >/dev/null && fc-cache -f "$DEST" >/dev/null 2>&1 || true
echo "installed $(ls "$HERE"/assets/fonts/*.[ot]tf | wc -l | tr -d ' ') fonts into $DEST"
