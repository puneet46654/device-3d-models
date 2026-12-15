"""Shared modelling kit. All modelling is in millimetres; export scales to metres.

Panel-local frame: u = right, v = up, w = outward, as seen when facing the panel.
"""
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

FONT_DIR = "C:/Windows/Fonts/"
_fonts = {}
MATS = {}
GROUPS = {}


# ---------------------------------------------------------------- scene / materials
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear()
    GROUPS.clear()
    _fonts.clear()


def grain_image(name, size=1024, low=0.04, high=0.35, strength=1.0, seed=1):
    """Tileable fine-grain normal map (powder coat / moulded plastic)."""
    rng = np.random.default_rng(seed)
    f = np.fft.fft2(rng.standard_normal((size, size)))
    fx = np.fft.fftfreq(size)[:, None]
    fy = np.fft.fftfreq(size)[None, :]
    r = np.sqrt(fx * fx + fy * fy)
    h = np.real(np.fft.ifft2(f * np.exp(-((r / high) ** 2)) * (1 - np.exp(-((r / low) ** 2)))))
    h /= h.std()
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5 * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5 * strength
    n = np.dstack([-dx, -dy, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    px = np.ones((size, size, 4), np.float32)
    px[..., :3] = n * 0.5 + 0.5
    img = bpy.data.images.new(name, size, size, alpha=False)
    img.colorspace_settings.name = "Non-Color"
    img.pixels.foreach_set(px.ravel())
    img.pack()
    return img


def mat(name, color, metal=0.0, rough=0.5, emit=None, emit_strength=1.0, grain=None, grain_amt=1.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if coat:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.15
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = emit_strength
    if grain:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = grain
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = grain_amt
        nt.links.new(t.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    MATS[name] = m
    return m


# ---------------------------------------------------------------- object plumbing
def _link(me, name, material):
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if material:
        me.materials.append(MATS[material])
    return o


def from_bm(bm, name, material):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return _link(me, name, material)


def bake(o):
    """Apply all modifiers."""
    bpy.context.view_layer.update()
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = bpy.data.meshes.new_from_object(ev)
    o.modifiers.clear()
    old = o.data
    o.data = me
    bpy.data.meshes.remove(old)
    return o


def remove(o):
    me = o.data
    bpy.data.objects.remove(o)
    if me.users == 0:
        bpy.data.meshes.remove(me)


def join(objs, name):
    objs = [o for o in objs if o]
    if len(objs) > 1:
        with bpy.context.temp_override(active_object=objs[0], object=objs[0],
                                       selected_objects=objs, selected_editable_objects=objs):
            bpy.ops.object.join()
    objs[0].name = name
    return objs[0]


def cut(o, cutters, delete=True):
    """Boolean-subtract a list of cutters (joined first; they must not overlap each other)."""
    if not cutters:
        return o
    before = [tuple(round(c, 3) for c in b) for b in o.bound_box]
    c = join(list(cutters), "cutter")
    md = o.modifiers.new("cut", "BOOLEAN")
    md.operation = "DIFFERENCE"
    md.solver = "EXACT"
    md.object = c
    bake(o)
    if not o.data.polygons or any(abs(p - q) > 8 for a, b in zip(before, o.bound_box) for p, q in zip(a, b)):
        raise RuntimeError(f"boolean cut destroyed {o.name}: check for touching or overlapping cutters")
    if delete:
        remove(c)
    return o


def bevel(o, width=0.3, seg=3, angle=32, clamp=True):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.3), verts=bm.verts, edges=bm.edges)
    bm.to_mesh(o.data)
    bm.free()
    md = o.modifiers.new("bev", "BEVEL")
    md.width = width
    md.segments = seg
    md.limit_method = "ANGLE"
    md.angle_limit = math.radians(angle)
    md.use_clamp_overlap = clamp
    md.miter_outer = "MITER_ARC"
    md.harden_normals = True
    for p in o.data.polygons:
        p.use_smooth = True
    bake(o)
    flatten_normals(o.data)
    retriangulate(o)
    o["hard"] = 1
    return o


def flatten_normals(me):
    """Give axis-aligned faces a constant normal so large cut panels shade perfectly flat."""
    n = np.empty(len(me.loops) * 3, np.float32)
    me.corner_normals.foreach_get("vector", n)
    n = n.reshape(-1, 3)
    for p in me.polygons:
        if max(abs(c) for c in p.normal) > 0.99999:
            n[p.loop_start:p.loop_start + p.loop_total] = p.normal
    me.normals_split_custom_set(n.tolist())


def retriangulate(o, min_verts=40):
    """Replace big flat n-gons (panels full of cut-outs) with constrained Delaunay triangles.

    Default n-gon tessellation makes slivers across these, which show up as creases.
    """
    me = o.data
    if not any(len(p.vertices) >= min_verts and max(abs(c) for c in p.normal) > .99999 for p in me.polygons):
        return
    verts = [v.co.copy() for v in me.vertices]
    nor = np.empty(len(me.loops) * 3, np.float32)
    me.corner_normals.foreach_get("vector", nor)
    nor = nor.reshape(-1, 3)
    faces, normals = [], []
    for p in me.polygons:
        idx = list(p.vertices)
        n = p.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        if len(idx) < min_verts or abs(n[ax]) <= .99999:
            faces.append(idx)
            normals += nor[p.loop_start:p.loop_start + p.loop_total].tolist()
            continue
        i0, i1 = [(1, 2), (2, 0), (0, 1)][ax]
        uniq = list(dict.fromkeys(idx))
        local = {g: i for i, g in enumerate(uniq)}
        pts = [Vector((verts[g][i0], verts[g][i1])) for g in uniq]
        edges = [(local[a], local[b]) for a, b in zip(idx, idx[1:] + idx[:1])]
        vo, _, fo, orig, _, _ = delaunay_2d_cdt(pts, edges, [], 0, 1e-6)
        A = np.array([pts[a] for a, _ in edges])
        B = np.array([pts[b] for _, b in edges])
        new, level = [], verts[uniq[0]][ax]
        base = len(verts)
        for q, s in zip(vo, orig):
            if s:
                new.append(uniq[s[0]])
            else:                                          # outlines that cross after bevelling
                c = Vector((0, 0, 0))
                c[i0], c[i1], c[ax] = q.x, q.y, level
                new.append(len(verts))
                verts.append(c)
        area, tris = 0.0, []
        for f in fo:
            q = [vo[i] for i in f]
            cx, cy = sum(v.x for v in q) / 3, sum(v.y for v in q) / 3
            up = (A[:, 1] > cy) != (B[:, 1] > cy)      # even-odd; doubled bridge edges cancel out
            with np.errstate(divide="ignore", invalid="ignore"):
                xs = A[:, 0] + (cy - A[:, 1]) * (B[:, 0] - A[:, 0]) / (B[:, 1] - A[:, 1])
            if not np.count_nonzero(up & (xs > cx)) % 2:
                continue
            t = [new[i] for i in f]
            s = (q[1] - q[0]).cross(q[2] - q[0])
            area += abs(s) / 2
            if s * n[ax] < 0:
                t.reverse()
            tris.append(t)
        if abs(area - p.area) > max(.05, p.area * 2e-3):
            print(f"kept n-gon on {o.name}: {area:.2f} vs {p.area:.2f}")
            del verts[base:]
            tris = [idx]
        faces += tris
        normals += [tuple(n)] * sum(len(t) for t in tris)
    new_me = bpy.data.meshes.new(me.name)
    new_me.from_pydata(verts, [], faces)
    for m in me.materials:
        new_me.materials.append(m)
    for p in new_me.polygons:
        p.use_smooth = True
    new_me.normals_split_custom_set(normals)
    o.data = new_me
    bpy.data.meshes.remove(me)


def rects(rs, w0, w1, material):
    """Many axis-aligned slabs [(u0, u1, v0, v1), ...] as one mesh."""
    bm = bmesh.new()
    for x0, x1, y0, y1 in rs:
        a = [bm.verts.new((x, y, w0)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        b = [bm.verts.new((v.co.x, v.co.y, w1)) for v in a]
        bm.faces.new(b)
        for i in range(4):
            bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]))
    return from_bm(bm, "rects", material)


def fillet(pts, radii, n=8):
    """Round the corners of a polygon; radii per vertex (0 keeps it sharp)."""
    out = []
    for i, p in enumerate(pts):
        r = radii[i]
        p, a, b = Vector(p), Vector(pts[i - 1]), Vector(pts[(i + 1) % len(pts)])
        if not r:
            out.append(tuple(p))
            continue
        d0, d1 = (a - p).normalized(), (b - p).normalized()
        half = d0.angle(d1) / 2
        t = r / math.tan(half)
        c = p + (d0 + d1).normalized() * (r / math.sin(half))
        a0 = math.atan2(*(p + d0 * t - c).yx)
        a1 = math.atan2(*(p + d1 * t - c).yx)
        d = math.atan2(math.sin(a1 - a0), math.cos(a1 - a0))
        out += [(c.x + r * math.cos(a0 + d * k / n), c.y + r * math.sin(a0 + d * k / n)) for k in range(n + 1)]
    return out


def sma(P, g, u, v, rp=False, length=4.4):
    """Gold SMA bulkhead jack; rp=True has the centre pin (RP-SMA)."""
    P.hole(circle(u, v, 3.35, 48), 4)
    prof = [(3.3, -2), (3.3, .5), (2.85, .6)]
    w = .7
    while w < length - .55:
        prof += [(3.18, w + .12), (3.18, w + .2), (2.88, w + .36)]
        w += .42
    prof += [(2.95, length - .25), (2.75, length), (2.35, length), (2.25, length - .2), (2.25, .6)]
    P.add(lathe(prof, u, v, "gold", 72), g)
    P.add(lathe([(2.26, length - 1.0), (.7, length - 1.0)], u, v, "ptfe", 48), g)
    if rp:
        P.add(lathe([(.7, length - 1), (.7, .8), (0, .8)], u, v, "void", 32), g)
        P.add(lathe([(.46, .8), (.46, length - 1.1), (.2, length - .7), (0, length - .68)], u, v, "gold", 28), g)
    else:
        P.add(lathe([(.7, length - 1), (.66, length - .8), (.36, length - .8), (.34, length - 2.6), (0, length - 2.6)], u, v, "gold", 32), g)


def finish(o, group, tile=24.0):
    """Shading + box-projected UVs, then file the object under a named part."""
    me = o.data
    if not o.get("hard"):
        for p in me.polygons:
            p.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(34))
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    n_l = len(me.loops)
    vi = np.empty(n_l, np.int32)
    me.loops.foreach_get("vertex_index", vi)
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    nor = np.empty(len(me.polygons) * 3, np.float32)
    me.polygons.foreach_get("normal", nor)
    tot = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("loop_total", tot)
    ax = np.repeat(np.abs(nor.reshape(-1, 3)).argmax(1), tot)
    p = co[vi] / tile
    res = np.where((ax == 0)[:, None], p[:, [1, 2]], np.where((ax == 1)[:, None], p[:, [0, 2]], p[:, [0, 1]]))
    uv.data.foreach_set("uv", res.astype(np.float32).ravel())
    GROUPS.setdefault(group, []).append(o)
    return o


