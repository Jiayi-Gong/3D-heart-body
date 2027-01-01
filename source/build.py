"""A heart before bypass surgery, built in code with Blender (bpy 5.3).

Front view: placed on a 550 x 800 grid from an illustrated reference of the heart after bypass surgery. Both grafts are left out.
X runs left to right as you look at it, Y runs down, "out" is towards you, all in grid units; U turns them into centimetres.
The left main artery, the LAD, the circumflex and their branches come from a real angiogram, wrapped on to this heart (arteries.json).
Every "out" (depth) value is an ESTIMATE, and so is everything that the drawing hides: the back, the left atrium, the descending aorta.

    <blender python> build.py view --out DIR [--shots front,left,right,back] [--size 700] [--samples 40] [--save heart.blend]
"""
import argparse, json, math, os, sys
import bpy, bmesh
import numpy as np
from mathutils import Euler, Vector, noise
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

U = .028                                    # E: the ventricles come out about 11 cm from top to tip
W = lambda X, Y, o: Vector(((X - 290) * U, -o * U, (400 - Y) * U))

# ---- outlines read off the drawing. Each is filled with balls that just touch its edge, so the front view keeps the outline ----
# name: (outline, depth of the middle at the top and at the bottom, thickness front to back)
CHAMBERS = {
    "ventricles": ([(240,345),(300,350),(355,380),(400,400),(450,408),(480,430),(505,490),(518,560),(518,620),(505,680),(480,715),(445,735),(410,738),(340,722),(260,705),(190,675),(140,630),(105,590),(95,550),(120,505),(165,470),(205,430),(230,385)], -20, 0, .82),
    "right_atrium": ([(110,335),(130,322),(165,318),(195,325),(205,345),(215,400),(180,445),(140,480),(110,510),(92,545),(72,520),(62,470),(58,430),(62,390),(80,360)], -15, -15, .95),
    "right_auricle": ([(150,332),(200,328),(225,338),(234,360),(228,385),(205,415),(175,435),(155,452),(148,400)], 48, 48, .75),
    "left_auricle": ([(370,300),(400,302),(435,320),(450,350),(465,390),(460,403),(430,400),(395,398),(365,385),(352,360),(358,325)], 22, 34, .8),
}
# vessels: colour, then rows of (X, Y, out, half width)
BIG = {
    "aorta": ("artery", [(262,400,-12,36),(244,350,8,42),(226,295,20,44),(220,250,20,43),(238,205,8,42),(277,176,-18,42),(318,172,-50,42),(350,195,-85,41),(362,240,-120,39),(356,310,-160,38),(330,430,-190,37),(305,600,-190,36),(293,780,-180,37)]),
    "brachiocephalic": ("artery", [(246,175,0,20),(237,125,2,18),(226,85,4,16),(215,46,6,15)]),
    "right_subclavian": ("artery", [(234,118,2,12),(215,92,0,12),(195,80,-4,12),(171,76,-8,12)]),
    "left_carotid": ("artery", [(287,160,-28,17),(294,110,-28,15),(300,70,-26,14),(309,36,-24,14)]),
    "left_subclavian": ("artery", [(332,165,-60,17),(338,115,-60,15),(352,78,-58,14),(385,56,-56,13),(432,52,-54,13)]),
    "vertebral": ("artery", [(366,66,-58,7),(374,45,-58,7),(378,20,-58,7)]),
    "pulmonary_trunk": ("vein", [(292,440,14,42),(298,392,36,55),(303,350,48,49),(313,300,48,44),(334,262,30,38),(372,240,4,31),(420,233,-22,28),(468,237,-36,27)]),
    "right_pulmonary": ("vein", [(325,262,20,28),(270,252,-34,26),(200,250,-52,25),(120,254,-56,23),(52,263,-56,21)]),
    "svc": ("vein", [(150,372,-18,36),(149,335,-16,45),(148,305,-15,39),(147,250,-14,36),(147,180,-12,37)]),
    "ivc": ("vein", [(118,470,-34,34),(138,560,-60,38),(144,640,-62,39),(145,716,-60,39)]),
    "left_vein_upper": ("artery", [(385,345,-88,16),(430,325,-84,16),(470,307,-78,15)]),
    "left_vein_lower": ("artery", [(385,365,-105,16),(440,360,-102,16),(491,360,-96,15)]),
    "right_vein_upper": ("artery", [(150,352,-88,17),(90,350,-88,17),(35,341,-84,16)]),
    "right_vein_lower": ("artery", [(150,385,-100,17),(85,390,-100,17),(25,404,-96,16)]),
}
# vessels that open into one another are melted together, so that they branch and do not look like pipes pushed in
FUSE = {"arteries_great": ("artery", ["aorta", "brachiocephalic", "right_subclavian", "left_carotid", "left_subclavian", "vertebral"]), "pulmonary": ("vein", ["pulmonary_trunk", "right_pulmonary"])}
SHUT = ("aorta",)                           # its far end is out of sight in the film, so it gets no opening
# heart arteries and veins: half width at the start and end, then the way over the front surface
ARTERIES = {
    "rca": (6.2, 4.0, [(238,350),(233,375),(215,405),(190,440),(152,474),(118,505),(99,535),(97,560),(112,592),(140,624),(172,655)]),
    "rca_marginal": (4.8, 1.8, [(116,508),(122,545),(140,575),(160,602),(182,626),(202,640),(222,661),(246,670)]),
    "conus": (3.0, 1.1, [(213,407),(221,428),(240,442),(251,464),(262,476)]),
    "rv_branch": (3.9, 1.2, [(184,446),(190,480),(200,520),(215,553),(230,592)]),
    "rv_branch_b": (2.5, 1.0, [(202,511),(228,513),(243,538),(258,546),(275,556)]),
    "lad": (6.4, 2.0, [(358,388),(367,405),(376,430),(381,460),(388,492),(383,530),(378,580),(378,630),(387,680),(385,710),(384,731)]),
    "circumflex": (5.4, 3.6, [(362,396),(393,405),(430,410),(458,417),(478,431)]),
    "lad_right": (3.8, 1.2, [(377,451),(356,469),(343,489),(340,515),(326,534),(318,553)]),
    "lad_right_b": (2.4, 1.0, [(343,491),(322,502),(306,517)]),
    "diagonal": (4.4, 1.3, [(388,514),(405,535),(422,550),(431,575),(448,592),(470,600),(482,620)]),
    "diagonal_b": (2.4, .9, [(450,593),(458,620),(468,645),(472,675)]),
    "lad_low": (2.8, 1.0, [(379,630),(395,645),(407,665),(425,675)]),
}
VEINS = {
    "great": (4.6, 1.8, [(399,500),(394,530),(389,560),(383,588),(371,620),(368,660),(355,685),(338,699)]),
    "great_b": (3.2, 1.2, [(380,590),(352,604),(336,630),(318,645)]),
    "great_c": (3.4, 1.4, [(396,532),(416,543),(436,558),(452,590)]),
    "small": (4.2, 1.3, [(103,554),(126,580),(150,602),(164,626),(195,634),(248,640)]),
    "small_b": (3.0, 1.2, [(154,612),(166,640),(182,659)]),
    "front": (4.0, 1.3, [(164,470),(184,488),(195,514),(224,548),(250,578),(268,603)]),
}
# fat lies in the grooves: the way along, and how far it reaches either side
FAT = [(ARTERIES["rca"][2], 25), ([(245,352),(270,368),(300,372),(345,380),(365,400)], 17), (ARTERIES["lad"][2][:-2], 25), (ARTERIES["circumflex"][2], 17), (ARTERIES["diagonal"][2][:5], 15), (ARTERIES["rca_marginal"][2][:6], 17), (ARTERIES["rv_branch"][2][:4], 13), (VEINS["front"][2], 10), (ARTERIES["lad_right"][2][:4], 9)]


