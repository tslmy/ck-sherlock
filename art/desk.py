"""The lab notebook, the printed review report and the sticky notes, seen from
straight above on a transparent background (the desk is a shadow catcher).

usage: python desk.py MODE OUT.png SAMPLES PPC
  MODE: notebook | report | sticky-orange | sticky-yellow | sticky-pink
  PPC:  image pixels per centimetre (a whole number, so the 1 cm bands that
        render_all.py cuts out of the pages repeat without a seam)
The last line printed is META {...} with the image size and, in percent of
the image, where each page, the report and the sticky note lie.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
MODE, OUT, SAMPLES, PPC = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
from lib import *
from mathutils import Matrix

ZP = [lambda x: 0.0]

catcher = plane("desk", 400, 300, pmat("catch", (0.5, 0.5, 0.5)), (0, 0, 0), (0, 0, 0))
catcher.is_shadow_catcher = True


def grid_mesh(name, w, h, nx, ny, zf, mat, loc, rot=0.0, flip_u=False):
    """w x h sheet, x from 0..w (or 0..-w), z = zf(u, v) in cm; UVs 0..1"""
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new()
    vs = {}
    for i in range(nx + 1):
        for j in range(ny + 1):
            u, v = i / nx, j / ny
            vs[i, j] = bm.verts.new((u * w, (v - 0.5) * h, zf(u, v)))
    for i in range(nx):
        for j in range(ny):
            f = bm.faces.new((vs[i, j], vs[i + 1, j], vs[i + 1, j + 1], vs[i, j + 1]))
            for l, (a, b) in zip(
                f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            ):
                uu = a / nx
                l[uvl].uv = (1 - uu if flip_u else uu, b / ny)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = obj(name, me, mat, loc)
    o.rotation_euler = (0, 0, rot)
    for p in me.polygons:
        p.use_smooth = True
    return o


# --- notebook (spine at nb_x, 0) ---
PW, PH = 20.0, 27.0
OVL: dict[str, list] = {}


def notebook(nx0, ny0):
    cloth = img_mat("cloth", "nb-cloth", rough=0.75)
    edge = img_mat("edges", "nb-edges", rough=0.8)
    # hard covers lying flat, slightly larger than the pages, and the spine strip
    for s in (-1, 1):
        box(
            f"cover{s}",
            (PW + 0.7, PH + 1.0, 0.32),
            cloth,
            (nx0 + s * (PW + 0.7) / 2 + s * 0.25, ny0, 0.16),
            bevel=0.12,
        )
    box("spine", (1.4, PH + 1.0, 0.2), cloth, (nx0, ny0, 0.1), bevel=0.08)
    # page block under each page: sloping toward the gutter
    stack = 0.75

    def zp(d):  # height of the top page at distance d (cm) from the spine
        return (
            0.32
            + stack * (1 - math.exp(-d / 1.1))
            + 0.22 * math.sin(math.pi * min(d, PW) / PW)
            - 0.03 * (d / PW)
        )

    for s, side in ((-1, "L"), (1, "R")):
        pm = img_mat("page" + side, "nb-page-" + side, rough=0.9)
        o = grid_mesh(
            "page" + side,
            s * PW,
            PH,
            60,
            2,
            lambda u, v: zp(u * PW),
            pm,
            (nx0, ny0, 0),
            flip_u=s < 0,
        )
        if s < 0:
            for f in o.data.polygons:
                f.flip()
        # block side faces: an edge strip along the outer and bottom/top edges
        for k, yy in enumerate((-PH / 2, PH / 2)):
            bm = bmesh.new()
            uvl = bm.loops.layers.uv.new()
            n = 40
            top = [
                bm.verts.new((nx0 + s * PW * i / n, ny0 + yy, zp(PW * i / n)))
                for i in range(n + 1)
            ]
            bot = [
                bm.verts.new((nx0 + s * PW * i / n, ny0 + yy, 0.32))
                for i in range(n + 1)
            ]
            for i in range(n):
                f = bm.faces.new(
                    (bot[i], bot[i + 1], top[i + 1], top[i])
                    if (s > 0) == (k == 0)
                    else (top[i], top[i + 1], bot[i + 1], bot[i])
                )
                for l in f.loops:
                    l[uvl].uv = (l.vert.co.x / 20, (l.vert.co.z - 0.32) / 1.2)
            me = bpy.data.meshes.new("blk")
            bm.to_mesh(me)
            bm.free()
            obj(f"blk{s}{k}", me, edge)
        box(
            "blkout" + side,
            (0.02, PH, zp(PW) - 0.32),
            edge,
            (nx0 + s * PW, ny0, (zp(PW) + 0.32) / 2),
        )
        OVL["page" + side] = [nx0 + min(0, s * PW), ny0 - PH / 2, PW, PH, 0]
    # ribbon bookmark from the gutter over the bottom edge onto the bench
    rib = pmat("ribbon", (0.22, 0.015, 0.02), rough=0.6, coat=0.1)
    pts = [
        (nx0 + 0.3, ny0 - 6, zp(0.3) + 0.01),
        (nx0 + 0.4, ny0 - PH / 2, 0.55),
        (nx0 + 0.9, ny0 - PH / 2 - 1.2, 0.01),
        (nx0 + 2.2, ny0 - PH / 2 - 4.5, 0.01),
    ]
    bm = bmesh.new()
    for i in range(len(pts) - 1):
        a, b = Vector(pts[i]), Vector(pts[i + 1])
        d = b - a
        side_ = Vector((-d.y, d.x, 0)).normalized() * 0.22
        q = [
            bm.verts.new(a - side_),
            bm.verts.new(a + side_),
            bm.verts.new(b + side_),
            bm.verts.new(b - side_),
        ]
        bm.faces.new(q)
    me = bpy.data.meshes.new("rib")
    bm.to_mesh(me)
    bm.free()
    obj("ribbon", me, rib)
    # elastic closure band lying on the bench past the right cover
    band = pmat("band", (0.015, 0.015, 0.02), rough=0.6)
    box("band", (0.7, PH + 1.0, 0.12), band, (nx0 + PW + 0.95, ny0, 0.38))
    ZP[0] = lambda x: zp(abs(x - nx0))
    return zp


def sticky(key, color, cx, cy, ang, z, size=6.2):
    m = img_mat("st_" + key, "sticky-" + color, rough=0.8)
    # flat glued strip at top, free part curling up slightly at the bottom
    o = grid_mesh(
        "st_" + key,
        size,
        size,
        12,
        16,
        lambda u, v: ZP[0](cx - size / 2 + u * size) + 0.04 + 0.16 * (1 - v) ** 2.2,
        m,
        (0, 0, 0),
    )
    o.data.transform(Matrix.Translation((-size / 2, 0, 0)))
    # rotate uv: grid_mesh puts v along y; fine
    o.location = (cx, cy, 0)
    o.rotation_euler = (0, 0, math.radians(ang))
    OVL[key] = [cx - size / 2, cy - size / 2, size, size, ang]


def report(cx, cy, ang):
    RW, RH = 21.0, 29.7
    m = img_mat("rep", "report-paper", rough=0.85)
    o = grid_mesh(
        "report",
        RW,
        RH,
        30,
        30,
        lambda u, v: 0.03 + 0.12 * (u - 0.5) ** 2,
        m,
        (0, 0, 0),
    )
    o.data.transform(Matrix.Translation((-RW / 2, 0, 0)))
    o.location = (cx, cy, 0)
    o.rotation_euler = (0, 0, math.radians(ang))
    # second sheet peeking underneath
    o2 = grid_mesh("report2", RW, RH, 2, 2, lambda u, v: 0.015, m, (0, 0, 0))
    o2.data.transform(Matrix.Translation((-RW / 2, 0, 0)))
    o2.location = (cx + 0.35, cy - 0.45, 0)
    o2.rotation_euler = (0, 0, math.radians(ang))
    # binder clip at the top centre
    clipm = pmat("clip", (0.02, 0.02, 0.025), rough=0.3, coat=0.4)
    a = math.radians(ang)
    ux, uy = math.cos(a), math.sin(a)
    vx, vy = -uy, ux
    tx, ty = cx + vx * (RH / 2 - 1.0), cy + vy * (RH / 2 - 1.0)
    b = box("clipbody", (5.0, 2.6, 0.9), clipm, (tx, ty, 0.5), bevel=0.35)
    b.rotation_euler = (0, 0, a)
    for s in (-1, 1):
        lx, ly = tx + ux * s * 1.6, ty + uy * s * 1.6
        bm = bmesh.new()
        bmesh.ops.create_circle(bm, cap_ends=False, radius=0.09, segments=12)
        me = bpy.data.meshes.new("h")
        bm.to_mesh(me)
        bm.free()
        cv = bpy.data.curves.new("hc", "CURVE")
        cv.dimensions = "3D"
        cv.bevel_depth = 0.09
        cv.bevel_resolution = 4
        sp = cv.splines.new("POLY")
        P_ = [(0, -0.6, 0.95), (0, 1.5, 1.6), (0, 4.0, 1.25), (0, 4.6, 1.1)]
        sp.points.add(len(P_) - 1)
        for i, p in enumerate(P_):
            _x, y, zz = p
            sp.points[i].co = (lx + vx * y, ly + vy * y, zz, 1)
        oc = bpy.data.objects.new(f"handle{s}", cv)
        col.objects.link(oc)
        oc.data.materials.append(CHROME)
    OVL["report"] = [cx - RW / 2, cy - RH / 2, RW, RH, ang]


def pen(x, y, ang):
    bm_ = pmat("penbody", (0.03, 0.035, 0.05), rough=0.3, coat=0.5)
    cyl(
        "pen",
        0.48,
        14.0,
        bm_,
        (x, y, 0.5),
        rot=(0, math.radians(90), math.radians(ang)),
        seg=32,
        bevel=0.2,
    )
    cyl(
        "pentip",
        0.3,
        1.4,
        CHROME,
        (
            x + 7.4 * math.cos(math.radians(ang)),
            y + 7.4 * math.sin(math.radians(ang)),
            0.5,
        ),
        rot=(0, math.radians(90), math.radians(ang)),
        seg=24,
    )
    clip = box(
        "penclip",
        (6.0, 0.28, 0.12),
        CHROME,
        (
            x - 3.6 * math.cos(math.radians(ang)),
            y - 3.6 * math.sin(math.radians(ang)),
            1.02,
        ),
    )
    clip.rotation_euler = (0, 0, math.radians(ang))


if MODE == "notebook":
    notebook(0, 0)
    fx0, fx1, fy0, fy1 = -22.5, 22.5, -19.0, 15.0
elif MODE == "report":
    report(0, 0, 0)
    fx0, fx1, fy0, fy1 = -12.5, 13.0, -16.5, 19.5
else:
    ZP[0] = lambda x: 0.0
    sticky(MODE, MODE.split("-")[1], 0, 0, 0, 0)
    fx0, fx1, fy0, fy1 = -4.4, 4.4, -4.6, 4.2

# lights: a soft overhead panel only, so light doesn't change down the page
area("panel", 160, 160, 40000, (0, 0, 140))
world("studio", 0.22)
W, H = round((fx1 - fx0) * PPC), round((fy1 - fy0) * PPC)
cam = bpy.data.cameras.new("cam")
cam.type = "ORTHO"
cam.sensor_fit = "HORIZONTAL"
cam.ortho_scale = W / PPC
cam.clip_start = 1
cam.clip_end = 500
co = bpy.data.objects.new("cam", cam)
col.objects.link(co)
sc.camera = co
co.location = (fx0 + W / PPC / 2, fy0 + H / PPC / 2, 200)
co.rotation_euler = (0, 0, 0)
setup_render(W, H, OUT, SAMPLES)
sc.render.film_transparent = True
vw, vh = W / PPC, H / PPC
X0, Y1 = co.location.x - vw / 2, co.location.y + vh / 2
out = {}
for k, (x, y, w, h, a) in OVL.items():
    out[k] = [
        round((x - X0) / vw * 100, 3),
        round((Y1 - (y + h)) / vh * 100, 3),
        round(w / vw * 100, 3),
        round(h / vh * 100, 3),
        a,
    ]
print("META " + json.dumps({"item": MODE, "w": W, "h": H, "ppc": PPC, "rects": out}))
render_still(SAMPLES)