# ---------------------------------------------------------------- primitives
def box(x0, x1, y0, y1, z0, z1, material=None, name="box"):
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        bm.faces.new([vs[i] for i in f])
    return from_bm(bm, name, material)


def prism(pts, w0, w1, material=None, name="prism"):
    """Polygon in (u, v), extruded along w."""
    bm = bmesh.new()
    a = [bm.verts.new((x, y, w0)) for x, y in pts]
    b = [bm.verts.new((x, y, w1)) for x, y in pts]
    n = len(pts)
    bm.faces.new(a)
    bm.faces.new(b)
    for i in range(n):
        bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    return from_bm(bm, name, material)


def tube(outer, inner, w0, w1, material=None, name="tube"):
    """Ring between two polygons with equal vertex counts, extruded along w."""
    bm = bmesh.new()
    n = len(outer)
    r = [[bm.verts.new((x, y, w)) for x, y in ps] for ps, w in ((outer, w0), (outer, w1), (inner, w1), (inner, w0))]
    for k in range(4):
        a, b = r[k], r[(k + 1) % 4]
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    return from_bm(bm, name, material)


def circle(cx, cy, r, n=48, a0=0.0):
    return [(cx + r * math.cos(a0 + 2 * math.pi * i / n), cy + r * math.sin(a0 + 2 * math.pi * i / n)) for i in range(n)]


