#!/usr/bin/env python3
"""Cut static, PowerPoint-safe font instances from Google Fonts variable fonts.

Dev-time utility (the skill already ships the output in assets/fonts/). Kept so the
font set can be regenerated or extended:  python3 build_fonts.py <google-fonts/ofl dir> <out dir>

Each weight becomes its own *family* ("Hanken Grotesk SemiBold", style "Regular"), which is
how Windows/PowerPoint legacy naming works. That way a run never relies on synthetic bold.
"""
import sys, os, shutil
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

WEIGHT_NAMES = {100: "Thin", 200: "ExtraLight", 300: "Light", 400: "", 500: "Medium",
                600: "SemiBold", 700: "Bold", 800: "ExtraBold", 900: "Black"}

# (dir, file, family, [(axes, style_suffix)])
PLAN = [
    ("pixelifysans", "PixelifySans[wght].ttf", "Pixelify Sans", [({"wght": 400}, ""), ({"wght": 700}, "Bold")]),
    ("hankengrotesk", "HankenGrotesk[wght].ttf", "Hanken Grotesk", [({"wght": w}, WEIGHT_NAMES[w]) for w in (400, 500, 600, 700, 800)]),
    ("hankengrotesk", "HankenGrotesk-Italic[wght].ttf", "Hanken Grotesk Italic", [({"wght": 400}, "")]),
    ("bigshouldersdisplay", "BigShouldersDisplay[wght].ttf", "Big Shoulders Display", [({"wght": w}, WEIGHT_NAMES[w]) for w in (700, 800, 900)]),
    ("familjengrotesk", "FamiljenGrotesk[wght].ttf", "Familjen Grotesk", [({"wght": w}, WEIGHT_NAMES[w]) for w in (400, 500, 600, 700)]),
    ("caveat", "Caveat[wght].ttf", "Caveat", [({"wght": 400}, ""), ({"wght": 600}, "SemiBold"), ({"wght": 700}, "Bold")]),
    ("spacegrotesk", "SpaceGrotesk[wght].ttf", "Space Grotesk", [({"wght": w}, WEIGHT_NAMES[w]) for w in (400, 500, 700)]),
    ("jetbrainsmono", "JetBrainsMono[wght].ttf", "JetBrains Mono", [({"wght": w}, WEIGHT_NAMES[w]) for w in (400, 500, 700)]),
    ("archivo", "Archivo[wdth,wght].ttf", "Archivo", [({"wght": 400, "wdth": 100}, ""), ({"wght": 500, "wdth": 100}, "Medium"),
                                                     ({"wght": 600, "wdth": 100}, "SemiBold"), ({"wght": 800, "wdth": 100}, "ExtraBold"),
                                                     ({"wght": 800, "wdth": 125}, "Expanded ExtraBold"), ({"wght": 800, "wdth": 62}, "ExtraCondensed ExtraBold")]),
]
STATIC = [("patrickhand", "PatrickHand-Regular.ttf"), ("instrumentserif", "InstrumentSerif-Regular.ttf"),
          ("instrumentserif", "InstrumentSerif-Italic.ttf")]


def rename(font, family, weight):
    name = font["name"]
    ps = (family.replace(" ", "") + "-Regular")
    for rec in list(name.names):
        if rec.nameID in (16, 17, 21, 22, 25) or rec.nameID >= 256:
            name.removeNames(nameID=rec.nameID)
    for pid, eid, lid in ((3, 1, 0x409), (1, 0, 0)):
        name.setName(family, 1, pid, eid, lid)
        name.setName("Regular", 2, pid, eid, lid)
        name.setName(f"{family}", 4, pid, eid, lid)
        name.setName(ps, 6, pid, eid, lid)
        name.setName(f"{family};static-instance", 3, pid, eid, lid)
    os2 = font["OS/2"]
    os2.usWeightClass = weight
    os2.fsSelection = (os2.fsSelection & ~0b1100001) | 0b1000000  # REGULAR bit, clear italic/bold
    font["head"].macStyle = 0


def main(src, out):
    os.makedirs(out, exist_ok=True)
    for d, f, fam, insts in PLAN:
        for axes, suffix in insts:
            vf = TTFont(os.path.join(src, d, f))
            inst = instantiateVariableFont(vf, axes)
            family = f"{fam} {suffix}".strip()
            rename(inst, family, axes["wght"])
            dst = os.path.join(out, family.replace(" ", "") + ".ttf")
            inst.save(dst)
            print("wrote", dst)
        lic = os.path.join(src, d, "OFL.txt")
        if os.path.exists(lic):
            shutil.copy(lic, os.path.join(out, f"OFL-{d}.txt"))
    for d, f in STATIC:
        shutil.copy(os.path.join(src, d, f), os.path.join(out, f))
        shutil.copy(os.path.join(src, d, "OFL.txt"), os.path.join(out, f"OFL-{d}.txt"))
        print("copied", f)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
