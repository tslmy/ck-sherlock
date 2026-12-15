"""Paint the flat textures the renders use: supply labels, gauge dials, notebook
pages, cover cloth, report paper and sticky-note paper.

usage: python textures.py            (writes PNGs to ART_TEX, default build/tex)
Needs Pillow and the Inter font (OFL); set INTER_DIR if it isn't in
/usr/share/fonts/opentype/inter.
"""

import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
T = os.environ.get("ART_TEX", os.path.join(HERE, "build", "tex")) + "/"
INTER = os.environ.get("INTER_DIR", "/usr/share/fonts/opentype/inter")
os.makedirs(T, exist_ok=True)
random.seed(7)

# Reagents that come in a gas cylinder: symbol on the label, name, UN number,
# hazard line, label band colour and cylinder paint (linear RGB, used by bench.py).
GASES = {
    "H2": (
        "H₂",
        "Hydrogen",
        "UN1049",
        "Flammable gas",
        (180, 40, 34),
        (0.55, 0.08, 0.07),
    ),
    "O2": (
        "O₂",
        "Oxygen",
        "UN1072",
        "Oxidizer · no oil or grease",
        (60, 110, 170),
        (0.85, 0.86, 0.86),
    ),
    "Cl2": (
        "Cl₂",
        "Chlorine",
        "UN1017",
        "Toxic if inhaled",
        (150, 130, 20),
        (0.80, 0.62, 0.08),
    ),
    "CH4": (
        "CH₄",
        "Methane",
        "UN1971",
        "Flammable gas",
        (190, 90, 20),
        (0.78, 0.32, 0.06),
    ),
    "C2H6": (
        "C₂H₆",
        "Ethane",
        "UN1035",
        "Flammable gas",
        (120, 40, 70),
        (0.36, 0.10, 0.18),
    ),
    "NO": (
        "NO",
        "Nitric oxide",
        "UN1660",
        "Toxic · oxidizer",
        (30, 110, 120),
        (0.10, 0.32, 0.36),
    ),
    "NO2": (
        "NO₂",
        "Nitrogen dioxide",
        "UN1067",
        "Toxic · oxidizer",
        (70, 80, 120),
        (0.22, 0.24, 0.34),
    ),
}


def F(weight, size):
    return ImageFont.truetype(os.path.join(INTER, f"Inter-{weight}.otf"), int(size))


def grain(im, amt=6):
    n = Image.effect_noise(im.size, amt).convert("L")
    return Image.blend(im, Image.merge("RGB", (n, n, n)), 0.035)


def label(name, sym, sub, lines, w=1120, h=700, hazard=1, color=(29, 95, 168)):
    im = Image.new("RGB", (w, h), (250, 250, 247))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w, int(h * 0.14)], fill=color)
    L = int(w * 0.17)
    d.text(
        (L, int(h * 0.07)),
        "KINETECTIVE SUPPLY",
        font=F("Bold", h * 0.062),
        fill=(255, 255, 255),
        anchor="lm",
    )
    d.text(
        (L, int(h * 0.40)),
        sym,
        font=F("Bold", h * 0.27),
        fill=(18, 18, 18),
        anchor="lm",
    )
    d.text(
        (L + 4, int(h * 0.64)),
        sub,
        font=F("SemiBold", h * 0.068),
        fill=(40, 40, 40),
        anchor="lm",
    )
    for i, line in enumerate(lines):
        d.text(
            (L + 4, int(h * 0.75) + i * int(h * 0.06)),
            line,
            font=F("Medium", h * 0.05),
            fill=(95, 95, 95),
            anchor="lm",
        )
    for k in range(hazard):
        cx, cy, r = int(w * 0.74) - k * int(h * 0.25), int(h * 0.40), int(h * 0.1)
        pts = [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)]
        d.polygon(pts, fill=(255, 255, 255))
        d.line(pts + [pts[0]], fill=(210, 20, 20), width=int(h * 0.018))
        d.text((cx, cy), "!", font=F("Black", h * 0.11), fill=(15, 15, 15), anchor="mm")
    x = int(w * 0.55)
    random.seed(len(name))
    while x < int(w * 0.80):
        bw = random.choice([3, 3, 5, 8])
        d.rectangle([x, int(h * 0.86), x + bw, int(h * 0.95)], fill=(20, 20, 20))
        x += bw + random.choice([3, 4, 6])
    grain(im).save(T + name + ".png")