def rrect(x0, x1, y0, y1, r, n=8):
    """Rounded rectangle; r may be a float or (bl, br, tr, tl)."""
    rs = (r,) * 4 if isinstance(r, (int, float)) else r
    pts = []
    for (cx, cy, sx, sy, a), rr in zip(((x0, y0, 1, 1, 180), (x1, y0, -1, 1, 270), (x1, y1, -1, -1, 0), (x0, y1, 1, -1, 90)), rs):
        for i in range(n + 1):
            t = math.radians(a + 90 * i / n)
            pts.append((cx + sx * rr + rr * math.cos(t), cy + sy * rr + rr * math.sin(t)))
    return pts


def cyl(cx, cy, r, w0, w1, material=None, n=48, name="cyl"):
    return prism(circle(cx, cy, r, n), w0, w1, material, name)


def lathe(profile, cx, cy, material=None, n=72, name="lathe"):
    """Revolve [(radius, w), ...] about the w axis at (cx, cy)."""
    bm = bmesh.new()
    rings = []
    for r, w in profile:
        if r < 1e-6:
            rings.append([bm.verts.new((cx, cy, w))])
        else:
            rings.append([bm.verts.new((x, y, w)) for x, y in circle(cx, cy, r, n)])
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            if len(a) == 1 and len(b) == 1:
                continue
            if len(a) == 1:
                bm.faces.new((a[0], b[i], b[j]))
            elif len(b) == 1:
                bm.faces.new((a[i], a[j], b[0]))
            else:
                bm.faces.new((a[i], a[j], b[j], b[i]))
    return from_bm(bm, name, material)


