#!/usr/bin/env python3
"""Extend assets/fonts with the typefaces the creative-direction engine can choose from.

  python3 build_font_library.py [out_dir]

Every weight becomes its own PowerPoint-safe family ("Fira Sans SemiBold", style Regular), cut from
the OFL sources installed on the build machine (Debian `fonts-inter`, Google Fonts `ofl/`). The
skill ships the result, so this only runs when the library is extended. Licences travel with the
fonts. The reference decks' typefaces stay in the library for calibration only; direction.py never
picks them for a new publication.
"""
import os, shutil, sys
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from build_fonts import rename

G = "/usr/share/fonts/truetype/google-fonts/ofl"
I = "/usr/share/fonts/opentype/inter"
# (source file, family name, weight, variable axes or None, licence src, licence name)
PLAN = [
    *[(f"{I}/InterDisplay-{s}.otf", f"Inter Display {n}".strip(), w, None, "/usr/share/doc/fonts-inter/copyright", "inter")
      for s, n, w in (("Light", "Light", 300), ("Regular", "", 400), ("Medium", "Medium", 500),
                      ("SemiBold", "SemiBold", 600), ("Bold", "Bold", 700), ("Black", "Black", 900),
                      ("Italic", "Italic", 400))],
    *[(f"{I}/Inter-{s}.otf", f"Inter {n}".strip(), w, None, "/usr/share/doc/fonts-inter/copyright", "inter")
      for s, n, w in (("Regular", "", 400), ("Medium", "Medium", 500), ("SemiBold", "SemiBold", 600),
                      ("Italic", "Italic", 400))],
    *[(f"{G}/firasans/FiraSans-{s}.ttf", f"Fira Sans {n}".strip(), w, None, f"{G}/firasans/OFL.txt", "firasans")
      for s, n, w in (("Light", "Light", 300), ("Regular", "", 400), ("Medium", "Medium", 500),
                      ("SemiBold", "SemiBold", 600), ("Bold", "Bold", 700), ("Italic", "Italic", 400))],
    *[(f"{G}/bitter/Bitter[wght].ttf", f"Bitter {n}".strip(), w, {"wght": w}, f"{G}/bitter/OFL.txt", "bitter")
      for n, w in (("", 400), ("SemiBold", 600), ("ExtraBold", 800))],
    (f"{G}/bitter/Bitter-Italic[wght].ttf", "Bitter Italic", 400, {"wght": 400}, f"{G}/bitter/OFL.txt", "bitter"),
    *[(f"{G}/crimsontext/CrimsonText-{s}.ttf", f"Crimson Text {n}".strip(), w, None, f"{G}/crimsontext/OFL.txt", "crimsontext")
      for s, n, w in (("Regular", "", 400), ("SemiBold", "SemiBold", 600), ("Italic", "Italic", 400))],
    *[("/usr/share/fonts/truetype/google-fonts/Lora-Variable.ttf", f"Lora {n}".strip(), w, {"wght": w}, None, "lora")
      for n, w in (("", 400), ("SemiBold", 600))],
    ("/usr/share/fonts/truetype/google-fonts/Lora-Italic-Variable.ttf", "Lora Italic", 400, {"wght": 400}, None, "lora"),
    *[(f"{G}/dmsans/DMSans[opsz,wght].ttf", f"DM Sans {n}".strip(), w, {"wght": w, "opsz": 14}, f"{G}/dmsans/OFL.txt", "dmsans")
      for n, w in (("", 400), ("Medium", 500), ("Bold", 700))],
    (f"{G}/anton/Anton-Regular.ttf", "Anton", 400, None, f"{G}/anton/OFL.txt", "anton"),
]


def main(out):
    os.makedirs(out, exist_ok=True)
    for src, fam, w, axes, lic, licname in PLAN:
        if not os.path.exists(src):
            print("missing", src, file=sys.stderr)
            continue
        f = TTFont(src)
        if axes:
            f = instantiateVariableFont(f, axes)
        rename(f, fam, w)
        if "Italic" in fam:
            f["OS/2"].fsSelection |= 0b1  # italic bit; still its own family
            f["head"].macStyle |= 0b10
        ext = ".otf" if src.endswith(".otf") else ".ttf"
        dst = os.path.join(out, fam.replace(" ", "") + ext)
        f.save(dst)
        if lic and os.path.exists(lic):
            shutil.copy(lic, os.path.join(out, f"OFL-{licname}.txt"))
        print("wrote", os.path.basename(dst))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "assets", "fonts"))