def dial(name, frac, unit="bar", maxv=300, S=800):
    im = Image.new("RGB", (S, S), (246, 246, 242))
    d = ImageDraw.Draw(im)
    c = S / 2
    d.ellipse([4, 4, S - 4, S - 4], outline=(30, 30, 30), width=8)
    a0, a1 = math.radians(225), math.radians(-45)
    for i in range(31):
        a = a0 + (a1 - a0) * i / 30
        ln, wd = (0.12, 6) if i % 5 == 0 else (0.06, 3)
        d.line(
            [
                (c + c * 0.82 * math.cos(a), c - c * 0.82 * math.sin(a)),
                (c + c * (0.82 - ln) * math.cos(a), c - c * (0.82 - ln) * math.sin(a)),
            ],
            fill=(25, 25, 25),
            width=wd,
        )
        if i % 10 == 0:
            d.text(
                (c + c * 0.55 * math.cos(a), c - c * 0.55 * math.sin(a)),
                str(int(maxv * i / 30)),
                font=F("SemiBold", S * 0.08),
                fill=(25, 25, 25),
                anchor="mm",
            )
    ar = a0 + (a1 - a0) * 0.82
    d.arc(
        [c - c * 0.82, c - c * 0.82, c + c * 0.82, c + c * 0.82],
        start=-math.degrees(a1),
        end=-math.degrees(ar),
        fill=(200, 30, 30),
        width=14,
    )
    d.text(
        (c, c + c * 0.38),
        unit,
        font=F("Medium", S * 0.07),
        fill=(60, 60, 60),
        anchor="mm",
    )
    a = a0 + (a1 - a0) * frac
    d.line(
        [
            (c - c * 0.12 * math.cos(a), c + c * 0.12 * math.sin(a)),
            (c + c * 0.72 * math.cos(a), c - c * 0.72 * math.sin(a)),
        ],
        fill=(200, 25, 25),
        width=10,
    )
    d.ellipse([c - 26, c - 26, c + 26, c + 26], fill=(30, 30, 30))
    im.save(T + name + ".png")


def noise_paper(w, h, base, amt=6, blur=1.2):
    lo = (
        Image.effect_noise((w // 4, h // 4), 64)
        .resize((w, h), Image.BICUBIC)
        .filter(ImageFilter.GaussianBlur(blur))
    )
    fine = Image.effect_noise((w, h), 64)
    Image.new("RGB", (w, h), base)
    off = Image.blend(lo, fine, 0.3).point(lambda v: 128 + (v - 128) * amt / 32)
    return Image.composite(
        Image.new("RGB", (w, h), tuple(min(255, c + amt) for c in base)),
        Image.new("RGB", (w, h), tuple(max(0, c - amt) for c in base)),
        off,
    )


P = 40  # px per cm on paper


def page(side):
    """A grid page, 20 x 27 cm: 5 mm squares, a darker line every centimetre.
    The grid is plain from top to bottom so the page can be stretched by
    repeating a 1 cm band of the render (see render_all.py)."""
    W, H = 20 * P, 27 * P
    im = noise_paper(W, H, (247, 246, 240), 3)
    d = ImageDraw.Draw(im, "RGBA")
    x0, x1 = (1.0 * P, 18.5 * P) if side == "L" else (1.5 * P, 19.0 * P)
    y0, y1 = 2.5 * P, 24.5 * P
    gx = x0
    while gx <= x1 + 1:
        k = round((gx - x0) / (P / 2))
        d.line(
            [(gx, 0), (gx, H)], fill=(120, 170, 215, 150 if k % 2 == 0 else 85), width=1
        )
        gx += P / 2
    gy = 0.0
    while gy <= H + 1:
        k = round(gy / (P / 2))
        d.line(
            [(x0, gy), (x1, gy)],
            fill=(120, 170, 215, 150 if k % 2 == 0 else 85),
            width=1,
        )
        gy += P / 2
    del y0, y1
    im.save(T + f"nb-page-{side}.png")


def cloth():
    W = H = 1024
    im = noise_paper(W, H, (22, 30, 48), 7, 2)
    d = ImageDraw.Draw(im, "RGBA")
    for i in range(0, W, 3):
        a = random.randint(5, 18)
        d.line([(i, 0), (i, H)], fill=(255, 255, 255, a) if i % 6 else (0, 0, 0, a))
    for j in range(0, H, 3):
        a = random.randint(5, 18)
        d.line([(0, j), (W, j)], fill=(0, 0, 0, a) if j % 6 else (255, 255, 255, a))
    im.save(T + "nb-cloth.png")


def edges():
    W, H = 1024, 64
    im = Image.new("RGB", (W, H), (236, 233, 222))
    d = ImageDraw.Draw(im)
    for j in range(H):
        v = 236 - random.randint(0, 22) if j % 2 else 240
        d.line([(0, j), (W, j)], fill=(v, v - 3, v - 12))
    im.filter(ImageFilter.GaussianBlur(0.4)).save(T + "nb-edges.png")


if __name__ == "__main__":
    for key, (sym, name, un, hazard, band, _) in GASES.items():
        label(
            "lbl-" + key.lower(),
            sym,
            name + " · compressed gas",
            [un + " · 99.9 %", hazard],
            color=band,
        )
    label(
        "lbl-br2",
        "Br₂",
        "Bromine · liquid · 99.5 %",
        ["UN1744 · 500 mL", "Fatal if inhaled"],
        hazard=2,
        color=(120, 40, 24),
        w=1000,
        h=640,
    )
    dial("dial-hi", 0.62)
    dial("dial-lo", 0.3, maxv=10)
    page("L")
    page("R")
    cloth()
    edges()
    noise_paper(21 * P, int(29.7 * P), (250, 250, 248), 3).save(T + "report-paper.png")
    for nm, colr in (
        ("orange", (250, 160, 60)),
        ("yellow", (250, 226, 110)),
        ("pink", (246, 150, 180)),
    ):
        noise_paper(400, 400, colr, 5).save(T + f"sticky-{nm}.png")
    print("textures written to", T)