def text(s, u, v, size, material, font="arial.ttf", align="CENTER", w=0.0, depth=0.05, rot=0.0, shear=0.0, sx=1.0, spacing=1.0):
    """Lettering as real geometry. `size` is the cap height in mm."""
    if font not in _fonts:
        _fonts[font] = bpy.data.fonts.load(FONT_DIR + font)
    cu = bpy.data.curves.new("t", "FONT")
    cu.body = s
    cu.font = _fonts[font]
    cu.size = size / 0.70
    cu.align_x = align
    cu.align_y = "CENTER"
    cu.extrude = depth / 2
    cu.resolution_u = 6
    cu.shear = shear
    cu.space_character = spacing
    t = bpy.data.objects.new("t", cu)
    bpy.context.scene.collection.objects.link(t)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(t)
    bpy.data.curves.remove(cu)
    me.materials.clear()
    me.transform(Matrix.Translation((u, v, w + depth / 2)) @ Matrix.Rotation(rot, 4, "Z") @ Matrix.Scale(sx, 4, (1, 0, 0)))
    return _link(me, "text", material)


def stroke(pts, width, material, w=0.0, depth=0.05, closed=False):
    """Printed line: one thin slab per segment, with round joints."""
    out = []
    seq = list(pts) + ([pts[0]] if closed else [])
    for (x0, y0), (x1, y1) in zip(seq, seq[1:]):
        d = math.hypot(x1 - x0, y1 - y0)
        nx, ny = -(y1 - y0) / d * width / 2, (x1 - x0) / d * width / 2
        out.append(prism([(x0 + nx, y0 + ny), (x0 - nx, y0 - ny), (x1 - nx, y1 - ny), (x1 + nx, y1 + ny)], w, w + depth, material))
    for k, (x, y) in enumerate(seq[1:-1] if not closed else seq[1:]):
        out.append(cyl(x, y, width / 2, w, w + depth * (0.98 - 0.01 * (k % 3)), material, 12))
    return join(out, "stroke")


# ---------------------------------------------------------------- panel frames
def frame(origin, u, w):
    w, u = Vector(w), Vector(u)
    v = w.cross(u)
    return Matrix(((u.x, v.x, w.x, origin[0]), (u.y, v.y, w.y, origin[1]), (u.z, v.z, w.z, origin[2]), (0, 0, 0, 1)))


class Panel:
    """Collects parts and hole cutters in panel-local space."""

    def __init__(self, m):
        self.m = m
        self.cutters = []

    def hole(self, pts, depth=6.0):
        c = prism(pts, -depth, 1.0)
        c.data.transform(self.m)
        self.cutters.append(c)

    def add(self, o, group):
        o.data.transform(self.m)
        return finish(o, group)