TRACED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "arteries.json")       # the left arteries of a real angiogram (trace_xray.py), and the camera from which our heart fits it
FROM_DRAWING = ("lad", "circumflex", "lad_right", "lad_right_b", "diagonal", "diagonal_b", "lad_low")                 # what they take the place of
WIDER = 1.3                                 # E: our heart is a little smaller than the patient's, so its arteries are drawn wider than the picture's scale gives


class Xray:
    """Places in the angiogram, 512 x 512, put on to the heart: seen from the angiogram's own camera, on the near side or on the far side of the heart."""
    def __init__(self, t):
        self.d = json.load(open(TRACED)); v = self.d["view"]; self.t, self.s, self.dx, self.dy = t, v["px_per_cm"], v["dx"], v["dy"]
        self.turn = Euler((0, math.radians(v["roll"]), 0)).to_matrix() @ Euler((math.radians(-v["tilt"]), 0, 0)).to_matrix() @ Euler((0, 0, math.radians(-v["turn"]))).to_matrix(); self.back = self.turn.transposed()

    def at(self, q, depth): return self.back @ Vector(((q[0] - 256 - self.dx) / self.s, depth, (256 - q[1] - self.dy) / self.s))

    def depth(self, q, far=False):
        h = self.t.ray_cast(self.at(q, 30 if far else -30), self.back @ Vector((0, -1 if far else 1, 0)))[0]; return (self.turn @ h).y if h else None

    def line(self, name):
        """Points in cm and half widths."""
        m, b = self.d["main"], self.d["branches"]; i0, i1 = m["narrowing"]
        fork = min(range(len(m["xy"])), key=lambda i: math.dist(m["xy"][i], b["circumflex"]["xy"][0])); root = -.4                          # E: the depth of the aorta's root
        if name in ("left_main", "lad"):
            part = slice(0, fork + 1) if name == "left_main" else slice(fork, None); xy, r = m["xy"][part][::4], list(m["r"][part])[::4]
            if name == "left_main": r = [6.4] * len(r)                       # the measured width is not to be trusted here: the catheter and its spill lie beside it
            deep = fill([self.depth(q) for q in xy])
            if name == "left_main": deep = [root + (deep[-1] - root) * k / (len(xy) - 1) for k in range(len(xy))]
        else:
            xy, r = b[name]["xy"], list(b[name]["r"]); far = name.startswith(("circumflex", "marginal")); deep = fill([self.depth(q, far) for q in xy])
            if name == "circumflex": near = self.depth(b["circumflex"]["xy"][0]); end = fill([self.depth(q, True) for q in b["marginal_1"]["xy"]])[0]; deep = [near + (end - near) * ease(k / (len(xy) - 1), 0, 1) for k in range(len(xy))]
            if name.startswith("septal"): deep = [d + 1.6 * k / (len(xy) - 1) for k, d in enumerate(deep)]                                    # these dive into the wall between the two sides
        for _ in range(6): deep = [deep[0]] + [(u + 2 * v + w) / 4 for u, v, w in zip(deep, deep[1:], deep[2:])] + [deep[-1]]; r = [r[0]] + [(u + 2 * v + w) / 4 for u, v, w in zip(r, r[1:], r[2:])] + [r[-1]]
        r = [q / self.s * WIDER for q in r]; sink = -.3 if name.startswith(("circumflex", "marginal")) else .3
        return [self.at(q, d - sink * w) for q, d, w in zip(xy, deep, r)], r


