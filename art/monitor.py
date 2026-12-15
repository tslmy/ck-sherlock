"""The lab computer's monitor, seen straight on, with a dark glossy screen and a
transparent background (the page draws the shadow under the stand). render_all.py cuts the
bezel out as a frame the page stretches around the analyzer app, and the stand
as a picture under it.

usage: python monitor.py OUT.png W SAMPLES
The last line printed is META {...}: the image size and, in percent of the
image, the screen and the panel's outer edge.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
OUT, W, SAMPLES = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
H = round(W * 0.86)
from lib import *

PORT = False
sw, sh = (61.0, 34.3) if not PORT else (34.3, 61.0)  # 27-inch panel
bez, chin = 0.9, 1.6
cz = 30.0 if not PORT else 41.0
TILT = 0.0  # screen centre height above desk
BODY = add_noise_rough(
    pmat("mbody", (0.035, 0.036, 0.04), rough=0.38, coat=0.1), 0.38, 0.06, 18
)
SCREEN = pmat("screen", (0.004, 0.004, 0.005), rough=0.06, coat=1.0, coat_r=0.02)
# monitor: thin slab with a slightly thicker back housing, glossy black glass screen
bw, bh = sw + 2 * bez, sh + bez + chin
pv0 = set(bpy.data.objects)
box("panel", (bw, 1.4, bh), BODY, (0, 0.7, cz - (chin - bez) / 2), bevel=0.35)
box("back", (bw * 0.62, 3.2, bh * 0.55), BODY, (0, 2.6, cz - 2), bevel=1.2)
plane("screen", sw, sh, SCREEN, (0, -0.02, cz), (math.pi / 2, 0, 0))
cyl(
    "logo",
    0.5,
    0.05,
    pmat("logo", (0.5, 0.5, 0.52), metal=1, rough=0.3),
    (0, -0.03, cz - sh / 2 - chin / 2 - 0.05),
    rot=(math.pi / 2, 0, 0),
    seg=24,
)
led = pmat("pled", (0.2, 0.9, 0.4), emit=(0.3, 1, 0.45), estr=8)
cyl(
    "pled",
    0.12,
    0.05,
    led,
    (bw / 2 - 2.0, -0.03, cz - sh / 2 - chin / 2 - 0.05),
    rot=(math.pi / 2, 0, 0),
    seg=12,
)
pivot = bpy.data.objects.new("pivot", None)
col.objects.link(pivot)
pivot.location = (0, 0, cz)
for o_ in set(bpy.data.objects) - pv0 - {pivot}:
    o_.parent = pivot
    o_.location = o_.location - Vector((0, 0, cz))
pivot.rotation_euler = (-TILT, 0, 0)
# stand: neck and flat foot
neck_h = cz - bh / 2 + (chin - bez) / 2 - 2
box(
    "neck",
    (6.5, 2.2, neck_h + 8),
    pmat("neck", (0.55, 0.56, 0.58), metal=0.8, rough=0.32),
    (0, 5.2, (neck_h + 8) / 2),
    bevel=0.4,
)
box(
    "foot",
    (24, 18, 1.0),
    pmat("foot", (0.55, 0.56, 0.58), metal=0.8, rough=0.32),
    (0, 6.5, 0.5),
    bevel=0.4,
)
# lighting: ceiling panel, window fill, faint screen glow
area("ceiling", 160, 80, 220000, (0, -30, 160), (0, 0, 0))
area(
    "win",
    120,
    80,
    60000,
    (-140, -60, 70),
    (math.radians(80), 0, math.radians(-60)),
    color=(0.95, 0.97, 1.0),
)
area(
    "glow",
    sw,
    sh,
    1200,
    (0, -0.5, cz),
    (math.radians(90), 0, 0),
    color=(0.85, 0.9, 1.0),
)
world("lab", 0.5)
# camera straight at the screen so it stays a rectangle
fov = 30
cam = bpy.data.cameras.new("cam")
cam.sensor_fit = "HORIZONTAL" if W >= H else "VERTICAL"
cam.lens_unit = "FOV"
need_w = bw + 8
need_h = need_w * H / W
d = (
    (need_w / 2) / math.tan(math.radians(fov / 2))
    if W >= H
    else (need_h / 2) / math.tan(math.radians(fov / 2))
)
cam.angle = math.radians(fov)
cam.clip_start = 1
cam.clip_end = 5000
cam.dof.use_dof = True
cam.dof.aperture_fstop = 4.0
cam.dof.focus_distance = d
co = bpy.data.objects.new("cam", cam)
col.objects.link(co)
sc.camera = co
co.location = (0, -d * math.cos(TILT), cz + d * math.sin(TILT))
co.rotation_euler = (math.radians(90) - TILT, 0, 0)
# shift so the screen sits in the upper part of the frame (keyboard visible below)
cam.shift_y = 0.03
setup_render(W, H, OUT, SAMPLES)
sc.render.film_transparent = True
bpy.context.view_layer.update()
scr = bpy.data.objects["screen"]
pan = bpy.data.objects["panel"]
print(
    "META "
    + json.dumps(
        {
            "item": "monitor",
            "w": W,
            "h": H,
            "screen": proj_rect(
                co, [scr.matrix_world @ v.co for v in scr.data.vertices]
            ),
            "panel": proj_rect(
                co, [pan.matrix_world @ Vector(c) for c in pan.bound_box]
            ),
        }
    )
)
render_still(SAMPLES)