# ---------------------------------------------------------------- connectors (panel-local)
def rj45(P, g, cu, cv, shielded=True, flip=False, body="plastic_black", leds=None, hole=True, depth=13.0):
    """flip=False: latch at the top. flip=True: latch at the bottom."""
    s = -1 if flip else 1
    W, H = (16.0, 13.2) if shielded else (15.2, 12.2)
    if hole:
        P.hole(rrect(cu - W / 2, cu + W / 2, cv - H / 2, cv + H / 2, 0.3, 2), 5)
    face = -0.25 if shielded else 0.12
    if shielded:
        t = 0.35
        P.add(tube(rrect(cu - W / 2 + .05, cu + W / 2 - .05, cv - H / 2 + .05, cv + H / 2 - .05, .3, 2),
                   rrect(cu - W / 2 + t, cu + W / 2 - t, cv - H / 2 + t, cv + H / 2 - t, .2, 2), -depth, 0.12, "metal_tin"), g)
        W, H = W - 2 * t, H - 2 * t
    blk = prism(rrect(cu - W / 2, cu + W / 2, cv - H / 2, cv + H / 2, .1, 2), -depth, face, body)
    a, b = 5.95, 3.4
    c0 = -0.9
    op = [(-a, c0 - b), (a, c0 - b), (a, c0 + b), (3.1, c0 + b), (3.1, c0 + b + 1.5), (1.7, c0 + b + 1.5), (1.7, c0 + b + 2.5),
          (-1.7, c0 + b + 2.5), (-1.7, c0 + b + 1.5), (-3.1, c0 + b + 1.5), (-3.1, c0 + b), (-a, c0 + b)]
    cut(blk, [prism([(cu + x, cv + s * y) for x, y in op], -depth + 1.2, 1)])
    bevel(blk, 0.18, 2)
    P.add(blk, g)
    # eight spring contacts, slanting from the back wall to the contact side
    for i in range(8):
        x = cu + (i - 3.5) * 1.02
        y0, y1 = cv + s * (c0 - b + 0.35), cv + s * (c0 + 1.5)
        bm = bmesh.new()
        hw = 0.23
        path = [(y0, -1.6), (y0 + s * .25, -2.2), (y1, -9.4), (y1 + s * .1, -depth + 1.1)]
        rows = []
        for y, w in path:
            rows.append([bm.verts.new((x + q * hw, y + s * r, w)) for q, r in ((-1, 0), (1, 0), (1, .28), (-1, .28))])
        for p, q in zip(rows, rows[1:]):
            for k in range(4):
                bm.faces.new((p[k], p[(k + 1) % 4], q[(k + 1) % 4], q[k]))
        bm.faces.new(rows[0])
        bm.faces.new(rows[-1])
        P.add(from_bm(bm, "pin", "gold"), g)
    if leds:
        for sx, m in zip((-1, 1), leds):
            x = cu + sx * 5.35
            o = prism(rrect(x - 1.5, x + 1.5, cv + s * 4.95 - .9, cv + s * 4.95 + .9, .2, 3), face - .3, face + .18, m)
            P.add(bevel(o, .12, 2), g)


def usb_a(P, g, cu, cv, tongue="usb_blue", flip=False, depth=12.0):
    s = -1 if flip else 1
    W, H, t = 13.2, 5.7, .32
    P.hole(rrect(cu - W / 2 - .15, cu + W / 2 + .15, cv - H / 2 - .15, cv + H / 2 + .15, .4, 3), 5)
    P.add(bevel(tube(rrect(cu - W / 2, cu + W / 2, cv - H / 2, cv + H / 2, .5, 4),
                     rrect(cu - W / 2 + t, cu + W / 2 - t, cv - H / 2 + t, cv + H / 2 - t, .25, 4), -depth, 0.1, "metal_tin"), .08, 2, 50), g)
    P.add(prism(rrect(cu - W / 2 + .2, cu + W / 2 - .2, cv - H / 2 + .2, cv + H / 2 - .2, .2, 2), -depth + .1, -depth + 1, "plastic_black"), g)
    tg = prism(rrect(cu - 5.6, cu + 5.6, cv + s * 1.2 - 1.0, cv + s * 1.2 + 1.0, .15, 2), -depth + .9, -1.0, tongue)
    P.add(bevel(tg, .2, 2), g)
    for i in range(4):
        x = cu + (-3.5, -1.0, 1.0, 3.5)[i]
        y = cv + s * .2
        P.add(box(x - .5, x + .5, y - s * .12 - .06, y - s * .12 + .06, -9, -1.8, "gold"), g)
    for x in (-3.4, 3.4):      # shell retention springs
        y = cv - s * (H / 2 - t - .12)
        P.add(bevel(box(cu + x - .8, cu + x + .8, y - .18, y + .18, -6, -1.4, "metal_tin"), .12, 2), g)