def fill(v):
    """Gaps filled from their neighbours."""
    k = [i for i, q in enumerate(v) if q is not None]; return [float(np.interp(i, k, [v[j] for j in k])) for i in range(len(v))]


def ease(f, a, b): t = min(1, max(0, (f - a) / (b - a))); return t * t * (3 - 2 * t)


def seg(px, py, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; t = max(0, min(1, ((px - a[0]) * dx + (py - a[1]) * dy) / (dx * dx + dy * dy))); return math.hypot(px - a[0] - t * dx, py - a[1] - t * dy)


def within(px, py, poly):
    hit = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > py) != (y1 > py) and px < (x1 - x0) * (py - y0) / (y1 - y0) + x0: hit = not hit
    return hit


def spline(rows, n=10):
    p = [Vector(r) for r in rows]; p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]; out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(n): t = i / n; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [p[-2]]


def add(name, bm, mat):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); me.materials.append(mat); me.shade_smooth(); return ob


def apply(ob, kind, **kw):
    m = ob.modifiers.new(kind, kind)
    for k, v in kw.items(): setattr(m, k, v)
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); ob.modifiers.clear(); ob.data = me; return ob


def tube(name, pts, radii, mat, m=20, wall=0.):
    """A round tube through points in centimetres. wall > 0 leaves the far end open, with a rim."""
    bm = bmesh.new(); rows = []; up = Vector((0, -1, 0)); n = len(pts)
    for i, q in enumerate(pts):
        d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized(); a = up - d * up.dot(d)
        if a.length < .05: a = Vector((1, 0, 0)) - d * d.x
        a.normalize(); b = d.cross(a); up = a
        rows.append([bm.verts.new(q + radii[i] * (a * math.cos(2 * math.pi * j / m) + b * math.sin(2 * math.pi * j / m))) for j in range(m)])
    for a, b in zip(rows, rows[1:]):
        for j in range(m): bm.faces.new((a[j], a[(j + 1) % m], b[(j + 1) % m], b[j]))
    if not wall: bm.faces.new(rows[0]); bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); ob = add(name, bm, mat)
    if wall: apply(ob, "SOLIDIFY", thickness=wall, offset=-1); ob.data.shade_smooth(); ob.data.set_sharp_from_angle(angle=math.radians(50))
    return ob


