#!/usr/bin/env python3
"""compare.py REF.pdf MINE.pdf OUTDIR [pages] : side-by-side + red/cyan overlay per page at 1920 px."""
import sys, os, subprocess, glob
from PIL import Image, ImageChops, ImageOps
ref, mine, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
for tag, pdf in (("ref", ref), ("mine", mine)):
    w = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout
    pw = float([l for l in w.splitlines() if l.startswith("Page size")][0].split()[2])
    subprocess.run(["pdftoppm", "-r", str(1920 / pw * 72), "-png", pdf, f"{out}/{tag}"], capture_output=True)
refs = sorted(glob.glob(f"{out}/ref-*.png")); mines = sorted(glob.glob(f"{out}/mine-*.png"))
for i, (a, b) in enumerate(zip(refs, mines), 1):
    A = Image.open(a).convert("RGB"); B = Image.open(b).convert("RGB").resize(A.size)
    s = Image.new("RGB", (A.width * 2 + 16, A.height), "#333"); s.paste(A, (0, 0)); s.paste(B, (A.width + 16, 0))
    s.resize((s.width // 2, s.height // 2)).save(f"{out}/sbs-{i}.png")
    ga, gb = ImageOps.grayscale(A), ImageOps.grayscale(B)
    ov = Image.merge("RGB", (ga, gb, gb))  # ref dark = cyan-ish areas, mine dark = red
    ov.resize((ov.width // 2, ov.height // 2)).save(f"{out}/ov-{i}.png")
print(len(refs), "pages compared ->", out)