def d_shape(cu, cv, w, h, r=1.9, slant=math.radians(10), n=8):
    """D-sub outline, wide side up."""
    dx = math.tan(slant) * h / 2
    c = [(-w / 2 + dx, -h / 2), (w / 2 - dx, -h / 2), (w / 2 + dx, h / 2), (-w / 2 - dx, h / 2)]
    pts = []
    for i in range(4):
        p, a, b = Vector(c[i]), Vector(c[i - 1]), Vector(c[(i + 1) % 4])
        d0, d1 = (a - p).normalized(), (b - p).normalized()
        half = d0.angle(d1) / 2
        t = r / math.tan(half)
        ctr = p + (d0 + d1).normalized() * (r / math.sin(half))
        v0, v1 = p + d0 * t - ctr, p + d1 * t - ctr
        ang = v0.angle_signed(v1)
        for k in range(n + 1):
            q = v0.copy()
            q.rotate(Matrix.Rotation(-ang * k / n, 2))
            pts.append((cu + ctr.x + q.x, cv + ctr.y + q.y))
    return pts


def standoff(P, g, u, v, length=5.2, af=4.8):
    R = af / math.sqrt(3)
    o = prism(circle(u, v, R, 6, math.pi / 6), -1, length, "metal_nickel")
    cut(o, [cyl(u, v, 1.45, length - 4.2, length + 1, None, 40)])
    P.add(bevel(o, .28, 3), g)
    prof = []
    k = 12
    for i in range(k + 1):     # internal thread
        prof += [(1.46, length - 4 + i * .32), (1.22, length - 4 + i * .32 + .16)]
    P.add(lathe(prof, u, v, "metal_nickel", 40), g)
    P.add(lathe([(0, length - 4), (1.46, length - 4)], u, v, "void", 40), g)


def dsub(P, g, cu, cv, kind="male9", plate=False, length=5.9):
    """kind: male9 | female9 | vga"""
    f = d_shape
    w, h = (17.0, 8.4) if kind == "male9" else (16.4, 7.9)
    if plate:
        pl = prism(rrect(cu - 15.55, cu + 15.55, cv - 6.4, cv + 6.4, 1.2, 5), -1, .45, "metal_nickel")
        P.add(bevel(pl, .2, 3), g)
        P.hole(rrect(cu - 15.75, cu + 15.75, cv - 6.6, cv + 6.6, 1.3, 5), 5)
    else:
        P.hole(f(cu, cv, w + 1.6, h + 1.6, 2.4), 5)
        P.add(prism(rrect(cu - 14.5, cu + 14.5, cv - 5.9, cv + 5.9, 1, 4), -3.4, -2.2, "metal_tin"), g)
    base = -2.3 if not plate else .3
    # drawn skirt, then the shell
    P.add(bevel(tube(f(cu, cv, w + 1.1, h + 1.1, 2.2), f(cu, cv, w - .8, h - .8, 1.6), base, base + .9, "metal_nickel"), .35, 3), g)
    P.add(bevel(tube(f(cu, cv, w, h), f(cu, cv, w - .8, h - .8, 1.55), base, length, "metal_nickel"), .18, 3, 45), g)
    if kind == "vga":
        holes = [(x * 2.29 + sh, y) for y, sh in ((2.0, -.4), (0, .75), (-2.0, -.4)) for x in (-2, -1, 0, 1, 2)]
        holes = [(x * .95, y) for x, y in holes]
    else:
        holes = [((i - 2) * 2.77, 1.42) for i in range(5)] + [((i - 1.5) * 2.77, -1.42) for i in range(4)]
    if kind == "male9":
        P.add(prism(f(cu, cv, w - .75, h - .75, 1.55), base, .3, "dsub_green"), g)
        for x, y in holes:
            P.add(lathe([(.5, .2), (.5, 4.7), (.42, 5.0), (.2, 5.25), (0, 5.3)], cu + x, cv + y, "gold", 24), g)
        for x in (-2.8, 2.8):  # dimples on the top of the shell
            dm = bevel(box(cu + x - 1.1, cu + x + 1.1, cv + h / 2 - .2, cv + h / 2 + .28, 2.2, 3.4, "metal_nickel"), .25, 3)
            P.add(dm, g)
    else:
        m = "vga_blue" if kind == "vga" else "plastic_black"
        ins = prism(f(cu, cv, w - .7, h - .7, 1.55), base, length - .12, m)
        r = .55 if kind == "vga" else .72
        cut(ins, [cyl(cu + x, cv + y, r, length - 4, length + 1, None, 24) for x, y in holes])
        P.add(bevel(ins, .14, 2, 45), g)
        for x, y in holes:
            P.add(lathe([(r - .02, length - 2.6), (.3, length - 2.6)], cu + x, cv + y, "gold", 20), g)
            P.add(lathe([(.3, length - 3), (0, length - 3)], cu + x, cv + y, "void", 20), g)
    for s in (-1, 1):
        standoff(P, g, cu + s * 12.5, cv, length=5.4 if not plate else 5.6)