def balls(name, items, mat, voxel, rounds):
    """Balls melted into one smooth solid. items: (centre in cm, radius in cm, flattening front to back)."""
    k = bmesh.new(); bmesh.ops.create_icosphere(k, subdivisions=4, radius=1); k.verts.index_update(); unit = np.array([v.co[:] for v in k.verts]); tri = np.array([[v.index for v in f.verts] for f in k.faces]); k.free()
    vs = np.concatenate([unit * (r, r * f, r) + np.array(c[:]) for c, r, f in items]); fs = np.concatenate([tri + i * len(unit) for i in range(len(items))])      # all at once: one by one takes minutes
    me = bpy.data.meshes.new(name); me.from_pydata(vs.tolist(), [], fs.tolist()); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); me.materials.append(mat)
    apply(ob, "REMESH", mode="VOXEL", voxel_size=voxel, use_smooth_shade=True); apply(ob, "SMOOTH", factor=.5, iterations=rounds); ob.data.shade_smooth(); return ob


def chamber(name, mat):
    poly, top, low, flat_ = CHAMBERS[name]; ys = [y for _, y in poly]; xs = [x for x, _ in poly]; got = []; step = 9 if name == "ventricles" else 6
    for Y in range(min(ys), max(ys), step):
        for X in range(min(xs), max(xs), step):
            if within(X, Y, poly): r = min(seg(X, Y, a, b) for a, b in zip(poly, poly[1:] + poly[:1])); got.append((X, Y, r))
    got.sort(key=lambda q: -q[2]); keep = []
    for X, Y, r in got:                     # a ball that sits wholly inside a bigger one adds nothing
        if r > 5 and not any(math.hypot(X - a, Y - b) + r <= c + 2.5 for a, b, c in keep): keep.append((X, Y, r))
    return balls(name, [(W(X, Y, top + (low - top) * (Y - min(ys)) / (max(ys) - min(ys))), r * U, flat_) for X, Y, r in keep], mat, .075 if name == "ventricles" else .06, 14)


def grid(v): return v.x / U + 290, 400 - v.z / U


BASE, TIP = W(290, 390, -20), W(425, 735, 5)          # the long axis that the muscle fibres wind round


def attribute(ob, name, values, kind="FLOAT"):
    a = ob.data.attributes.new(name, kind, "POINT"); a.data.foreach_set("value" if kind == "FLOAT" else "vector", np.array(values, dtype=np.float32).ravel())


def fibres(cos):
    """Where each point lies across, along and out from the fibres, which slope down to the right on the front."""
    ax = (TIP - BASE).normalized(); front = Vector((0, -1, 0)); front = (front - ax * front.dot(ax)).normalized(); side = ax.cross(front); out = []
    for q in cos:
        d = q - BASE; h = d.dot(ax); e = d - ax * h; g = math.atan2(e.dot(side), e.dot(front)); wind = g * 4.2; h += .35 * noise.noise(q * .45) + .1 * noise.noise(q * 1.3); out.append((h * .87 + wind * .5, wind * .87 - h * .5, e.length))
    return out


