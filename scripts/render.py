#!/usr/bin/env python3
"""Render both outputs for inspection and measure how far the PPTX drifts from the PDF.

  python3 render.py out/name.pptx [--dpi 110]

  out/render/pdf-NN.png    the publication (Chromium PDF) per slide
  out/render/pptx-NN.png   the editable deck as LibreOffice draws it
  out/render/contact.png   contact sheet of the PDF
  out/render/contact-pptx.png
  out/render/contact-nofonts.png  the PPTX on a machine without the deck's fonts (previews, a
                                  colleague's laptop): headlines must not re-wrap into the body
  out/render/drift.json    per-slide difference PDF vs PPTX (0 = identical); > 0.06 deserves a look

The PDF is what you inspect for design quality; the PPTX render is what you inspect for 'will it
survive being opened and edited' (text wrapping, fonts, shapes).
"""
import argparse, glob, json, os, shutil, subprocess, sys, tempfile
from PIL import Image, ImageChops, ImageDraw, ImageOps, ImageStat


def soffice():
    for c in ("soffice", "libreoffice", "/Applications/LibreOffice.app/Contents/MacOS/soffice"):
        if shutil.which(c) or os.path.exists(c):
            return c
    return None


def to_pngs(pdf, prefix, width_px):
    info = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout
    pw = float([l for l in info.splitlines() if l.startswith("Page size")][0].split()[2])
    subprocess.run(["pdftoppm", "-r", f"{width_px / pw * 72:.3f}", "-png", pdf, prefix], check=True, capture_output=True)
    out = []
    for p in sorted(glob.glob(prefix + "-*.png")):
        n = int(p.rsplit("-", 1)[1].split(".")[0])
        q = f"{prefix}-{n:02d}.png"
        if p != q:
            os.rename(p, q)
        out.append(q)
    return sorted(set(out))


def contact(pngs, out, cols=3, tw=640):
    ims = [Image.open(p).convert("RGB") for p in pngs]
    if not ims:
        return
    th = int(ims[0].height * tw / ims[0].width)
    rows = (len(ims) + cols - 1) // cols
    pad, lab = 14, 26
    sheet = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + pad + lab) + pad), (55, 55, 55))
    d = ImageDraw.Draw(sheet)
    for k, im in enumerate(ims):
        r, c = divmod(k, cols)
        x, y = pad + c * (tw + pad), pad + r * (th + pad + lab)
        sheet.paste(im.resize((tw, th)), (x, y + lab))
        d.text((x, y + 6), f"{k + 1:02d}", fill=(235, 235, 235))
    sheet.save(out)


def nofonts_env():
    """Environment whose fontconfig sees only system fonts (not ~/.fonts or the skill's fonts)."""
    if not shutil.which("fc-list") or sys.platform == "darwin":
        return None
    d = tempfile.mkdtemp(prefix="nofonts-")
    conf = os.path.join(d, "fonts.conf")
    with open(conf, "w") as f:
        f.write('<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd"><fontconfig>'
                f'<dir>/usr/share/fonts</dir><cachedir>{d}/cache</cachedir>'
                '<include ignore_missing="yes">/etc/fonts/conf.d</include></fontconfig>')
    env = dict(os.environ, FONTCONFIG_FILE=conf)
    return env


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pptx")
    ap.add_argument("--width", type=int, default=1920)
    a = ap.parse_args()
    pptx = os.path.abspath(a.pptx)
    outdir, stem = os.path.dirname(pptx), os.path.splitext(os.path.basename(pptx))[0]
    rdir = os.path.join(outdir, "render")
    shutil.rmtree(rdir, ignore_errors=True)
    os.makedirs(rdir)
    pdf = os.path.join(outdir, stem + ".pdf")
    pdf_pngs = to_pngs(pdf, os.path.join(rdir, "pdf"), a.width) if os.path.exists(pdf) else []
    contact(pdf_pngs, os.path.join(rdir, "contact.png"))
    so = soffice()
    pptx_pngs = []
    if so:
        tmp = tempfile.mkdtemp(prefix="lo-")
        prof = tempfile.mkdtemp(prefix="lo-profile-")
        subprocess.run([so, f"-env:UserInstallation=file://{prof}", "--headless", "--convert-to", "pdf", "--outdir", tmp, pptx],
                       check=True, capture_output=True, timeout=400)
        lo_pdf = os.path.join(tmp, stem + ".pdf")
        shutil.copy(lo_pdf, os.path.join(rdir, "pptx-render.pdf"))
        pptx_pngs = to_pngs(lo_pdf, os.path.join(rdir, "pptx"), a.width)
        contact(pptx_pngs, os.path.join(rdir, "contact-pptx.png"))
        # Same deck with the bundled fonts hidden, as a font-less preview or laptop shows it.
        nf = nofonts_env()
        if nf:
            tmp2, prof2 = tempfile.mkdtemp(prefix="lo-nf-"), tempfile.mkdtemp(prefix="lo-nf-profile-")
            try:
                subprocess.run([so, f"-env:UserInstallation=file://{prof2}", "--headless", "--convert-to", "pdf",
                                "--outdir", tmp2, pptx], check=True, capture_output=True, timeout=400, env=nf)
                contact(to_pngs(os.path.join(tmp2, stem + ".pdf"), os.path.join(rdir, "nofonts"), a.width),
                        os.path.join(rdir, "contact-nofonts.png"))
            except Exception as e:
                print(f"no-fonts render skipped: {e}", file=sys.stderr)
    else:
        print("LibreOffice not found: PPTX render skipped (PDF still inspected).", file=sys.stderr)
    drift = {}
    for i, (p, q) in enumerate(zip(pdf_pngs, pptx_pngs), 1):
        A = ImageOps.grayscale(Image.open(p)).resize((480, 270))
        B = ImageOps.grayscale(Image.open(q)).resize((480, 270))
        drift[i] = round(ImageStat.Stat(ImageChops.difference(A, B)).mean[0] / 255, 4)
    json.dump(drift, open(os.path.join(rdir, "drift.json"), "w"), indent=1)
    print(f"pdf pages: {len(pdf_pngs)}   pptx pages: {len(pptx_pngs)}   -> {rdir}")
    if drift:
        worst = sorted(drift.items(), key=lambda kv: -kv[1])[:3]
        print("PDF vs PPTX drift (mean abs diff): " + ", ".join(f"slide {k}: {v}" for k, v in worst))


if __name__ == "__main__":
    main()