def hdmi(P, g, cu, cv, depth=10):
    def shape(d):
        a, b = 7.0 - d, 2.28 - d
        return [(cu + x, cv + y) for x, y in ((-a, b), (-a, -.35), (-a + 1.25, -b), (a - 1.25, -b), (a, -.35), (a, b))]
    P.hole(shape(-.3), 5)
    P.add(bevel(tube(shape(0), shape(.35), -depth, .25, "metal_tin"), .09, 2), g)
    P.add(prism(shape(.2), -depth + .1, -depth + 1, "plastic_black"), g)
    P.add(bevel(box(cu - 5.6, cu + 5.6, cv - .05, cv + .95, -depth, -1, "plastic_black"), .15, 2), g)
    for i in range(10):
        x = cu + (i - 4.5) * 1.0
        P.add(box(x - .22, x + .22, cv - .1, cv, -8, -1.5, "gold"), g)


def screw(P, g, u, v, r=2.8, h=1.2, material="metal_nickel", sunk=False, w=0.0, washer=False):
    """Phillips screw: pan head, or countersunk flush head."""
    if washer:
        P.add(lathe([(1.5, w + .9), (r * 1.4, w + .9), (r * 1.4, w), (1.5, w)], u, v, "metal_nickel"), g)
        w += .9
    if sunk:
        prof = [(0, w + .12), (r * .88, w + .12), (r, w + .02), (r, w - .6), (0, w - .6)]
        top = w + .12
    else:
        prof = [(0, w + h)] + [(r * math.sin(a), w + h * (.35 + .65 * math.cos(a))) for a in np.linspace(.25, math.pi / 2, 9)] + [(r, w - .5), (0, w - .5)]
        top = w + h
    o = lathe(prof, u, v, material, 56)
    a, b = r * .62, r * .17
    cross = [(a, b), (b, b), (b, a), (-b, a), (-b, b), (-a, b), (-a, -b), (-b, -b), (-b, -a), (b, -a), (b, -b), (a, -b)]
    th = math.radians(20)
    cross = [(u + x * math.cos(th) - y * math.sin(th), v + x * math.sin(th) + y * math.cos(th)) for x, y in cross]
    cut(o, [prism(cross, top - (h * .85 if not sunk else .5), top + 1)])
    P.add(o, g)


def terminal(P, g, u0, u1, v0, v1, cols, rows, out=.2, material="plastic_black", depth=9, pin="metal_tin"):
    """Pin header with one open, keyed cell per pin."""
    P.hole(rrect(u0 - .12, u1 + .12, v0 - .12, v1 + .12, .15, 2), 5)
    o = box(u0, u1, v0, v1, -depth, out, material)
    cw, ch = (u1 - u0 - .9) / cols, (v1 - v0 - .9) / rows
    cs, pins = [], []
    for i in range(cols):
        for j in range(rows):
            x, y = u0 + .45 + cw * (i + .5), v0 + .45 + ch * (j + .5)
            a, b = cw / 2 - .28, ch / 2 - .28
            k = min(a, b) * .45
            cs.append(prism([(x - a + k, y - b), (x + a - k, y - b), (x + a, y - b + k), (x + a, y + b), (x - a, y + b), (x - a, y - b + k)], -depth + 1.2, out + 1))
            pins.append((x, y))
    cut(o, cs)
    P.add(bevel(o, .13, 2), g)
    for x, y in pins:
        P.add(bevel(box(x - .42, x + .42, y - .42, y + .42, -depth + 1, -1.2, pin), .2, 2), g)


