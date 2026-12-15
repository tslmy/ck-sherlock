"""Render every picture the play page uses and write them, compressed, to
frontend/static/img/lab/, with their measurements in frontend/static/js/lab-art.js.

usage: python render_all.py [--samples N] [--only NAME ...] [--post-only]

Run it with the Python that has Blender's `bpy` module (pip install bpy==5.3.1)
and Pillow. Raw renders go to art/build/raw/ (not committed). --post-only
skips rendering and only re-cuts and re-compresses what is in build/raw/.
Rendering everything on 4 CPU cores takes roughly half an hour.
"""

import argparse
import json
import os
import re
import subprocess
import sys

from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RAW = os.path.join(HERE, "build", "raw")
OUT = os.path.join(ROOT, "frontend", "static", "img", "lab")
META = os.path.join(HERE, "build", "meta.json")
JS = os.path.join(ROOT, "frontend", "static", "js", "lab-art.js")
sys.path.insert(0, HERE)
from textures import GASES

BENCH_PPC = 24  # the page shows the bench at up to 12 CSS px per cm, so 2x
MASK_PPC = 13
GASKEYS = list(GASES)
JOBS = (
    [("gas-" + k, ["bench.py", "gas-" + k], BENCH_PPC, 1.0) for k in GASKEYS]
    + [
        (n, ["bench.py", n], BENCH_PPC, 1.0)
        for n in ("bottle", "flask", "hotplate", "lamp-on", "lamp-off")
    ]
    + [("backdrop", ["bench.py", "backdrop"], 16, 1.0)]
    + [
        (n + "-mask", ["bench.py", n], MASK_PPC, 0.2)
        for n in ("bottle", "flask", "hotplate")
    ]
    + [
        ("notebook", ["desk.py", "notebook"], 50, 0.8),
        ("report", ["desk.py", "report"], 50, 0.8),
    ]
    + [
        ("sticky-" + c, ["desk.py", "sticky-" + c], 40, 0.6)
        for c in ("orange", "yellow", "pink")
    ]
    + [("monitor", ["monitor.py"], 1800, 1.0)]
)


def render(name, args, ppc, weight, samples):
    out = os.path.join(RAW, name + ".png")
    n = max(8, int(samples * weight))
    if args[0] == "monitor.py":
        cmd = [sys.executable, os.path.join(HERE, args[0]), out, str(ppc), str(n)]
    else:
        cmd = [
            sys.executable,
            os.path.join(HERE, args[0]),
            args[1],
            out,
            str(n),
            str(ppc),
        ]
        if name.endswith("-mask"):
            cmd.append("mask")
    env = dict(os.environ, ART_TEX=os.path.join(HERE, "build", "tex"))
    res = subprocess.run(cmd, capture_output=True, text=True, env=env, check=False)
    lines = [ln for ln in res.stdout.splitlines() if ln.startswith("META ")]
    if res.returncode or not lines:
        sys.exit(f"{name} failed:\n{res.stdout[-2000:]}\n{res.stderr[-2000:]}")
    return json.loads(lines[-1][5:])


# ---------------------------------------------------------------- compressing
def save(im, name, opaque=False):
    """WebP for browsers that take it, and a fallback: JPEG for opaque
    pictures, 256-colour PNG for transparent ones."""
    im.save(os.path.join(OUT, name + ".webp"), "WEBP", quality=80, method=6)
    if opaque:
        im.convert("RGB").save(
            os.path.join(OUT, name + ".jpg"),
            "JPEG",
            quality=80,
            optimize=True,
            progressive=True,
        )
    else:
        im.quantize(
            256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.FLOYDSTEINBERG
        ).save(os.path.join(OUT, name + ".png"), optimize=True)


def feather(im, sides_px, bottom_px, top_px):
    """Fade the alpha toward the edges, so a shadow never ends in a hard line."""
    w, h = im.size
    ramp = Image.new("L", (w, h), 255)
    px = ramp.load()
    for y in range(h):
        fy = min(
            1.0,
            (h - 1 - y) / bottom_px if bottom_px else 1.0,
            y / top_px if top_px else 1.0,
        )
        for x in range(w):
            fx = min(1.0, x / sides_px, (w - 1 - x) / sides_px)
            px[x, y] = int(255 * max(0.0, min(fx, fy)))
    a = Image.composite(im.getchannel("A"), Image.new("L", (w, h), 0), ramp)
    out = im.copy()
    out.putalpha(a)
    return out