def dress(ob, name, real=None):
    """Fat in the grooves, and an uneven surface. The amount of fat is kept on the mesh for the colour."""
    me = ob.data; cos = [v.co.copy() for v in me.vertices]; ns = [v.normal.copy() for v in me.vertices]; fats, move = [], []      # read all, then write all: a write in the loop makes Blender redo every normal
    if name == "ventricles":
        attribute(ob, "fibre", fibres(cos), "FLOAT_VECTOR"); t = tree([ob]); near = []
        for line, w in ([(l, w) for l, w in FAT if l not in [ARTERIES[n][2] for n in FROM_DRAWING] and l != ARTERIES["lad"][2][:-2] and l != ARTERIES["diagonal"][2][:5] and l != ARTERIES["lad_right"][2][:4]] if real else FAT):                 # distance to the line where it lies on the surface, so that fat does not smear round the sides
            pts = [h for q in spline([(x, y, 0) for x, y in line], 12) if (h := t.ray_cast(Vector((W(q.x, q.y, 0).x, -30, W(q.x, q.y, 0).z)), Vector((0, 1, 0)))[0])]; k = KDTree(len(pts)); [k.insert(q, i) for i, q in enumerate(pts)]; k.balance(); near.append((k, w * U))
        for n, w in (("lad", .66), ("circumflex", .5), ("marginal_1", .4), ("diagonal_2", .3), ("diagonal_1", .3)) if real else ():
            pts = real.line(n)[0]; pts = pts[:len(pts) if n == "lad" else len(pts) * 2 // 3]; k = KDTree(len(pts)); [k.insert(q, i) for i, q in enumerate(pts)]; k.balance(); near.append((k, w))
    for q, n in zip(cos, ns):
        f = 0.; bump = .035 * noise.noise(q * .9) + .012 * noise.noise(q * 3)
        if name == "ventricles":
            wob = .34 * noise.noise(q * .8) + .2 * noise.noise(q * 2.1) + .07 * noise.noise(q * 5)
            for k, w in near: f = max(f, 1 - ease(k.find(q)[2] + wob, w * .3, w * 1.45))
            lobe = .5 + .5 * noise.noise(q * 1.5 + Vector((4, 1, 7))) + .22 * noise.noise(q * 3.7); bump += f * (.035 + .13 * lobe)
        elif "auricle" in name: bump += .05 * math.sin(q.z * 5 + 3 * noise.noise(q * .8)) * .6 + .03 * noise.noise(q * 4)
        fats.append(f); move.append(q + n * bump)
    me.vertices.foreach_set("co", np.array(move, dtype=np.float32).ravel()); attribute(ob, "fat", fats); me.update()


def rest(spots, t):
    """Places seen from the front, each put at the depth of the surface there."""
    out = []
    for X, Y, q in spots: w = W(X, Y, 0); h = t.ray_cast(Vector((w.x, -30, w.z)), Vector((0, 1, 0)))[0]; out.append((X, Y, -h.y / U - q * .62, q))
    return out


def collar(name, spots, mat):
    """Lumps of fat packed round the root of a vessel, so that it rises out of the heart."""
    ob = balls(name, [(W(X, Y, o) + Vector([.12 * noise.noise(Vector((i * 1.7, k, 5))) for k in range(3)]), q * U * (1 + .3 * noise.noise(Vector((i * 2.3, 1, 1)))), .8) for i, (X, Y, o, q) in enumerate(spline(spots, 5))], mat, .05, 22)
    cos = [v.co.copy() for v in ob.data.vertices]; ns = [v.normal.copy() for v in ob.data.vertices]; ob.data.vertices.foreach_set("co", np.array([q + n * (.13 * noise.noise(q * 1.5) + .05 * noise.noise(q * 3.4)) for q, n in zip(cos, ns)], dtype=np.float32).ravel()); ob.data.update(); return ob


def tree(obs):
    vs, fs = [], []
    for o in obs: k = len(vs); vs += [v.co.copy() for v in o.data.vertices]; fs += [tuple(i + k for i in f.vertices) for f in o.data.polygons]
    return BVHTree.FromPolygons(vs, fs)


def surface(name, spec, t, mat, lift):
    """A vessel laid on the front of the heart, sunk a little into it."""
    a, b, pts = spec; line = spline([(x, y, 0) for x, y in pts], 12); deep = []; last = None
    for q in line:
        X, Y = q.x + 1.2 * noise.noise(Vector((q.x * .05, q.y * .05, 3))), q.y; w = W(X, Y, 0); h = t.ray_cast(Vector((w.x, -30, w.z)), Vector((0, 1, 0)))[0]; last = h.y if h else last; deep.append(last)
    first = next(d for d in deep if d is not None); deep = [first if d is None else d for d in deep]
    for _ in range(5): deep = [deep[0]] + [(u + 2 * v + w) / 4 for u, v, w in zip(deep, deep[1:], deep[2:])] + [deep[-1]]
    n = len(line) - 1; rad = [(a + (b - a) * (k / n) ** .8) * U for k in range(n + 1)]
    if name[0] == "v": rad = [q * (.35 + .65 * ease(k / n, 0, .12)) for k, q in enumerate(rad)]; deep = [d + .16 * (1 - ease(k / n, 0, .1)) for k, d in enumerate(deep)]      # a vein comes up out of the fat
    return tube(name, [Vector((W(q.x, q.y, 0).x, deep[k] - lift * rad[k], W(q.x, q.y, 0).z)) for k, q in enumerate(line)], rad, mat, 14)


# ---- materials: wet tissue ------------------------------------------------------------------------------------------
def srgb(h): return tuple(((c / 255 + .055) / 1.055) ** 2.4 if c / 255 > .04045 else c / 255 / 12.92 for c in bytes.fromhex(h)) + (1,)


def tissue(name, dark, light, rough=.42, coat=.3, scale=1.3, bump=.15, muscle=False, joins=False):
    """Wet tissue. muscle: fibres, with fat over them where the mesh says so. joins: takes the heart's colour where it meets the heart."""
    m = bpy.data.materials.new(name); t = m.node_tree; N, L = t.nodes, t.links; b = next(n for n in N if n.type == "BSDF_PRINCIPLED"); co = N.new("ShaderNodeTexCoord").outputs["Object"]
    def noisy(vec, k, detail=5, rough_=.55): n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = k; n.inputs["Detail"].default_value = detail; n.inputs["Roughness"].default_value = rough_; L.new(vec, n.inputs["Vector"]); return n.outputs[0]
    def ramp(v, a, ca, z, cz): n = N.new("ShaderNodeValToRGB"); e = n.color_ramp.elements; e[0].position, e[1].position = a, z; e[0].color, e[1].color = ca, cz; n.color_ramp.interpolation = "EASE"; L.new(v, n.inputs[0]); return n.outputs[0]
    def blend(f, x, y): n = N.new("ShaderNodeMix"); n.data_type = "RGBA"; (L.new(f, n.inputs[0]) if not isinstance(f, float) else setattr(n.inputs[0], "default_value", f)); L.new(x, n.inputs[6]); L.new(y, n.inputs[7]); return n.outputs[2]
    def of(what): n = N.new("ShaderNodeAttribute"); n.attribute_name = what; return n
    def sums(op, *v):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, q in enumerate(v): (L.new(q, n.inputs[i]) if not isinstance(q, (int, float)) else setattr(n.inputs[i], "default_value", q))
        return n.outputs[0]
    B, Z = (0, 0, 0, 1), (1, 1, 1, 1); patch = noisy(co, scale, 4); colour = ramp(patch, .3, srgb(dark), .72, srgb(light)); height = noisy(co, 7, 3)
    if muscle:
        mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (5.5, .55, .6); L.new(of("fibre").outputs["Vector"], mp.inputs["Vector"]); strand = noisy(mp.outputs[0], 1., 6, .6)
        colour = blend(sums("MULTIPLY", ramp(strand, .42, B, .66, Z), .42), colour, ramp(patch, .3, srgb("b9625a"), .7, srgb("dd9484"))); height = sums("ADD", sums("MULTIPLY", strand, .8), sums("MULTIPLY", height, .2))
        v = N.new("ShaderNodeTexVoronoi"); v.feature = "SMOOTH_F1"; v.inputs["Scale"].default_value = 3.2; v.inputs["Smoothness"].default_value = .9; bent = N.new("ShaderNodeVectorMath"); bent.operation = "ADD"; bn = N.new("ShaderNodeTexNoise"); bn.inputs["Scale"].default_value = 1.4; bn.inputs["Detail"].default_value = 4; L.new(co, bn.inputs["Vector"]); L.new(co, bent.inputs[0]); L.new(bn.outputs["Color"], bent.inputs[1]); L.new(bent.outputs[0], v.inputs["Vector"]); lobe = v.outputs["Distance"]
        fatty = ramp(of("fat").outputs["Fac"], .3, B, .62, Z); pale = blend(sums("MULTIPLY", ramp(noisy(co, 1.6), .45, B, .7, Z), .35), ramp(lobe, 0, srgb("eccf94"), .8, srgb("dcae70")), ramp(patch, .2, srgb("cf8468"), .8, srgb("e0a488")))
        colour = blend(fatty, colour, pale); height = sums("ADD", sums("MULTIPLY", height, sums("SUBTRACT", 1., fatty)), sums("MULTIPLY", sums("SUBTRACT", .6, lobe), fatty))
    if joins:
        fine = N.new("ShaderNodeTexVoronoi"); fine.feature = "DISTANCE_TO_EDGE"; fine.inputs["Scale"].default_value = 1.5; w = N.new("ShaderNodeVectorMath"); w.operation = "ADD"; wn = N.new("ShaderNodeTexNoise"); wn.inputs["Scale"].default_value = 1.6; L.new(co, wn.inputs["Vector"]); L.new(co, w.inputs[0]); L.new(wn.outputs["Color"], w.inputs[1]); L.new(w.outputs[0], fine.inputs["Vector"])
        colour = blend(sums("MULTIPLY", ramp(fine.outputs["Distance"], .004, Z, .022, B), .22), colour, ramp(patch, 0, srgb("8e2f2f"), 1, srgb("8e2f2f")))        # the hair-fine vessels in the wall of a great vessel
        colour = blend(ramp(of("join").outputs["Fac"], .15, B, .95, Z), colour, ramp(patch, .3, srgb("a8544b"), .7, srgb("d29282")))
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = .12; L.new(height, bp.inputs["Height"]); L.new(bp.outputs[0], b.inputs["Normal"]); L.new(colour, b.inputs["Base Color"])
    wet = N.new("ShaderNodeMapRange"); wet.inputs["To Min"].default_value = rough - .12; wet.inputs["To Max"].default_value = rough + .14; L.new(noisy(co, 2.4), wet.inputs["Value"]); L.new(wet.outputs[0], b.inputs["Roughness"])
    for k, v in {"Subsurface Weight": .25, "Subsurface Scale": .22, "Coat Weight": coat, "Coat Roughness": .2}.items(): b.inputs[k].default_value = v
    b.inputs["Subsurface Radius"].default_value = (1., .3, .18); return m


def palette():
    fat = tissue("fat", "dba968", "f5dfab", scale=2., bump=.25)
    return dict(fat=fat, inside=tissue("inside", "1a0606", "2a0a0a", coat=0., rough=.8), muscle=tissue("muscle", "8a2e28", "b8574b", bump=.3, muscle=True), atrium=tissue("atrium", "95433f", "c97a70", bump=.2), artery=tissue("artery", "b5463b", "cf6a5a", bump=.07, joins=True), vein=tissue("vein", "5a6787", "8590ad", bump=.07, joins=True),
                coronary=tissue("coronary", "a11c15", "c43428", bump=.04, rough=.34), cardiac_vein=tissue("cardiac_vein", "35496e", "566f97", bump=.04, rough=.34))


def build(traced=True):
    """traced: the left arteries come from the real angiogram, not from the drawing."""
    m = palette(); p = {}; real = None
    for n in CHAMBERS:
        p[n] = chamber(n, m["muscle"] if n == "ventricles" else m["atrium"])
        if traced and n == "ventricles": real = Xray(tree([p[n]]))
        dress(p[n], n, real)
    p["left_atrium"] = balls("left_atrium", [(W(X, 368, o), r * U, .8) for X, o, r in ((150, -92, 52), (200, -100, 62), (250, -104, 68), (300, -104, 70), (350, -100, 64), (395, -92, 48))], m["atrium"], .08, 14); dress(p["left_atrium"], "left_atrium")
    root = [n for _, g in FUSE.values() for n in g]
    for n, (c, rows) in BIG.items():
        q = spline(rows, 12); pts, rad = [W(v[0], v[1], v[2]) for v in q], [v[3] * U for v in q]; p[n] = tube(n, pts, rad, m[c], 40, 0 if n in root else .09 if rows[0][3] > 14 else .06)
        if n in root and n not in SHUT:     # a cut end: a pale rim round a dark opening
            d = (pts[-1] - pts[-2]).normalized(); p["hole_" + n] = tube("hole_" + n, [pts[-1] - d * .1, pts[-1] + d * .012], [rad[-1] * .8] * 2, m["inside"], 40)
    for n, (c, names) in FUSE.items():
        k = bmesh.new()
        for q in names: k.from_mesh(p[q].data); bpy.data.objects.remove(p.pop(q))
        p[n] = add(n, k, m[c]); apply(p[n], "REMESH", mode="VOXEL", voxel_size=.055, use_smooth_shade=True); apply(p[n], "SMOOTH", factor=.5, iterations=9); p[n].data.shade_smooth()
    heart = tree([p[n] for n in (*CHAMBERS, "left_atrium")])
    for n in [*FUSE, *(k for k in BIG if k in p)]: attribute(p[n], "join", [1 - ease(heart.find_nearest(v.co)[3], .02, .75) for v in p[n].data.vertices])
    p["fat_front"] = collar("fat_front", rest([(236,362,10),(246,384,17),(260,404,20),(280,414,15),(303,417,11),(326,413,14),(344,403,19),(357,392,17),(366,386,10)], tree([p["ventricles"], p["pulmonary"], p["arteries_great"]])), m["fat"])
    t = tree([p["ventricles"]])
    if real:
        real.t = t
        for n in ("left_main", "lad", *real.d["branches"]): c, w = real.line(n); p["a_" + n] = tube("a_" + n, c, w, m["coronary"], 14)
        c, w = real.line("lad"); n0 = len(c) * 2 // 5; right = real.back @ Vector((1, 0, 0)); c = [q + right * (.24 + .1 * math.sin(i * .16)) for i, q in enumerate(c)][n0:-14]; c = [h if (h := t.find_nearest(q)[0]) else q for q in c]      # E: the vein that runs beside it, which an angiogram of the arteries does not show
        k = len(c) - 1; c = [q + Vector((0, .3 * (1 - ease(i / k, 0, .12)), 0)) for i, q in enumerate(c)]; p["v_great"] = tube("v_great", c, [(.115 - .06 * i / k) * (.3 + .7 * ease(i / k, 0, .12)) for i in range(k + 1)], m["cardiac_vein"], 14)
    for n, s in ARTERIES.items():
        if real and n in FROM_DRAWING: continue
        p["a_" + n] = surface("a_" + n, s, t, m["coronary"], .45)
    for n, s in VEINS.items():
        if real and n.startswith("great"): continue
        p["v_" + n] = surface("v_" + n, s, t, m["cardiac_vein"], .1)
    return p


def stage(size, samples):
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6; sc.render.resolution_x = int(size * .72); sc.render.resolution_y = size; sc.view_settings.look = "AgX - Medium High Contrast"
    w = bpy.data.worlds.new("w"); sc.world = w; next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (.012, .02, .022, 1)
    def area(at, e, s, c=(1, 1, 1)):
        l = bpy.data.lights.new("l", "AREA"); l.energy = e; l.size = s; l.color = c; o = bpy.data.objects.new("l", l); sc.collection.objects.link(o); o.location = at; o.rotation_euler = (-Vector(at)).to_track_quat("-Z", "Y").to_euler(); return o
    rig = [area((-14, -20, 17), 5200, 16, (1, .95, .9)), area((20, -10, 3), 1700, 12, (.85, .93, 1)), area((6, 20, 14), 3200, 8, (.75, .9, 1))]
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 85
    hub = bpy.data.objects.new("hub", None); sc.collection.objects.link(hub)
    for o in rig + [cam]: o.parent = hub
    cam.location = (0, -56, 0); cam.rotation_euler = (math.pi / 2, 0, 0); return hub


SHOTS = {"front": 0, "xray": None, "left": 50, "right": -50, "back": 180}

def aim(hub, s):
    """xray: the angiogram's own camera, framed as the angiogram is."""
    cam = bpy.context.scene.camera; hub.rotation_euler = (0, 0, math.radians(SHOTS[s] or 0)); cam.location = (0, -56, 0); cam.data.type = "PERSP"
    if s == "xray": real = Xray(None); hub.matrix_world = real.back.to_4x4(); cam.data.type = "ORTHO"; cam.data.ortho_scale = 512 / real.s; cam.location = (-real.dx / real.s, -56, -real.dy / real.s); bpy.context.scene.render.resolution_x = bpy.context.scene.render.resolution_y


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("job", choices=["view"]); a.add_argument("--out", required=True); a.add_argument("--shots", default="front"); a.add_argument("--size", type=int, default=700); a.add_argument("--samples", type=int, default=40); a.add_argument("--save"); a = a.parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True); parts = build(); hub = stage(a.size, a.samples); print("parts", len(parts), "faces", sum(len(o.data.polygons) for o in parts.values())); os.makedirs(a.out, exist_ok=True)
    if a.save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save))
    for s in a.shots.split(","): aim(hub, s); bpy.context.scene.render.filepath = os.path.join(os.path.abspath(a.out), s + ".png"); bpy.ops.render.render(write_still=True)