def led(P, g, u, v, material, r=.62, hole=True):
    if hole:
        P.hole(circle(u, v, r + .08, 24), 3)
    P.add(lathe([(0, .12), (r * .6, .06), (r, -.12), (r, -2), (0, -2)], u, v, material, 28), g)


# ---------------------------------------------------------------- export / preview
def assemble(root_name):
    root = bpy.data.objects.new(root_name, None)
    bpy.context.scene.collection.objects.link(root)
    for g, objs in GROUPS.items():
        o = join(objs, g)
        o.data.name = g
        o.parent = root
    root.scale = (.001,) * 3
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o.parent is None:
            print("STRAY", o.name)
            remove(o)
    bpy.context.view_layer.update()
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in root.children)
    print(f"TRIS {root_name}: {tris:,} in {len(root.children)} parts")
    return root


AO_PARTS = ("Ports_Front", "Ports_Rear", "FlexIO_Bays", "Heatsink", "Cap_Front", "Cap_Rear")
AO_SKIP_MATERIALS = ("plate", "led_green")


def bake_ao(root, distance=.03, samples=96):
    """Bake ambient occlusion to vertex colours (exported as COLOR_0).

    Only finely divided parts: on big flat panels, per-vertex values smear into streaks.
    """
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 8
    sc.world = sc.world or bpy.data.worlds.new("w")
    sc.world.light_settings.distance = distance
    sc.render.bake.target = "VERTEX_COLORS"
    for o in [c for c in root.children if c.name in AO_PARTS]:
        at = o.data.color_attributes.new("AO", "FLOAT_COLOR", "CORNER")
        o.data.color_attributes.active_color = at
        with bpy.context.temp_override(active_object=o, object=o, selected_objects=[o], selected_editable_objects=[o]):
            bpy.context.view_layer.objects.active = o
            o.select_set(True)
            bpy.ops.object.bake(type="AO")
            o.select_set(False)
        v = np.empty(len(at.data) * 4, np.float32)
        at.data.foreach_get("color", v)
        v = v.reshape(-1, 4)
        if o.name.startswith("Cap"):
            v[:, :3] = v[:, :3] ** .5
        for p in o.data.polygons:
            if o.data.materials[p.material_index].name in AO_SKIP_MATERIALS:
                v[p.loop_start:p.loop_start + p.loop_total] = 1
        v[:, 3] = 1
        at.data.foreach_set("color", v.ravel())
        print(f"AO {o.name}: mean {v[:, 0].mean():.2f}")


def export(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_apply=True, export_yup=True,
                              export_vertex_color="ACTIVE", export_cameras=False, export_lights=False)
    print(f"GLB {path}: {os.path.getsize(path) / 1e6:.1f} MB")


def preview(outdir, name, views, target, samples=32, res=(1400, 1000), threads=8):
    """Cycles check renders. views: {label: (position in metres, focal length)}."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.threads_mode = "FIXED"
    sc.render.threads = threads
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = "AgX"
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (.75, .78, .85, 1)
    bg.inputs[1].default_value = .55
    for loc, e, s in (((-.35, -.45, .6), 9, .4), ((.5, -.2, .4), 5, .3), ((0, .6, .5), 7, .4), ((0, -.1, -.6), 4, .5)):
        l = bpy.data.lights.new("a", "AREA")
        l.energy, l.size = e, s
        lo = bpy.data.objects.new("a", l)
        lo.location = loc
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(lo)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.clip_start = .005
    for label, spec in views.items():
        pos, lens = spec[0], spec[1]
        tgt = Vector(spec[2] if len(spec) > 2 else target)
        cam.location = pos
        cam.data.lens = lens
        cam.rotation_euler = (tgt - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = f"{outdir}/{name}_{label}.png"
        bpy.ops.render.render(write_still=True)
