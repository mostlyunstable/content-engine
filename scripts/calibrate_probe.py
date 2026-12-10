import sys
from PIL import Image
def ink(path, box, dark=True, thr=110):
    im = Image.open(path).convert("L")
    x0, y0, x1, y1 = box
    for y in range(y0, y1):
        row = [im.getpixel((x, y)) for x in range(x0, x1, 2)]
        if (min(row) < thr) if dark else (max(row) > 200):
            return y
    return None
d = sys.argv[1]; dark = sys.argv[2] == "dark"
probes = [("hero", 1, (80, 0, 700, 400)), ("meta", 1, (1560, 60, 1830, 180)), ("lead", 1, (95, 830, 900, 950)),
          ("h2", 2, (95, 60, 700, 260)), ("body", 2, (95, 560, 800, 650)), ("note", 2, (95, 840, 470, 950)),
          ("page", 2, (95, 975, 170, 1030)), ("kicker", 2, (1500, 960, 1830, 1050)), ("pill", 2, (1640, 40, 1800, 110)),
          ("triad", 3, (95, 100, 800, 300)), ("statement", 8, (95, 80, 900, 300))]
for name, pg, box in probes:
    a = ink(f"{d}/ref-{pg}.png", box, dark); b = ink(f"{d}/mine-{pg}.png", box, dark)
    print(f"{name:10} ref {a}  mine {b}  delta {None if a is None or b is None else a - b}")
