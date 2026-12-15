"""Shared helpers for the Kinetective lab renders (Blender as a Python module, Cycles).

Units are centimetres; the front of the bench faces -Y and up is +Z. Textures
come from textures.py (written to ART_TEX, default build/tex next to this file)
and the HDRI lighting from hdri/ (CC0, from @pmndrs/assets).
"""

import itertools
import math
import os

import bpy

# isort: split
# bmesh, bpy_extras and mathutils only exist once bpy is loaded.
import bmesh
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
T = os.environ.get("ART_TEX", os.path.join(HERE, "build", "tex")) + "/"
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
col = sc.collection


# ---------------------------------------------------------------- helpers
def chaikin(pts, it=2, keep=()):
    for _ in range(it):
        out = [pts[0]]
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            if i in keep or (i + 1) in keep and False:
                out.append(b)
                continue
            out.append((a[0] * 0.75 + b[0] * 0.25, a[1] * 0.75 + b[1] * 0.25))
            out.append((a[0] * 0.25 + b[0] * 0.75, a[1] * 0.25 + b[1] * 0.75))
        out.append(pts[-1])
        pts = out
    return pts


def obj(name, me, mat=None, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    o.location = loc
    if mat:
        o.data.materials.append(mat)
    return o


def smooth(o, angle=40):
    for p in o.data.polygons:
        p.use_smooth = True
    m = o.modifiers.new("es", "EDGE_SPLIT")
    m.split_angle = math.radians(angle)
    m.use_edge_sharp = False
    return o


def lathe(name, prof, mat, loc=(0, 0, 0), seg=96, sm=2, angle=40, uv=False):
    """prof: list of (r, z). Points with r==0 collapse to the axis."""
    if sm:
        prof = chaikin(prof, sm)
    bm = bmesh.new()
    rings = []
    for r, z in prof:
        if r <= 1e-6:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append(
                [
                    bm.verts.new(
                        (
                            r * math.cos(2 * math.pi * k / seg),
                            r * math.sin(2 * math.pi * k / seg),
                            z,
                        )
                    )
                    for k in range(seg)
                ]
            )
    for a, b in itertools.pairwise(rings):
        if len(a) == 1 and len(b) == 1:
            continue
        if len(a) == 1:
            for k in range(seg):
                bm.faces.new((a[0], b[k], b[(k + 1) % seg]))
        elif len(b) == 1:
            for k in range(seg):
                bm.faces.new((a[k], b[0], a[(k + 1) % seg]))
        else:
            for k in range(seg):
                bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return smooth(obj(name, me, mat, loc), angle)


def vessel(name, outer, wall, mat, loc=(0, 0, 0), seg=96, sm=2):
    """outer: (r,z) from axis bottom up to lip; inner wall offset inward by `wall`."""
    o = chaikin(outer, sm)
    inner = []
    for r, z in reversed(o):
        inner.append(
            (max(r - wall, 0.0), z + (wall if r < 1e-6 or z < o[0][1] + wall else 0))
        )
    # inner bottom sits `wall` above outer bottom
    z0 = o[0][1]
    inner = [(r, max(z, z0 + wall)) for (r, z) in inner]
    lipr, lipz = o[-1]
    prof = o + [(lipr - wall * 0.5, lipz + wall * 0.15)] + inner
    return lathe(name, prof, mat, loc, seg, sm=0)


def box(name, size, mat, loc, bevel=0.0, seg=3):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = obj(name, me, mat, loc)
    if bevel:
        m = o.modifiers.new("bv", "BEVEL")
        m.width = bevel
        m.segments = seg
        m.limit_method = "NONE"
        for p in o.data.polygons:
            p.use_smooth = True
        o.modifiers.new("ws", "WEIGHTED_NORMAL")
    return o


def cyl(name, r, h, mat, loc, rot=(0, 0, 0), seg=64, bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=r, depth=h
    )
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = obj(name, me, mat, loc)
    o.rotation_euler = rot
    for p in o.data.polygons:
        p.use_smooth = True
    m = o.modifiers.new("es", "EDGE_SPLIT")
    m.split_angle = math.radians(35)
    if bevel:
        b = o.modifiers.new("bv", "BEVEL")
        b.width = bevel
        b.segments = 3
        b.limit_method = "ANGLE"
        o.modifiers.move(1, 0)
    return o


def wrap(name, r, zc, h, width, img, loc, ang0=-math.pi / 2, seg=48):
    """curved label patch on a cylinder of radius r, centred toward -Y."""
    span = width / r
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new()
    vs = []
    for i in range(seg + 1):
        a = ang0 - span / 2 + span * i / seg
        vs.append(
            (
                bm.verts.new((r * math.cos(a), r * math.sin(a), zc - h / 2)),
                bm.verts.new((r * math.cos(a), r * math.sin(a), zc + h / 2)),
                i / seg,
            )
        )
    for (a0, a1, u0), (b0, b1, u1) in itertools.pairwise(vs):
        f = bm.faces.new((a0, b0, b1, a1))
        for l, uv in zip(f.loops, [(u0, 0), (u1, 0), (u1, 1), (u0, 1)]):
            l[uvl].uv = uv
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = obj(name, me, img_mat(name, img, rough=0.55), loc)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def disc(name, R, mat, loc, seg=64):
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new()
    vs = [
        bm.verts.new(
            (
                R * math.cos(2 * math.pi * k / seg),
                0,
                R * math.sin(2 * math.pi * k / seg),
            )
        )
        for k in range(seg)
    ]
    f = bm.faces.new(list(reversed(vs)))
    for l in f.loops:
        l[uvl].uv = (l.vert.co.x / (2 * R) + 0.5, l.vert.co.z / (2 * R) + 0.5)
    bm.normal_update()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return obj(name, me, mat, loc)


def plane(name, w, h, mat, loc, rot):
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new()
    vs = [
        bm.verts.new((x * w / 2, y * h / 2, 0))
        for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]
    f = bm.faces.new(vs)
    for l, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        l[uvl].uv = uv
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = obj(name, me, mat, loc)
    o.rotation_euler = rot
    return o


def parent(children, x, y=0, z=0):
    e = bpy.data.objects.new("grp", None)
    col.objects.link(e)
    e.location = (x, y, z)
    for c in children:
        c.parent = e
    return e


# ---------------------------------------------------------------- materials
def pmat(
    name,
    color=(0.8, 0.8, 0.8),
    metal=0.0,
    rough=0.5,
    coat=0.0,
    coat_r=0.03,
    trans=0.0,
    ior=1.45,
    emit=None,
    estr=0.0,
    alpha=1.0,
):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    b.inputs["IOR"].default_value = ior
    b.inputs["Transmission Weight"].default_value = trans
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = coat_r
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = estr
    return m


def add_noise_rough(m, base, amt, scale=6.0, bump=0.0, bscale=40.0):
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = 8
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = base - amt
    mr.inputs["To Max"].default_value = base + amt
    nt.links.new(n.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    if bump:
        n2 = nt.nodes.new("ShaderNodeTexNoise")
        n2.inputs["Scale"].default_value = bscale
        n2.inputs["Detail"].default_value = 12
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = 0.02
        nt.links.new(n2.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def img_mat(name, img, rough=0.5, emit=0.0, coat=0.0):
    m = pmat(name, rough=rough, coat=coat)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(T + img + ".png")
    t.interpolation = "Cubic"
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    if emit:
        nt.links.new(t.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emit
    return m


def volume_mat(name, color, density, absorb=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    out = nt.nodes["Material Output"]
    v = nt.nodes.new("ShaderNodeVolumePrincipled")
    v.inputs["Color"].default_value = (*color, 1)
    v.inputs["Density"].default_value = density
    if absorb:
        v.inputs["Absorption Color"].default_value = (*absorb, 1)
    nt.links.new(v.outputs["Volume"], out.inputs["Volume"])
    return m


def absorb_mat(name, color, density):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    out = nt.nodes["Material Output"]
    v = nt.nodes.new("ShaderNodeVolumeAbsorption")
    v.inputs["Color"].default_value = (*color, 1)
    v.inputs["Density"].default_value = density
    nt.links.new(v.outputs["Volume"], out.inputs["Volume"])
    return m


def liquid_mat(name, absorb, density):
    m = pmat(name, color=(1, 1, 1), rough=0.0, trans=1.0, ior=1.33)
    nt = m.node_tree
    out = nt.nodes["Material Output"]
    v = nt.nodes.new("ShaderNodeVolumeAbsorption")
    v.inputs["Color"].default_value = (*absorb, 1)
    v.inputs["Density"].default_value = density
    nt.links.new(v.outputs["Volume"], out.inputs["Volume"])
    return m


GLASS = pmat("glass", (1, 1, 1), rough=0.0, trans=1.0, ior=1.47)
AMBER = pmat("amber", (0.62, 0.30, 0.09), rough=0.02, trans=1.0, ior=1.5)
STEEL = add_noise_rough(
    pmat("steel", (0.78, 0.79, 0.80), metal=1, rough=0.18), 0.18, 0.06, 30
)
CHROME = pmat("chrome", (0.9, 0.9, 0.92), metal=1, rough=0.06)
BRASS = add_noise_rough(
    pmat("brass", (0.82, 0.62, 0.30), metal=1, rough=0.25), 0.25, 0.07, 25
)
BLACKPL = pmat("blackpl", (0.02, 0.02, 0.022), rough=0.35, coat=0.3)
RUBBER = pmat("rubber", (0.03, 0.03, 0.03), rough=0.7)
WHITEPL = add_noise_rough(
    pmat("whitepl", (0.86, 0.86, 0.84), rough=0.38, coat=0.2), 0.38, 0.08, 12
)
SEPTUM = pmat("septum", (0.85, 0.80, 0.72), rough=0.6)
CAPRED = pmat("capblk", (0.04, 0.04, 0.045), rough=0.45)


def setup_render(W, H, OUT, samples, agx_look="AgX - Medium High Contrast"):
    r = sc.render
    r.engine = "CYCLES"
    r.resolution_x = W
    r.resolution_y = H
    r.resolution_percentage = 100
    cy = sc.cycles
    cy.device = "CPU"
    cy.samples = samples
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.02
    cy.use_denoising = os.environ.get("NODENOISE") is None
    cy.denoiser = "OPENIMAGEDENOISE"
    cy.denoising_prefilter = "FAST"
    cy.denoising_quality = "BALANCED"
    cy.max_bounces = 16
    cy.transmission_bounces = 16
    cy.glossy_bounces = 8
    cy.volume_bounces = 2
    cy.transparent_max_bounces = 16
    cy.caustics_reflective = False
    cy.caustics_refractive = False
    cy.blur_glossy = 1.0
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = agx_look
    r.image_settings.file_format = "PNG"
    r.filepath = OUT
    return r


def world(hdri="lab", strength=0.6):
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    et = nt.nodes.new("ShaderNodeTexEnvironment")
    et.image = bpy.data.images.load(os.path.join(HERE, "hdri", f"{hdri}.exr"))
    nt.links.new(et.outputs["Color"], nt.nodes["Background"].inputs["Color"])
    nt.nodes["Background"].inputs["Strength"].default_value = strength


def area(name, size, size_y, energy, loc, rot=(0, 0, 0), color=(1, 0.98, 0.95)):
    L = bpy.data.lights.new(name, "AREA")
    L.shape = "RECTANGLE"
    L.size = size
    L.size_y = size_y
    L.energy = energy
    L.color = color
    o = bpy.data.objects.new(name, L)
    col.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    return o


def proj_pt(cam, p):
    v = world_to_camera_view(sc, cam, Vector(p))
    return (v.x * 100, (1 - v.y) * 100)


def proj_rect(cam, pts):
    """percent bbox (left, top, width, height) of 3D points in the camera image"""
    xy = [proj_pt(cam, p) for p in pts]
    xs = [a for a, b in xy]
    ys = [b for a, b in xy]
    return [
        round(min(xs), 3),
        round(min(ys), 3),
        round(max(xs) - min(xs), 3),
        round(max(ys) - min(ys), 3),
    ]


def render_still(SAMPLES):
    if os.environ.get("BORDER"):
        x0, y0, x1, y1 = map(float, os.environ["BORDER"].split(","))
        r = sc.render
        r.use_border = True
        r.use_crop_to_border = True
        r.border_min_x, r.border_min_y, r.border_max_x, r.border_max_y = x0, y0, x1, y1
    if SAMPLES > 0:
        bpy.ops.render.render(write_still=True)