def brighten(im, k):
    """Lift a picture's colour by k, keeping its alpha: the rendered paper reads
    a little grey next to the page's white."""
    rgb = im.convert("RGB").point(lambda v: min(255, round(v * k)))
    out = rgb.convert("RGBA")
    out.putalpha(im.getchannel("A"))
    return out


def half(im):
    return im.resize((im.width // 2, im.height // 2), Image.LANCZOS)


def pct(rect, w, h):
    x, y, rw, rh = rect[:4]
    return (
        round(x * w / 100),
        round(y * h / 100),
        round((x + rw) * w / 100),
        round((y + rh) * h / 100),
    )


def post(meta):
    os.makedirs(OUT, exist_ok=True)
    art = {"bench": {}, "masks": {}}
    for name, m in meta.items():
        src = Image.open(os.path.join(RAW, name + ".png"))
        if name.endswith("-mask"):
            a = src.getchannel("A").filter(ImageFilter.GaussianBlur(0.6))
            white = Image.new("RGBA", src.size, (255, 255, 255, 0))
            white.putalpha(a)
            save(white, name)
            # the floor and the top of the inside, as percent from the top of the picture
            art["masks"][name[:-5]] = {"inside": [round(v, 2) for v in m["inside_v"]]}
        elif name == "backdrop":
            art["backdrop"] = cut_backdrop(src, m)
        elif name in ("notebook", "report"):
            art[name] = cut_paper(name, src, m)
        elif name.startswith("sticky-"):
            im = feather(src, 20, 20, 20)
            save(half(im), name)
            art.setdefault("sticky", {})[name[7:]] = {"paper": m["rects"][name]}
        elif name == "monitor":
            art["monitor"] = cut_monitor(src, m)
        else:
            ppc = m["w"] / m["cm"][0]
            im = feather(src, int(1.8 * ppc), int(2.5 * ppc), int(0.6 * ppc))
            save(im, name)
            art["bench"][name] = {
                "cm": m["cm"],
                "ground": m["ground"],
                "controls": m["controls"],
            }
    return art


def cut_backdrop(src, m):
    """Keep 37 cm of wall above the worktop and what is below it: one shelf of
    the page, which repeats down the page for each line of pieces."""
    ppc = m["w"] / m["cm"][0]
    ground = m["ground"][1] * m["h"] / 100
    top = max(0, round(ground - 37 * ppc))
    im = src.convert("RGB").crop((0, top, m["w"], m["h"]))
    save(im, "backdrop", opaque=True)
    cm_h = round(im.height / ppc, 3)
    return {
        "w": m["w"],
        "h": im.height,
        "cm": [m["cm"][0], cm_h],
        "ground": round((ground - top) / im.height * 100, 3),
        "below": round(cm_h - (ground - top) / ppc, 3),
    }


def grunge():
    """A rubber-stamp texture: white with worn specks, used as a CSS mask."""
    import numpy as np

    rng = np.random.default_rng(7)
    size = 320
    noise = Image.fromarray((rng.random((size, size)) * 255).astype("uint8")).filter(
        ImageFilter.GaussianBlur(1.4)
    )
    a = np.asarray(noise, dtype=float)
    a = (a - a.mean()) / (a.std() + 1e-6)
    alpha = np.clip(255 * (a + 1.6) / 0.9, 0, 255).astype(
        "uint8"
    )  # mostly ink, some worn specks
    im = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    im.putalpha(Image.fromarray(alpha))
    save(im, "grunge")


def cut_paper(name, src, m):
    """Cut a page into a top, a 1 cm middle band that repeats down the page, and
    a bottom, so the page can be as tall as what is written on it."""
    ppc, w, h = m["ppc"], m["w"], m["h"]
    out = {"ppc": ppc / 2, "parts": {}}
    pages = (
        [("L", m["rects"]["pageL"]), ("R", m["rects"]["pageR"])]
        if name == "notebook"
        else [("", m["rects"]["report"])]
    )
    for side, r in pages:
        x0, y0, x1, y1 = pct(r, w, h)
        cx0, cx1 = (0, x1) if side == "L" else ((x0, w) if side == "R" else (0, w))
        top = y0 + int(1.5 * ppc) if name == "notebook" else y0 + int(3 * ppc)
        bot = y1 - int(1.5 * ppc)
        mid0 = (y0 + y1) // 2
        mid0 -= (mid0 - top) % ppc  # bands start on the grid, so they match the top
        key = name + side
        parts = {
            "top": src.crop((cx0, 0, cx1, top)),
            "mid": src.crop((cx0, mid0, cx1, mid0 + ppc)),
            "bot": src.crop((cx0, bot - (bot - top) % ppc, cx1, h)),
        }
        info = {"w": (cx1 - cx0) // 2, "paper": [(x0 - cx0) // 2, (x1 - cx0) // 2]}
        for part, im in parts.items():
            if part != "mid":
                im = feather(
                    im, 12, 12 if part == "bot" else 0, 12 if part == "top" else 0
                )
            else:
                im = feather(im, 12, 0, 0)
            im = brighten(half(im), 1.08)
            save(im, f"{key}-{part}")
            info[part] = im.height
        out["parts"][side or "page"] = info
    return out


def cut_monitor(src, m):
    """The bezel, as a frame for border-image, and the stand below it."""
    w, h = m["w"], m["h"]
    px0, py0, px1, py1 = pct(m["panel"], w, h)
    sx0, sy0, sx1, sy1 = pct(m["screen"], w, h)
    bezel = src.crop((px0, py0, px1, py1))
    save(half(bezel), "monitor-bezel")
    glass = src.crop((sx0, sy0, sx1, sy1)).convert("RGB")
    save(
        glass.resize((glass.width // 3, glass.height // 3), Image.LANCZOS),
        "monitor-glass",
        opaque=True,
    )
    stand = feather(src.crop((0, py1 - 4, w, h)), 40, 30, 0)
    save(half(stand), "monitor-stand")
    return {
        "bezel": [
            (sy0 - py0) // 2,
            (px1 - sx1) // 2,
            (py1 - sy1) // 2,
            (sx0 - px0) // 2,
        ],
        "bezelSize": [(px1 - px0) // 2, (py1 - py0) // 2],
        "stand": [w // 2, (h - py1 + 4) // 2],
        "panelX": [round(px0 / w * 100, 3), round(px1 / w * 100, 3)],
    }


def js_value(v, depth=0):
    """`v` as JavaScript in the repo's style (standard): single quotes, keys
    unquoted where they can be, two-space indents and short number lists on one line."""
    pad, inner = "  " * depth, "  " * (depth + 1)
    if isinstance(v, dict):
        if not v:
            return "{}"
        items = []
        for k in sorted(v):
            key = k if re.fullmatch(r"[A-Za-z_$][\w$]*", k) else js_value(k)
            items.append(f"{inner}{key}: {js_value(v[k], depth + 1)}")
        return "{\n" + ",\n".join(items) + "\n" + pad + "}"
    if isinstance(v, list | tuple):
        if all(isinstance(x, int | float) for x in v):
            return "[" + ", ".join(js_value(x) for x in v) + "]"
        return (
            "[\n"
            + ",\n".join(inner + js_value(x, depth + 1) for x in v)
            + "\n"
            + pad
            + "]"
        )
    if isinstance(v, str):
        return "'" + v.replace("\\", "\\\\").replace("'", "\\'") + "'"
    if isinstance(v, bool):
        return "true" if v else "false"
    if v is None:
        return "null"
    return json.dumps(v)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", type=int, default=96)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--post-only", action="store_true")
    a = ap.parse_args()
    os.makedirs(RAW, exist_ok=True)
    meta = {}
    if os.path.exists(META):
        with open(META) as f:
            meta = json.load(f)
    if not a.post_only:
        subprocess.run(
            [sys.executable, os.path.join(HERE, "textures.py")],
            check=True,
            env=dict(os.environ, ART_TEX=os.path.join(HERE, "build", "tex")),
        )
        for name, args, ppc, weight in JOBS:
            if a.only and name not in a.only:
                continue
            print("rendering", name, flush=True)
            meta[name] = render(name, args, ppc, weight, a.samples)
            with open(META, "w") as f:
                json.dump(meta, f, indent=1)
    art = post(meta)
    grunge()
    with open(JS, "w") as f:
        f.write(
            "// Measurements of the lab pictures in static/img/lab, written by art/render_all.py.\n"
        )
        f.write(
            "// Bench pieces: size in cm, where the bench surface falls (percent of the picture),\n"
        )
        f.write(
            "// and the rectangles of their controls (left, top, width, height in percent).\n"
        )
        f.write("export const ART = " + js_value(art) + "\n")
    print("wrote", JS)


if __name__ == "__main__":
    main()
