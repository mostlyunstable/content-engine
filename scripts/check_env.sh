#!/usr/bin/env bash
# Verify everything the pipeline needs. Prints what is missing and how to get it.
ok=1
python3 -c "import pptx" 2>/dev/null || { echo "missing: python-pptx  -> pip install python-pptx"; ok=0; }
python3 -c "import PIL" 2>/dev/null || { echo "missing: Pillow       -> pip install pillow"; ok=0; }
python3 -c "import fontTools" 2>/dev/null || { echo "missing: fonttools    -> pip install fonttools"; ok=0; }
python3 -c "import lxml" 2>/dev/null || { echo "missing: lxml         -> pip install lxml"; ok=0; }
command -v soffice >/dev/null || command -v libreoffice >/dev/null || { echo "missing: LibreOffice (render step) -> apt install libreoffice / brew install --cask libreoffice"; ok=0; }
python3 -c "from playwright.sync_api import sync_playwright" 2>/dev/null || node -e "require('playwright')" 2>/dev/null || { echo "missing: Playwright + Chromium (publication PDF) -> pip install playwright && playwright install chromium"; ok=0; }
command -v pdftoppm >/dev/null || { echo "missing: poppler-utils (pdftoppm, pdftotext, pdffonts) -> apt install poppler-utils / brew install poppler"; ok=0; }
fc-list 2>/dev/null | grep -q "Hanken Grotesk" || { echo "fonts not installed -> bash scripts/install_fonts.sh"; ok=0; }
[ $ok = 1 ] && echo "environment ok"
