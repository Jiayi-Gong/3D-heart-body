"""The heart bypass film, one continuous take. Needs Blender 5.3's Python (bpy). See FILM.md.

    <blender python> scene.py --xray <the angiogram, 512 x 512> --out <folder> [--fps 12] [--size 640] [--part 0/4 | --at 5,20,31]
"""
import argparse, json, math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Quaternion, Vector
import props as R
import join
from props import B, body
import pose

ap = argparse.ArgumentParser(); ap.add_argument("--xray", required=True); ap.add_argument("--out", required=True); ap.add_argument("--fps", type=int, default=12); ap.add_argument("--size", type=int, default=640); ap.add_argument("--samples", type=int, default=6); ap.add_argument("--part", default="0/1"); ap.add_argument("--at"); ap.add_argument("--jpg", action="store_true"); ap.add_argument("--whole", action="store_true", help="not the film: the figure in pain from head to foot, 8 s, no red glow, for the change into a real person"); ap.add_argument("--first", type=int, default=0); ap.add_argument("--last", type=int, default=10 ** 6); a = ap.parse_args()
PAUSE = 1.5; HALF = 87. + PAUSE; ADD = 4.77; END = 180.6 + ADD;       # the pause after "a heart attack", while the figure is in pain. Times after it are written as they were, and moved on by this
def old(T): return T if T < 42.6 else max(42.6, T - PAUSE)
os.makedirs(a.out, exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
ease = B.ease
def on(t, t0, t1, u0=None, u1=None): return ease(t, t0, t1) * (1 if u0 is None else 1 - ease(t, u0, u1))


# ---- the things --------------------------------------------------------------------------------------------------
def node(m, kind): return next(n for n in m.node_tree.nodes if n.type == kind)
def alpha(m, v): node(m, "BSDF_PRINCIPLED").inputs["Alpha"].default_value = v
def glow(m, v): node(m, "BSDF_PRINCIPLED").inputs["Emission Strength"].default_value = v


FACES = 60000; parts = B.build(); real = B.Xray(B.tree([parts["ventricles"]]))
for n, o in parts.items():
    if len(o.data.polygons) > FACES: B.apply(o, "DECIMATE", ratio=FACES / len(o.data.polygons)); o.data.shade_smooth()
# the finished heart's own surfaces. Those that stand in front of the narrowing get a copy, so that they can fade by themselves
front = {}; skins = {o.data.materials[0] for o in parts.values()}
for n in ("pulmonary", "left_auricle", "fat_front"): m = parts[n].data.materials[0]; front.setdefault(m, m.copy()); parts[n].data.materials[0] = front[m]
red = B.tissue("red", "a11c15", "c43428", bump=.04, rough=.34); node(red, "BSDF_PRINCIPLED").inputs["Emission Color"].default_value = B.srgb("d23a2c"); glow(red, .15)
veins = [o for n, o in parts.items() if n.startswith("v_")]; rest = [o for n, o in parts.items() if n.startswith("a_") and n[2:] not in ("left_main", "lad", *real.d["branches"])]
for n in list(parts):
    if n.startswith("a_") and n[2:] in ("left_main", "lad", *real.d["branches"]): bpy.data.objects.remove(parts.pop(n))

# the left arteries again, each knowing how far it is from the catheter's tip, so that they can grow
L = {n: real.line(n) for n in ("left_main", "lad", *real.d["branches"])}; run = lambda c: np.concatenate([[0], np.cumsum([(q - p).length for p, q in zip(c, c[1:])])])
far = {"left_main": run(L["left_main"][0])}; far["lad"] = far["left_main"][-1] + run(L["lad"][0]); far["circumflex"] = far["left_main"][-1] + run(L["circumflex"][0])
for n in real.d["branches"]:
    if n in far: continue
    par = "circumflex" if n.startswith("marginal") else "lad" if n != "diagonal_2b" else "diagonal_2"
    if par not in far: par = "lad"
    k = min(range(len(L[par][0])), key=lambda i: (L[par][0][i] - L[n][0][0]).length); far[n] = far[par][k] + run(L[n][0])
fork = min(range(len(real.d["main"]["xy"])), key=lambda i: math.dist(real.d["main"]["xy"][i], real.d["branches"]["circumflex"]["xy"][0])); i0, i1 = [max(0, (k - fork) // 4) for k in real.d["main"]["narrowing"]]
gold = R.flat("gold", "ffc23c", 1, .0)
def growing(m):
    N, K = m.node_tree.nodes, m.node_tree.links; at = N.new("ShaderNodeAttribute"); at.attribute_name = "far"; v = N.new("ShaderNodeValue"); v.name = "reach"; v.outputs[0].default_value = 99; q = N.new("ShaderNodeMath"); q.operation = "LESS_THAN"; K.new(at.outputs["Fac"], q.inputs[0]); K.new(v.outputs[0], q.inputs[1]); u = N.new("ShaderNodeMath"); u.name = "show"; u.operation = "MULTIPLY"; u.inputs[1].default_value = 1; K.new(q.outputs[0], u.inputs[0]); K.new(u.outputs[0], node(m, "BSDF_PRINCIPLED").inputs["Alpha"])
for m in (red, gold): growing(m)
def artery(name, c, r, f, m):
    """Smoothed between its points, so that no corner shows at full size."""
    k = (len(c) - 1) * 4 + 1; at = np.linspace(0, len(c) - 1, k); line = B.spline([tuple(q) for q in c], 4); assert len(line) == k, (len(line), k); o = B.tube(name, line, np.interp(at, range(len(c)), r).tolist(), m, 32); B.attribute(o, "far", np.repeat(np.interp(at, range(len(c)), f), 32)); return o
left = [artery("L_" + n, *L[n], far[n], red) for n in L if n != "lad"]; c, r = L["lad"]
left += [artery("L_lad0", c[:i0 + 1], r[:i0 + 1], far["lad"][:i0 + 1], red), artery("L_lad2", c[i1:], r[i1:], far["lad"][i1:], red)]; tight = artery("L_tight", c[i0:i1 + 1], r[i0:i1 + 1], far["lad"][i0:i1 + 1], red); marked = artery("L_mark", c[i0:i1 + 1], [q * 1.18 for q in r[i0:i1 + 1]], far["lad"][i0:i1 + 1], gold)

# muscle beyond the narrowing, which dulls
v = parts["ventricles"]; beyond = [q for q in c[i1:]] + [q for n in ("diagonal_1", "diagonal_2", "diagonal_2b", "lad_b", "lad_c") for q in L[n][0]]; from mathutils.kdtree import KDTree
kd = KDTree(len(beyond)); [kd.insert(q, i) for i, q in enumerate(beyond)]; kd.balance(); B.attribute(v, "short", [1 - ease(kd.find(p.co)[2] + .35 * B.noise.noise(p.co), .9, 2.3) for p in v.data.vertices])

def dulling(m, to):
    """The colour goes to a dull one where the mesh says "short". Returns the knob."""
    N, K = m.node_tree.nodes, m.node_tree.links; p = node(m, "BSDF_PRINCIPLED").inputs["Base Color"]; at = N.new("ShaderNodeAttribute"); at.attribute_name = "short"; knob = N.new("ShaderNodeMath"); knob.operation = "MULTIPLY"; knob.inputs[1].default_value = 0; mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = p.default_value; mx.inputs[7].default_value = B.srgb(to)
    if p.is_linked: K.new(p.links[0].from_socket, mx.inputs[6])
    K.new(at.outputs["Fac"], knob.inputs[0]); K.new(knob.outputs[0], mx.inputs[0]); K.new(mx.outputs[2], p); return knob
dull = dulling(v.data.materials[0], "5a4655")

# the narrowed stretch cut open towards the camera: wall, plaque, and the space that is left. The space is drawn TIGHTER than we measured
VIEW = Vector((math.sin(math.radians(12)) * math.cos(math.radians(12)), -math.cos(math.radians(12)) ** 2, math.sin(math.radians(12))))
cc = [q + VIEW * .1 for q in B.spline([tuple(q) for q in c[max(0, i0 - 3):i1 + 4]], 6)]; n = len(cc); R0 = .16; side = []
for i in range(n): d = (cc[min(n - 1, i + 1)] - cc[max(0, i - 1)]).normalized(); side.append(d.cross(VIEW).normalized())
cover = B.tree([v]); up_ = []                                             # how far the heart's surface stands above the floor of the cut, so that no fat shows inside it
for i in range(n): hits = [(cover.ray_cast(cc[i] + side[i] * R0 * q + VIEW * 3, -VIEW)[0]) for q in (-1, -.5, 0, .5, 1)]; up_.append(max([0] + [(h_ - cc[i]).dot(VIEW) + R0 * math.sqrt(max(0, 1 - q * q)) + .02 for h_, q in zip(hits, (-1, -.5, 0, .5, 1)) if h_]))
up_ = [max(up_[max(0, i - 8):i + 9]) for i in range(n)]; up_ = [sum(up_[max(0, i - 6):i + 7]) / len(up_[max(0, i - 6):i + 7]) for i in range(n)]; cc = [q + VIEW * u for q, u in zip(cc, up_)]; print("cut lifted", round(min(up_), 3), round(max(up_), 3))
free = [R0 * (1 - .58 * math.exp(-((i / n - .56) / .15) ** 2) - .12 * math.exp(-((i / n - .32) / .08) ** 2)) for i in range(n)]
def ribbon(name, f0, f1, m):
    vs, fs = [], []
    for sg in (-1, 1):
        k = len(vs); vs += [cc[i] + side[i] * sg * w for i in range(n) for w in (f0(i), f1(i))]; fs += [(k + 2 * i, k + 2 * i + 1, k + 2 * i + 3, k + 2 * i + 2) for i in range(n - 1)]
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(q) for q in vs], [], fs); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(m); return o
def trough(name, m):
    vs = [cc[i] + free[i] * (side[i] * math.cos(t) - VIEW * math.sin(t)) for i in range(n) for t in [math.pi * j / 10 for j in range(11)]]; fs = [(11 * i + j, 11 * i + j + 1, 11 * i + j + 12, 11 * i + j + 11) for i in range(n - 1) for j in range(10)]
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(q) for q in vs], [], fs); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(m); me.shade_smooth(); return o
cutaway = [trough("lumen", R.flat("lumen", "7c1f1c", 1, .1)), ribbon("plaque", lambda i: free[i], lambda i: R0, R.flat("plaque", "f0cf7a", 1, .15)), ribbon("vessel", lambda i: R0, lambda i: R0 * 1.22, R.flat("vessel", "d98a80", 1, .1))]

# blood: beads that run along a line
cell = bpy.data.meshes.new("cell"); import bmesh; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1); bm.to_mesh(cell); bm.free(); cell.shade_smooth()
def beads(n, m): out = []; [(out.append(bpy.data.objects.new("bead", cell.copy())), sc.collection.objects.link(out[-1]), out[-1].data.materials.append(m)) for _ in range(n)]; return out
bright, dark_, teal = R.flat("bright", "ffb0a0", 1, .9), R.flat("darkb", "8fa8ff", 1, .8), R.flat("teal", "36e0b4", 1, .8)
def put(obs, line, u, r, show):
    for i, o in enumerate(obs):
        k = (u + i / len(obs)) % 1; o.hide_render = not show; x = k * (len(line) - 1); j = min(len(line) - 2, int(x)); o.location = line[j].lerp(line[j + 1], x - j); o.scale = (r,) * 3
heartflow = [(beads(9, bright), L[n][0]) for n in ("lad", "circumflex", "marginal_1", "diagonal_2")]; inner = beads(16, bright)

skin = body.build(); B.apply(skin, "DECIMATE", ratio=.3); skin.data.shade_smooth(); glass = R.flat("glass", "9ac3d4", 0, 0, .3); skin.data.materials.clear(); skin.data.materials.append(glass)
N, K = glass.node_tree.nodes, glass.node_tree.links; fr = N.new("ShaderNodeLayerWeight"); fr.inputs[0].default_value = .35; mr = N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = .05; mr.inputs["To Max"].default_value = .6; K.new(fr.outputs["Facing"], mr.inputs[0]); gl = N.new("ShaderNodeMath"); gl.operation = "MULTIPLY"; gl.inputs[1].default_value = 0; K.new(mr.outputs[0], gl.inputs[0]); K.new(gl.outputs[0], node(glass, "BSDF_PRINCIPLED").inputs["Alpha"])

# the figure in pain: a row of ready-made shapes, one shown at a time
store = os.path.join(a.out, "..", "figure-in-pain.npz")                    # made once, then read
if not os.path.exists(store):
    made = {}
    for i in range(14): o = pose.figure(i / 13, .8); made[f"v{i}"] = np.array([q.co[:] for q in o.data.vertices], dtype=np.float32); made[f"f{i}"] = np.array([q.vertices[:] for q in o.data.polygons], dtype=np.int32); bpy.data.objects.remove(o)
    np.savez(store, **made)
hurt = []
for i in range(14): z = np.load(store); me = bpy.data.meshes.new("hurt"); me.from_pydata(z[f"v{i}"].tolist(), [], z[f"f{i}"].tolist()); me.shade_smooth(); o = bpy.data.objects.new("hurt", me); sc.collection.objects.link(o); hurt.append(o)
for o in hurt: o.data.materials.clear(); o.data.materials.append(glass)
ache = R.flat("ache", "ff4a30", 0, .75); N, K = ache.node_tree.nodes, ache.node_tree.links; fc = N.new("ShaderNodeLayerWeight"); fc.inputs[0].default_value = .5; iv = N.new("ShaderNodeMath"); iv.operation = "SUBTRACT"; iv.inputs[0].default_value = 1; K.new(fc.outputs["Facing"], iv.inputs[1]); pw = N.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 3.2; K.new(iv.outputs[0], pw.inputs[0]); hot = N.new("ShaderNodeMath"); hot.operation = "MULTIPLY"; K.new(pw.outputs[0], hot.inputs[0]); hot.inputs[1].default_value = 0; K.new(hot.outputs[0], node(ache, "BSDF_PRINCIPLED").inputs["Alpha"])
pain = beads(1, ache)[0]; seat = Vector((.5, -4., -1.2))
inchest = [*parts.values(), *left, tight, marked, *[o for obs, _ in heartflow for o in obs], pain]

graft = {k: (R.flat("g_" + k, "36e0b4", 0, .9), q, w) for k, (q, w) in R.GRAFTS.items()}; gobj = {k: R.line("g_" + k, q, w * (1.5 if k == "chest" else 3.2), m) for k, (m, q, w) in graft.items()}
near = {"chest": Vector((-6.3, 0, 0)), "leg": Vector((2.2, 6., 0)), "forearm": Vector((-3.4, .6, -1.))}; spare = R.flat("spare", "d8685a", 0, .4); helpers = [(R.line("s_" + k, [p + near[k] for p in R.GRAFTS[k][0][(2 if k == "chest" else 0):]], .32 if k == "chest" else .42, spare), B.spline([p + near[k] for p in R.GRAFTS[k][0][(2 if k == "chest" else 0):]], 20), beads(6, bright)) for k in near]
route = R.flat("route", "36e0b4", 1, 1.); way = B.spline([(2.9, 1.2, 10.2), (4.6, -3.4, 9.2), (4.6, -5.8, 4.2), (3., -6., .4), tuple(c[min(len(c) - 1, i1 + 9)] + Vector((0, -.25, 0)))], 9); dots = beads(24, route)
bone, gristle, cutbone = R.bones(); halves = R.C.chest(bone, gristle, cutbone); homes = [h.location.copy() for h, _ in halves]
mm, rig = R.machine()
tube = {k: (R.flat("tube_" + k, "5b7cc0" if k == "out" else "d2453a", .55), B.spline(q, 30), w) for k, (q, w) in R.TUBES.items()}; tobj = {k: B.tube("tube_" + k, l, [w] * len(l), m, 24) for k, (m, l, w) in tube.items()}; tb = {"out": beads(16, dark_), "back": beads(16, bright)}
for k, o in tobj.items():
    growing(tube[k][0]); q = np.repeat(np.linspace(0, 1, len(tube[k][1])), 24); B.attribute(o, "far", q)

bpy.ops.mesh.primitive_plane_add(size=512 / real.s); sheet = bpy.context.object; X = real.back.to_4x4(); m = bpy.data.materials.new("sheet"); N, K = m.node_tree.nodes, m.node_tree.links; N.clear(); im = N.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(os.path.abspath(a.xray)); em = N.new("ShaderNodeEmission"); tr = N.new("ShaderNodeBsdfTransparent"); mix = N.new("ShaderNodeMixShader"); out = N.new("ShaderNodeOutputMaterial"); K.new(im.outputs[0], em.inputs[0]); K.new(tr.outputs[0], mix.inputs[1]); K.new(em.outputs[0], mix.inputs[2]); K.new(mix.outputs[0], out.inputs[0]); sheet.data.materials.append(m)

# ---- light and camera ----------------------------------------------------------------------------------------------
sc.render.engine = "CYCLES"; sc.cycles.samples = a.samples; sc.render.use_persistent_data = True; sc.cycles.use_denoising = sc.cycles.denoising_use_gpu = True; sc.cycles.denoising_prefilter = sc.cycles.denoising_quality = "FAST"; sc.cycles.max_bounces = 2; sc.cycles.transparent_max_bounces = 20; sc.render.resolution_x = a.size; sc.render.resolution_y = a.size * 9 // 16; sc.render.threads_mode = "FIXED"; sc.render.threads = 1 if "/1" not in a.part else 4; sc.view_settings.view_transform = "Standard"
w = bpy.data.worlds.new("w"); sc.world = w; next(q for q in w.node_tree.nodes if q.type == "BACKGROUND").inputs[0].default_value = (.022, .032, .036, 1); fill = next(q for q in w.node_tree.nodes if q.type == "BACKGROUND")
for rot, e in (((.95, 0, -.5), 2.2), ((1.3, 0, 1.1), .9), ((-1., 0, 2.8), 1.1)): l = bpy.data.lights.new("sun", "SUN"); l.energy = e; l.angle = .3; o = bpy.data.objects.new("sun", l); o.rotation_euler = rot; sc.collection.objects.link(o)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.rotation_mode = "QUATERNION"; cam.data.sensor_fit = "HORIZONTAL"; cam.data.sensor_width = 36; cam.data.clip_end = 1e5; cam.data.clip_start = .05
FLAT = (real.back @ Matrix.Rotation(math.pi / 2, 3, "X")).to_quaternion(); MID = real.at((256, 256), -1.5); T = real.d["main"]; spot = (c[(i0 + i1) // 2] + c[i1]) / 2
def look(az, el): d = Vector((math.sin(math.radians(az)) * math.cos(math.radians(el)), -math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el)))); return d.to_track_quat("Z", "Y")
KEYS = [(0, MID, 11.6, FLAT, 3000), (16.8, MID, 10.4, FLAT, 3000), (23.4, Vector((.5, -1, .5)), 26, look(0, 4), 85), (27.5, Vector((.5, -1, .5)), 26, look(0, 4), 85), (30., spot, 1.75, look(12, 12), 85), (32.7, spot, 1.6, look(12, 12), 85), (36.5, Vector((1.5, -3, -2)), 17, look(10, 4), 85), (37., Vector((1.5, -3, -2)), 17, look(10, 4), 85), (39.8, Vector((0, -5, 2)), 84, look(30, 2), 85), (43.1, Vector((0, -7, 3)), 72, look(34, 2), 85), (45.6, Vector((1, -1, 1.5)), 27, look(2, 4), 85),
        (46.6, Vector((1, -1, 2.5)), 27, look(0, 4), 85), (50.5, Vector((1, -1, 2.5)), 27, look(0, 4), 85), (56., Vector((0, 0, -41)), 192, look(0, 0), 85), (58.4, Vector((0, 0, -41)), 192, look(0, 0), 85), (61., Vector((0, 0, -8)), 112, look(0, 0), 85), (62.8, Vector((0, 0, -8)), 112, look(0, 0), 85), (65.2, Vector((0, 0, -41)), 188, look(0, 0), 85), (74.5, Vector((0, 0, -41)), 182, look(0, 0), 85),
        (77.5, Vector((0, -4, 1)), 40, look(0, 6), 85), (78.8, Vector((0, -4, 1)), 40, look(0, 6), 85), (81.2, Vector((40, 0, -8)), 98, look(-8, 8), 85), (84.2, Vector((40, 0, -8)), 98, look(-8, 8), 85), (87., Vector((1, -3, 0)), 22, look(0, 4), 85)]
KEYS = [(q[0] + (PAUSE if q[0] > 45.9 else 0), *q[1:]) for q in KEYS]
jn = join.Join(c, r, i1 + 9, B.tree([parts["ventricles"]]), dict(dark=R.flat("jd", "4a0f0f"), lip=R.flat("jl", "e58a7c"), thread=R.flat("jt", "3b6cff", 1, .6), steel=R.flat("js", "e8eef2", 1, .2, .25), hair=R.flat("jh", "2a1a10"))); J = jn.top
m = jn.gap.data.materials[0]; N, K = m.node_tree.nodes, m.node_tree.links; at = N.new("ShaderNodeAttribute"); at.attribute_name = "deep"; mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = B.srgb("7c2a26"); mx.inputs[7].default_value = B.srgb("1c0505"); K.new(at.outputs["Fac"], mx.inputs[0]); K.new(mx.outputs[2], node(m, "BSDF_PRINCIPLED").inputs["Base Color"]); node(m, "BSDF_PRINCIPLED").inputs["Roughness"].default_value = .9
for t0, aim, h, az, el, *hold in [(90.6, (2.4, -4, 2.5), 30, 14, 4, 93.2), (95, (2.6, -4, 4), 22, 12, 5, 97.3), (100.4, J + Vector((0, 0, .25)), 2.4, 8, 10), (103.3, J + Vector((0, 0, .15)), 1.9, 8, 10), (107.2, J, 1.6, 14, 12), (111.4, J, 1.5, 10, 12), (115.1, J + Vector((.12, 0, 0)), 1.15, 4, 12), (119.4, J, 1.35, -8, 12), (123.1, J + Vector((.05, 0, .15)), 1.7, -10, 11), (124.2, J + Vector((.2, 0, .7)), 3.6, -4, 9, 125.7), (128.5, J + Vector((0, 0, .2)), 8, 0, 6), (131.9, (1.2, -3, -1), 19, 2, 4, 133.4), (135, (0, -2, .5), 26, -8, 4), (140.1, (0, -2, .5), 25, -2, 4),
        (145.9, (0, 0, -2), 84, 0, 2), (150.2, (0, 0, -88), 1230, 0, 0, 154), (156.4, (330, 0, -22), 300, 9, 1, 160.), (164.4, (330, 0, -22), 292, 15, 1), (164 + ADD, (0, 0, -32), 176, 0, 0, 165.3 + ADD), (166.8 + ADD, (1.2, -2, -4.2), 27, 10, 5, 168.8 + ADD), (170. + ADD, (-.6, 0, 30.5), 40, 24, 4, 171.5 + ADD), (172.7 + ADD, (-1.4, -10, 3), 30, -14, 6, 174.5 + ADD), (177. + ADD, (0, 0, 4), 100, 0, 2), (180.6 + ADD, (0, 0, 6), 92, 0, 2)]:
    KEYS += [(q, Vector(aim), h, look(az, el), 85) for q in (t0, *hold)]

# ---- the second half -------------------------------------------------------------------------------------------------
TOP = [(2.7, 1.5, 9.7), (3.6, -2.6, 11.2)]; onwall = R.GRAFTS["chest"][0]; hanging = join.even([*TOP, (4.5, -5.6, 8), (4., -6.8, 3), (2.6, -6.3, J.z + 2.2), tuple(J + Vector((.27, -.5, 1.2))), tuple(J + Vector((.3, -.72, .88))), tuple(J + Vector((.3, -1.1, .72)))], 70); landed = jn.graft([*TOP, (4.6, -4.8, 8.6)])          # the free end is tipped towards us, so that it shows it is hollow
lima = R.living("lima", "1c9c7c", "52ecc4"); lining = B.tissue("lining", "c98a82", "eebfb2", .3, .5, 3., .05); clips = R.flat("clips", "dfe5ea", 1, .05, .25); hose = join.Hose("lima", 70, lima, 36, lining); twigs = join.Twigs([(.22, 200), (.36, 15), (.5, 170), (.64, -10), (.77, 195)], lima, clips); clamp = join.Clamp(R.flat("cs", "e8eef2", 1, .15, .25)); drip = beads(20, bright); throughway = [Vector(q) for q in landed] + list(c[i1 + 9:])
rt = B.tree([parts["ventricles"]]); seen = lambda X, Y: (lambda w: rt.ray_cast(Vector((w.x, -30, w.z)), Vector((0, 1, 0)))[0])(B.W(X, Y, 0))
tight2 = B.surface("tight2", (8.4, 8.4, [(120, 503), (108, 520), (99, 535), (97, 548)]), rt, gold, .4); foot2 = seen(114, 592) or seen(122, 600)
veinway = B.spline([(-2.3, -1.5, 3.6), (-4., -4.4, 2.6), (-6., -5., -.6), (-6., -4.4, -3.2), tuple(foot2 + Vector((0, -.25, .3))), tuple(foot2)], 14); vm = R.living("vein2", "3560b4", "78a8f0"); growing(vm); soft = [.235 + .022 * math.sin(i * .5) + .016 * math.sin(i * 1.27 + 1) for i in range(len(veinway))]; vein2 = B.tube("vein2", veinway, soft, vm, 28); twigs2 = join.Twigs([(.2, 185), (.43, 10), (.68, 175)], vm, clips, 1.1); twigs2.set(veinway, soft); B.attribute(vein2, "far", np.repeat(np.linspace(0, 1, len(veinway)), 28)); drip2 = beads(8, bright)
R.GAUGE = R.flat("gauge", "ffffff", 0, .8); facing = look(12, 12) @ Vector((0, 0, 1))
def measure(at, along, r_):
    """A bar straight across an artery, as wide as it is, with a tick at each end."""
    across = along.cross(facing).normalized(); up = facing.cross(across).normalized(); m_ = at + facing * (r_ + .04); a_, b_ = m_ - across * r_, m_ + across * r_
    return [B.tube("gauge", [p, (p + q) / 2, q], [.0075] * 3, R.GAUGE, 8) for p, q in ((a_, b_), (a_ - up * .05, a_ + up * .05), (b_ - up * .05, b_ + up * .05))], m_
def away_from(line, start, d): return next(k for k in start if (Vector(line[k]) - J).length >= d)
g1, g2 = away_from(c, range(i1 + 9, len(c)), .5), away_from(landed, range(len(landed) - 1, 0, -1), .42)
(bars1, mid1), (bars2, mid2) = measure(c[g1], (c[g1 + 1] - c[g1 - 1]).normalized(), r[g1]), measure(Vector(landed[g2]), Vector(landed[g2 + 1] - landed[g2 - 1]).normalized(), .14); gauges = bars1 + bars2
# the three risks, one at a time, each with a picture of its own
def body_at(x, y, z): return Vector((x, y, z)) - Vector(body.HEART)
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=6, radius=1); MIDB = body_at(0, 1.4, 167.2); brain_me = bpy.data.meshes.new("brain")
for q in bm.verts:
    n_ = q.co.copy(); fold = abs(B.noise.noise(n_ * 3.1 + Vector((3, 1, 2)))) * 1.5 + abs(B.noise.noise(n_ * 6.3)) * .5; cleft = math.exp(-(n_.x / .07) ** 2) * (n_.z > -.35); q.co = Vector((n_.x * 5.9, n_.y * 7.7, n_.z * (5.3 if n_.z > 0 else 3.6))) * (.93 + .13 * min(1, fold) - .13 * cleft)
bm.to_mesh(brain_me); bm.free(); brain_me.shade_smooth(); brain = bpy.data.objects.new("brain", brain_me); sc.collection.objects.link(brain); brain.location = MIDB
spotB = Vector((3.6, -4.2, 1.6)); B.attribute(brain, "short", [1 - ease((q.co - spotB).length, 2.2, 3.9) for q in brain_me.vertices]); bmat = R.flat("brainm", "e0b4a8"); bdull = dulling(bmat, "3a2f45"); brain_me.materials.append(bmat)
lodge = MIDB + spotB * 1.09; neckway = B.spline([(1.9, .6, 9.8), (2.0, .2, 14), (2.2, .6, 20), (2.2, -.4, 27), (3.4, -3.4, 32.4), tuple(lodge + Vector((1.1, -.3, -1.4))), tuple(lodge)], 14); nm = R.flat("neck", "d2453a", 0, .2); neck = B.tube("neck", neckway, np.linspace(.34, .2, len(neckway)).tolist(), nm, 28); clot = beads(1, R.flat("clot", "2a0d14", 1, 0))[0]
bloodm = R.flat("blood", "7d0a10", 1, .05, .12); node(bloodm, "BSDF_PRINCIPLED").inputs["Coat Weight"].default_value = .6
# bleeding: a wet film that spreads down over the heart from the join. Each place knows when the blood gets there
runs = [(((0, .1), (.3, -.7), (.5, -1.9), (1., -3.2), (1.2, -4.6), (1.7, -6.2)), .3, .62), (((.5, -1.9), (.35, -3.), (.45, -4.3), (.3, -5.6)), .24, .4), (((.9, -2.9), (1.7, -3.8), (2.1, -5.2)), .2, .36)]; lines_ = [(B.spline([(x, z, 0) for x, z in p], 10), a_, b_) for p, a_, b_ in runs]
wet_on = B.tree([parts["ventricles"], *left]); bx, bz = np.arange(-1.2, 3.4, .045), np.arange(.5, -7.4, -.045); places, cover_, when = [], [], []
for z in bz:
    for x in bx:
        h_ = wet_on.ray_cast(Vector((J.x + x, -30, J.z + z)), Vector((0, 1, 0)))[0]; best = -9.
        for li, a_, b_ in lines_: q_ = min(li, key=lambda q: (q.x - x) ** 2 + (q.y - z) ** 2); u_ = min(1, max(0, -q_.y / 6.2)); best = max(best, a_ + (b_ - a_) * u_ + .13 * B.noise.noise(Vector((x * 2.2, z * 1.1, 4))) - math.hypot(q_.x - x, q_.y - z))
        k_ = ease(best, 0, .09) if h_ else 0; cover_.append(k_); when.append(-z + .5 * B.noise.noise(Vector((x * 2.6, 0, 7))) + .5 * max(0, .25 - best)); places.append(h_ + Vector((0, -.02 - .09 * ease(best, 0, .25), 0)) if h_ else None)
wide_ = len(bx); faces_ = [(wide_ * i + j, wide_ * i + j + 1, wide_ * (i + 1) + j + 1, wide_ * (i + 1) + j) for i in range(len(bz) - 1) for j in range(wide_ - 1)]
faces_ = [f_ for f_ in faces_ if all(places[q] for q in f_) and max(cover_[q] for q in f_) > 0 and max(places[q].y for q in f_) - min(places[q].y for q in f_) < .5]
blood = bpy.data.objects.new("blood", bpy.data.meshes.new("blood")); blood.data.from_pydata([tuple(q or (0, 0, 0)) for q in places], [], faces_); blood.data.shade_smooth(); sc.collection.objects.link(blood); blood.data.materials.append(bloodm); B.attribute(blood, "cover", cover_); B.attribute(blood, "when", when)
N, K = bloodm.node_tree.nodes, bloodm.node_tree.links; a1, a2 = N.new("ShaderNodeAttribute"), N.new("ShaderNodeAttribute"); a1.attribute_name, a2.attribute_name = "cover", "when"; came = N.new("ShaderNodeMapRange"); came.inputs["To Min"].default_value, came.inputs["To Max"].default_value = 1, 0; K.new(a2.outputs["Fac"], came.inputs["Value"]); m1, blood_on = N.new("ShaderNodeMath"), N.new("ShaderNodeMath"); m1.operation = blood_on.operation = "MULTIPLY"; K.new(a1.outputs["Fac"], m1.inputs[0]); K.new(came.outputs[0], m1.inputs[1]); K.new(m1.outputs[0], blood_on.inputs[0]); blood_on.inputs[1].default_value = 0; K.new(blood_on.outputs[0], node(bloodm, "BSDF_PRINCIPLED").inputs["Alpha"])
germs = beads(26, R.flat("germ", "b9e04a", 1, .55)); sore = R.flat("sore", "8c1420", 0, .1)
st = B.tree([skin]); line_ = [st.ray_cast(Vector((-1.4, -40, z)), Vector((0, 1, 0)))[0] + Vector((0, -.05, 0)) for z in np.linspace(12, -4, 60)]; swell = B.tube("swell", line_, [.13] * len(line_), sore, 12); hm = ache.copy(); hm.name = "halo"; hq = next(n_ for n_ in hm.node_tree.nodes if n_.type == "MATH" and n_.operation == "MULTIPLY"); hp = node(hm, "BSDF_PRINCIPLED"); hp.inputs["Base Color"].default_value = hp.inputs["Emission Color"].default_value = B.srgb("e0483a"); hp.inputs["Emission Strength"].default_value = .25; on_skin = lambda x, z: st.ray_cast(Vector((x, -40, z)), Vector((0, 1, 0)))[0]
halo = bpy.data.objects.new("halo", bpy.data.meshes.new("halo")); gx, gz = np.linspace(-6.4, 3.6, 41), np.linspace(15.5, -7.5, 61); halo.data.from_pydata([tuple(on_skin(x, z) + Vector((0, -.09, 0))) for z in gz for x in gx], [], [(41 * i + j, 41 * i + j + 1, 41 * i + j + 42, 41 * i + j + 41) for i in range(60) for j in range(40)]); halo.data.shade_smooth(); halo.data.materials.append(hm); sc.collection.objects.link(halo)
B.attribute(halo, "flush", [max(0, 1 - math.hypot(max(0, abs(x + 1.4) - .3) / 3.6, max(0, abs(z - 4) - 7.2) / 3.4) * (1 + .3 * B.noise.noise(Vector((x * .5, z * .5, 1))))) ** 1.5 for z in gz for x in gx]); fa = hm.node_tree.nodes.new("ShaderNodeAttribute"); fa.attribute_name = "flush"; hm.node_tree.links.new(fa.outputs["Fac"], hq.inputs[0])
# the healed cut: a fine pink line in the skin, with the skin round it just visible, so that it lies on the body and does not read as a rod inside it
scar = bpy.data.objects.new("scar", bpy.data.meshes.new("scar")); gx, gz = np.linspace(-4.4, 1.6, 97), np.linspace(13.6, -5.6, 121); bend = lambda z: -1.4 + .07 * math.sin(z * .9) + .04 * math.sin(z * 2.3); scar.data.from_pydata([tuple(on_skin(x, z) + Vector((0, -.05, 0))) for z in gz for x in gx], [], [(97 * i + j, 97 * i + j + 1, 97 * i + j + 98, 97 * i + j + 97) for i in range(120) for j in range(96)]); scar.data.shade_smooth(); sc.collection.objects.link(scar)
ends = lambda z: ease(z, -5.2, -4.2) * (1 - ease(z, 12., 13.2)); dots_ = [(sg * .42, z) for z in np.linspace(11.6, -3.8, 13) for sg in (-1, 1)]
cutline = [math.exp(-((x - bend(z)) / (.19 + .04 * math.sin(z * 3.1))) ** 2) * ends(z) for z in gz for x in gx]; stitched = [max(math.exp(-(((x - bend(z) - dx) / .1) ** 2 + ((z - dz) / .1) ** 2)) for dx, dz in dots_) for z in gz for x in gx]; round_ = [math.exp(-((x - bend(z)) / 1.5) ** 2) * ends(z) for z in gz for x in gx]
B.attribute(scar, "line", [max(a_, .7 * b_) for a_, b_ in zip(cutline, stitched)]); B.attribute(scar, "cover", [min(1, max(.95 * a_, .6 * b_, .42 * q_)) for a_, b_, q_ in zip(cutline, stitched, round_)])
scarm = R.flat("scarm", "e3b59f", 0, .05, .5); scar.data.materials.append(scarm); N, K = scarm.node_tree.nodes, scarm.node_tree.links; p_ = node(scarm, "BSDF_PRINCIPLED"); at = N.new("ShaderNodeAttribute"); at.attribute_name = "line"; mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = B.srgb("a9cbd8"); mx.inputs[7].default_value = B.srgb("ecc3b6"); K.new(at.outputs["Fac"], mx.inputs[0]); K.new(mx.outputs[2], p_.inputs["Base Color"])
at = N.new("ShaderNodeAttribute"); at.attribute_name = "cover"; healed = N.new("ShaderNodeMath"); healed.operation = "MULTIPLY"; healed.inputs[1].default_value = 0; K.new(at.outputs["Fac"], healed.inputs[0]); K.new(healed.outputs[0], p_.inputs["Alpha"])
sm = R.flat("sutures", "33202a", 0, 0); sutures = [B.tube("suture", [on_skin(-1.4 + q, z) + Vector((0, -.12, 0)) for q in (-.75, -.4, 0, .4, .75)], [.075] * 5, sm, 6) for z in np.linspace(11.2, -3.2, 12)]
few = skin.copy(); few.data = skin.data.copy(); sc.collection.objects.link(few); B.apply(few, "DECIMATE", ratio=.16); few.data.shade_smooth()
def crowdglass(name): m_ = glass.copy(); m_.name = name; m_.node_tree.nodes; q = node(m_, "BSDF_PRINCIPLED"); q.inputs["Emission Color"].default_value = B.srgb("9ac3d4"); q.inputs["Emission Strength"].default_value = .35; return m_, next(n_ for n_ in m_.node_tree.nodes if n_.type == "MATH")
(cm, ck), (lost, lk) = crowdglass("crowd"), crowdglass("lost"); others = []
for i in range(20):
    for j_ in range(5):
        if (i, j_) == (9, 2): continue
        o = few if not others else bpy.data.objects.new("other", few.data.copy()); o.data.materials.clear(); o.data.materials.append(lost if (i, j_) == (14, 3) else cm); o.location = ((i - 9) * 75, 0, (j_ - 2) * 205); others.append(o)
        if o is not few: sc.collection.objects.link(o)


# three people for whom the figure is lower: each has a picture of the reason, a symbol above, and an arrow that rises. No numbers: the words give none
BASE = [Vector((x, 0, 0)) for x in (210, 330, 450)]; amber = "ffb347"
def lamp(name, col, glow_=.5): m_ = R.flat(name, col, 0, glow_); return m_
def moved(o, by): o.location = o.location + by; return o
def solid(name, pts, thick, m_): vs = [(x, -thick, z) for x, z in pts] + [(x, thick, z) for x, z in pts]; k_ = len(pts); me = bpy.data.meshes.new(name); me.from_pydata(vs, [], [tuple(range(k_)), tuple(range(2 * k_ - 1, k_ - 1, -1))] + [(i, i + k_, (i + 1) % k_ + k_, (i + 1) % k_) for i in range(k_)]); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(m_); return o
trio = []
for i in range(3):
    m_, k_ = crowdglass(f"trio{i}"); m_.name = f"trio{i}"
    if i == 1:
        keep = (pose.LEAN, pose.BOW, dict(pose.HOLD)); pose.LEAN, pose.BOW = 21., 9.; pose.HOLD.update(held=(25.5, -17., 104.), point=(-.12, -.95, -.25), face=(-1., 0, 0), joints=(.95, 1.35, 1.1)); o = pose.figure(1., .8); rows_ = pose.arm(1., True); fingers_ = [np.array([q[:3] for q in g_[0]]) for g_ in rows_[-4:]]; grip_ = np.mean([(g_[0] + g_[1] + g_[2] + g_[3]) / 4 for g_ in fingers_], axis=0); grip_ = Matrix(pose.lean(1., False)) @ Vector((-grip_[0], grip_[1], grip_[2])); print("grip", grip_); pose.LEAN, pose.BOW = keep[:2]; pose.HOLD.update(keep[2])
    else: o = skin.copy(); o.data = skin.data.copy(); sc.collection.objects.link(o)
    o.data.materials.clear(); o.data.materials.append(m_); o.location = BASE[i]; trio.append((o, m_, k_))
SY = Vector((0, 0, 74)); sym = [lamp(f"sym{i}", amber, .7) for i in range(3)]; circle = lambda r_, n_=49: [(r_ * math.sin(a_), r_ * math.cos(a_)) for a_ in np.linspace(0, 2 * math.pi, n_)]
def wire(name, pts, r_, m_): return B.tube(name, [Vector((x, 0, z)) for x, z in pts], [r_] * len(pts), m_, 10)
clock = [wire("clock", circle(15), 1.3, sym[0])] + [wire("tick", [(12.6 * math.sin(a_), 12.6 * math.cos(a_)), (10.4 * math.sin(a_), 10.4 * math.cos(a_))], .7, sym[0]) for a_ in np.linspace(0, 2 * math.pi, 13)[:-1]]; hands = [wire("hand", [(0, -1.5), (0, 10.5)], .9, sym[0]), wire("hand", [(0, -1.5), (0, 7.)], 1.1, sym[0])]
glassy = [(-10, 15), (10, 15), (9, 11), (1.2, .6), (1.2, -.6), (9, -11), (10, -15), (-10, -15), (-9, -11), (-1.2, -.6), (-1.2, .6), (-9, 11)]; hourglass = [wire("hour", glassy + glassy[:1], .9, sym[1]), solid("sandtop", [(-5.4, 6.4), (5.4, 6.4), (.7, .6), (-.7, .6)], 1.2, sym[1]), solid("sandlow", [(-8, -13.6), (8, -13.6), (0, -5.5)], 1.2, sym[1])]
a4, b4 = 4.6, 14; cross = [solid("cross", [(-a4, b4), (a4, b4), (a4, a4), (b4, a4), (b4, -a4), (a4, -a4), (a4, -b4), (-a4, -b4), (-a4, -a4), (-b4, -a4), (-b4, a4), (-a4, a4)], 2, sym[2])]
for i, group in enumerate(([*clock, *hands], hourglass, cross)): [moved(o, BASE[i] + SY) for o in group]
up = [lamp(f"up{i}", "ff6b4a", .8) for i in range(3)]; arrows = [solid(f"arrow{i}", [(-3, 0), (3, 0), (3, 20), (8, 20), (0, 31), (-8, 20), (-3, 20)], 1.6, up[i]) for i in range(3)]
stickm = lamp("stick", "c9a27a", .1); stick = [B.tube("stick", [Vector(q) - Vector(body.HEART) + BASE[1] for q in (grip_ + Vector((.3, 1., 9)), grip_, (grip_.x - 1.4, grip_.y - 5, .8))], [1.25, 1.2, 1.], stickm, 16)]; knob = beads(1, stickm)[0]; knob.location = grip_ + Vector((.3, 1., 9.6)) - Vector(body.HEART) + BASE[1]; knob.scale = (2.1, 2.1, 1.8); stick.append(knob)
organ = [lamp("lungs", "ff9d8a", .45), lamp("kidney", "ff7a5c", .55), lamp("pancreas", "ffd27a", .6)]
def lung(sg): return B.balls("lung", [(Vector((sg * (4.6 + 4.4 * math.sin(math.pi * u_ * .62)), 1.5, 12.5 - 24 * u_)), 2.3 + 3.6 * u_ ** .7, 1.15) for u_ in np.linspace(0, 1, 9)], organ[0], .5, 8)
inside_ = [lung(-1), lung(1)] + [B.balls("kidney", [(Vector((sg * (5.6 + .9 * math.cos(u_)), 6.5, -21 + 3.4 * math.sin(u_))), 2.1, .9) for u_ in np.linspace(-1.5, 1.5, 7)], organ[1], .3, 5) for sg in (-1, 1)] + [B.balls("pancreas", [(Vector((x_, 1.5, -16.5 + .22 * x_)), 1.5 - .06 * abs(x_ + 2), .9) for x_ in np.linspace(-4, 8.5, 12)], organ[2], .25, 5)]
[moved(o, BASE[2]) for o in inside_]
racem = lamp("race", "ff4a30", .8); race = B.balls("race", [(Vector((1.2 + .9 * i, -1, -.5 - 1.7 * i)), 4.3 - .45 * i, .85) for i in range(4)], racem, .4, 6); race.location = BASE[0]
extras = [q[0] for q in trio] + clock + hands + hourglass + cross + arrows + stick + inside_ + [race]


def reasons(R_):
    """The section after 99 in 100, in the film's real time."""
    far_off = R_ < 154.2 or R_ > 168.8
    for o in extras: o.hide_render = far_off
    if far_off: return
    whole = on(R_, 154.6, 156.2, 165., 167.6); starts = (155.4, 158.3, 161.2); lit = [ease(R_, q, q + .8) for q in starts]; now = [on(R_, q, q + .6, q + 2.6, q + 3.4) for q in starts]
    for i, (o, m_, k_) in enumerate(trio): k_.inputs[1].default_value = whole * (.45 + 1.1 * lit[i]); alpha(sym[i], whole * lit[i]); glow(sym[i], .45 + .5 * now[i]); alpha(up[i], whole * ease(R_, starts[i] + .5, starts[i] + 1.1)); g_ = .15 + .85 * ease(R_, starts[i] + .5, starts[i] + 1.8); arrows[i].scale = (1, 1, g_); arrows[i].location = BASE[i] + Vector((27, 0, 59))
    for o, w_ in zip(hands, (2.6, .35)): o.rotation_euler = (0, R_ * w_ * 2, 0)
    alpha(stickm, whole * (.25 + .75 * lit[1])); [alpha(m_, whole * .85 * lit[2] * (.75 + .25 * math.sin((R_ - 161) * 4))) for m_ in organ]
    alpha(racem, whole * lit[0]); s_ = 1 + .13 * abs(math.sin((R_ - 155) * 7.5)); race.scale = (s_,) * 3


def second(T):
    reasons(T)
    crowd_gone = 1 - on(T, 154.4, 156.)
    if T > 154.4: T = 154.4 + (T - 154.4) * 5.6 / (5.6 + ADD) if T < 160 + ADD else T - ADD       # the section above was put in: from here the older times run later
    late = T > HALF
    for o in [hose.ob, clamp.grip, *clamp.jaws, tight2, vein2, *[q for t_ in (twigs, twigs2) for w_ in t_.parts for q in w_], scar, *gauges, *others, *drip, *drip2, brain, neck, clot, blood, *germs, swell, halo, *sutures]: o.hide_render = True
    jn.show(0, 0, False); jn.hair.hide_render = True
    if not late: return
    gobj["chest"].hide_render = True; hose.ob.hide_render = False
    half = halves[1][0]; M = half.matrix_basis @ Matrix.Translation(homes[1]).inverted(); pin = ease(T, 88.5, 89.6); wall_ = [M @ q for q in onwall]; wall_[0] = wall_[0].lerp(Vector(TOP[0]), pin); wall_[1] = wall_[1].lerp(Vector(TOP[1]), pin); wall_ = join.even([tuple(q) for q in wall_], 70)
    u = np.linspace(0, 1, 70); free_ = np.clip((ease(T, 90.4, 93.2) * 1.7 - (1 - u) * .7), 0, 1); free_ = (free_ * free_ * (3 - 2 * free_))[:, None]; land = ease(T, 103.8, 107.)
    p_ = wall_ * (1 - free_) + hanging * free_ + np.outer(free_[:, 0] * (1 - free_[:, 0]) * 2, (0, -1.2, 0)); p_ = p_ * (1 - land) + landed * land; off = ease(T, 123.9, 125.); wide = .2 - .06 * ease(T, 89.6, 100); held = .45 * ease(T, 89.6, 90.4) * (1 - ease(off, 0, .35)); hose.set(p_, wide * (1 - held * np.exp(-((np.arange(70) - 62) / 1.1) ** 2)), jn.foot(36) if land > 0 else None, 12, land); twigs.set(p_, [wide] * 70) if pin >= 1 else None
    glow(lima, .1 + .8 * on(T, 93.5, 94., 94.1, 94.8)); alpha(lima, .5 + .5 * pin)
    if 89.6 < T < 125: clamp.set(Vector(p_[62]), Vector(p_[64] - p_[60]).normalized(), Vector((0, -1, 0)).lerp(jn.out, land), wide * (1 - held), off); [setattr(o, "hide_render", off >= 1) for o in (clamp.grip, *clamp.jaws)]
    b_ = .18 + .27 * on(T, 88.5, 89.6) - .45 * on(T, 95, 97.3) + .52 * on(T, 140., 140.8); b_ *= 1 - on(T, 142.2, 143.6)
    for m_ in (bone, gristle, cutbone): alpha(m_, b_)
    shut = 1 - ease(T, 140.6, 142.2)
    for (h_, obs), home, sg in zip(halves, homes, (-1, 1)):
        h_.location = home + Vector((sg * 4.4 * shut, 0, 0)); h_.rotation_euler = (0, 0, math.radians(-sg * 8 * shut))
        for o in obs: o.hide_render = b_ <= .004
    away = 1 - on(T, 138.6, 140)
    for k_, o in tobj.items(): o.hide_render = away <= 0; tube[k_][0].node_tree.nodes["show"].inputs[1].default_value = .1 * away
    [alpha(m_, away * q_) for m_, q_ in mm]
    for o in rig: o.hide_render = away <= 0
    close = 98.5 < T < 124.6
    for obs, line in heartflow:
        put(obs, line, T * .16, .2 if line is L["lad"][0] else .17, not close and (T < 98.5 or line not in (L["lad"][0], L["diagonal_2"][0])))
        if T < 98.5 and line in (L["lad"][0], L["diagonal_2"][0]): [setattr(o, "hide_render", i % 3 > 0) for i, o in enumerate(obs)]
    if T > 124.6:
        put(drip, throughway, (T - 124.6) * .13, .165, True); front = ease(T, 124.6, 128.)
        for i, o in enumerate(drip): o.hide_render = ((T - 124.6) * .13 + i / len(drip)) % 1 > front * 1.02
    dull.inputs[1].default_value = .8 * (1 - on(T, 126.8, 131.5))
    sewing = 113 <= T < 119.4; jn.show(ease(T, 101, 103), 0 if T < 113 else min(1, (T - 113) / 6.3), sewing); jn.hair.hide_render = not 111.7 < T < 119.8; s_ = 1 - on(T, 111.7, 112.6, 119.2, 119.8); jn.hair.location = jn.side * (1.6 * s_)
    alpha(R.GAUGE, on(T, 107.6, 108.2, 110.8, 111.4)); [setattr(o, "hide_render", not 107.6 < T < 111.4) for o in gauges]
    for o in left[-1:]: o.hide_render = False
    if T > 133.6: tight2.hide_render = False; vein2.hide_render = T < 134; vm.node_tree.nodes["reach"].outputs[0].default_value = ease(T, 134, 136.4) * 1.01; twigs2.set(veinway, soft, ease(T, 134, 136.4)); put(drip2, veinway, T * .22, .22, T > 136.4)
    glow(gold, .35 + 1.3 * on(T, 137.1, 137.8, 137.9, 138.8)); marked.hide_render = False
    crowd = on(T, 146.8, 150.) * crowd_gone; gl.inputs[1].default_value = .2 + 1.4 * on(T, 141, 144); skin.hide_render = False
    healed.inputs[1].default_value = on(T, 142.5, 144.5); scar.hide_render = T < 142.5
    ck.inputs[1].default_value = 1.5 * crowd; lk.inputs[1].default_value = 1.5 * crowd * (1 - .82 * on(T, 150.6, 151.6))
    for o in others: o.hide_render = crowd <= 0
    same = node(glass, "BSDF_PRINCIPLED").inputs; same["Emission Color"].default_value = B.srgb("9ac3d4"); same["Emission Strength"].default_value = .5 * crowd         # in the crowd he is as bright as anybody: only one figure may look dim
    # bleeding: blood leaves the join and runs down over the heart
    bl = on(T, 166.6, 167.1, 169., 169.6); front_ = -.6 + 7.6 * ease(T, 166.5, 169.); came.inputs["From Min"].default_value, came.inputs["From Max"].default_value = front_, front_ + .18; blood_on.inputs[1].default_value = .97 * bl; blood.hide_render = bl <= 0
    # stroke: a clot goes up the neck and sticks in the brain, and that part goes dark
    sk = on(T, 169., 169.7, 171.7, 172.3); brain.hide_render = neck.hide_render = clot.hide_render = sk <= 0; alpha(bmat, sk); alpha(nm, .75 * sk); k_ = ease(T, 169.4, 170.7) * (len(neckway) - 1); clot.location = neckway[min(len(neckway) - 1, int(k_))]; clot.scale = (.5 * sk,) * 3; bdull.inputs[1].default_value = .97 * ease(T, 170.6, 171.3)
    # infection: the healed line turns red and swells, and germs gather on it
    inf = on(T, 171.9, 172.7, 174.6, 175.4); swell.hide_render = inf <= 0; alpha(sore, .95 * inf); alpha(sm, inf); [setattr(o, "hide_render", inf <= 0) for o in sutures]; halo.hide_render = inf <= 0; hq.inputs[1].default_value = .75 * inf * ease(T, 172.2, 173.8)
    for i, o in enumerate(germs): at = line_[int((i + .5) / 26 * (len(line_) - 1))]; sg = 1 if i % 2 else -1; k_ = ease(T, 172.1 + .03 * i, 172.9 + .03 * i); far_ = .75 + 4.5 * (1 - k_) + .35 * math.sin(i * 1.9); o.hide_render = True; q = at + Vector((sg * far_, 0, .5 * math.sin(i * 2.7 + T * 2))); h_ = st.ray_cast(Vector((q.x, -40, q.z)), Vector((0, 1, 0)))[0]; o.location = (h_ or q) + Vector((0, -.22, 0)); s0 = .2 * inf * k_; o.scale = (s0 * 1.7, s0, s0)
    if T > 164: gl.inputs[1].default_value = 1.6 - .75 * on(T, 165.8, 166.8, 171.6, 172.4) + 2.4 * on(T, 171.6, 172.4, 174.8, 176.)


def film(T):
    t = old(T)
    for p, q in zip(KEYS, KEYS[1:]):
        if T <= q[0]: break
    k = ease(T, p[0], q[0]); h = math.exp(math.log(p[2]) + (math.log(q[2]) - math.log(p[2])) * k); lens = math.exp(math.log(p[4]) + (math.log(q[4]) - math.log(p[4])) * k)
    go = k if abs(math.log(q[2] / p[2])) < .4 else (h - p[2]) / (q[2] - p[2])                    # when zooming a long way, the aim moves in step with the size of the picture
    rot = p[3].slerp(q[3], k); mid = p[1].lerp(q[1], go); cam.data.lens = lens; cam.rotation_quaternion = rot; cam.location = mid + rot @ Vector((0, 0, h * lens / 20.25))
    glowing = on(t, 11.7, 13.2); reach = 99 if t > 11 else 24 * ((t - 7.5) / 3.4); red.node_tree.nodes["reach"].outputs[0].default_value = gold.node_tree.nodes["reach"].outputs[0].default_value = reach
    s = ease(t, 17.4, 22); sheet.matrix_world = X @ Matrix.Translation((-real.dx / real.s, 7 + 14 * s, -real.dy / real.s)) @ Matrix.Rotation(math.pi / 2, 4, "X"); mix.inputs[0].default_value = 1 - s; em.inputs[1].default_value = .3 + .6 * on(t, 2, 3); sheet.hide_render = s >= 1
    ghost = on(t, 19, 23.4) ** 1.6; vis = ghost > .004
    for o in parts.values(): o.hide_render = not vis
    for o in rest: o.hide_render = ghost < .5
    for o in veins: o.hide_render = ghost < .8
    [alpha(m_, ghost) for m_ in skins]; part_ = 1 - .9 * on(t, 27.3, 28.5, 36.5, 38); [alpha(m_, ghost * part_) for m_ in front.values()]
    dull.inputs[1].default_value = .8 * on(t, 33, 36)
    shown = on(t, 28.6, 29.2, 33.7, 34.4); cut = shown > 0; [alpha(o.data.materials[0], shown) for o in cutaway]; gold.node_tree.nodes["show"].inputs[1].default_value = 1 - on(t, 28.7, 29.3, 33.5, 34.1)      # it fades, so that the artery does not snap from open to yellow
    for o in cutaway: o.hide_render = not cut
    for o in left + [tight, marked]: o.hide_render = t < 7.5
    tight.hide_render = tight.hide_render or cut; marked.hide_render = glowing < .5; glow(gold, .35 + .9 * on(t, 11.7, 12.4, 12.6, 13.6) + .9 * on(t, 43.4, 43.9, 44., 44.6) + .9 * on(t, 85.5, 87))
    flowing = 23.7 < t < 50 or t > 84.8
    for obs, line in heartflow:
        r_ = .2 if line is L["lad"][0] else .17; put(obs, line, T * .16, r_ * max(.001, 1 - on(t, 28.3, 28.7, 34.4, 34.9)), flowing and not 28.7 < t < 34.4)
        if t > 33 and line in (L["lad"][0], L["diagonal_2"][0]):            # little gets past the narrowing, in keeping with the words
            for i, o in enumerate(obs): o.hide_render = o.hide_render or i % 3 > 0
    for i, o in enumerate(inner):                                         # they crowd before the narrowing and thin out after it
        u = (t * .11 + i / 16) % 1; k_ = u ** .62 if u < .6 else .728 + (u - .6) * .68; o.hide_render = not cut or (u > .62 and i % 2); x = min(n - 2, int(k_ * (n - 1))); lane = math.sin(i * 2.4) * max(0, free[x] - .055); o.location = cc[x].lerp(cc[x + 1], k_ * (n - 1) - x) + side[x] * lane + VIEW * .02; o.scale = (.042 * shown,) * 3
    drawn, gone = on(t, 46.6, 49.4), on(t, 50.5, 53)
    for i, o in enumerate(dots): u = i / (len(dots) - 1); o.location = way[int(u * (len(way) - 1))]; o.scale = (.17 * (1 + .35 * math.sin(max(0, t - 49.4) * 7 - i * .5) * on(t, 49.4, 49.6)) * (1 - gone),) * 3; o.hide_render = not (46.6 < t < 53 and u <= drawn)
    open_ = on(t, 75.8, 77.8); inside = on(t, 74.6, 75.6); gl.inputs[1].default_value = on(t, 51, 54) * (1 - .8 * inside); skin.hide_render = t < 51
    show = on(T, 37.2, 39.2, 43.7, 45.3); act = on(T, 38.3, 40.) * (1 - on(T, 43.6, 45.2)); step = round(act * 13); grip = act if T < 43 else act
    if t < 51: gl.inputs[1].default_value = show * 1.7
    for i, o in enumerate(hurt): o.hide_render = show <= 0 or i != step
    beat = .5 + .5 * math.sin((T - 39.) * 2 * math.pi * 1.15); hot.inputs[1].default_value = on(T, 38.6, 40.) * (1 - on(T, 43.4, 44.8)) * (.24 + .22 * beat); pain.hide_render = hot.inputs[1].default_value <= .003; pain.location = seat; pain.scale = (11. + 2.2 * beat,) * 3
    turn = pose.lean(step / 13)
    for o in inchest:
        if step: o.matrix_world = turn @ (Matrix.LocRotScale(o.location, None, o.scale) if o.name.startswith("bead") else Matrix())
        elif not o.name.startswith("bead"): o.matrix_world = Matrix()
    times = {"chest": (58.8, 60.4), "leg": (63, 65), "forearm": (66.2, 67.8)}
    for k_, (m_, q_, w_) in graft.items(): u = on(t, *times[k_]); gobj[k_].hide_render = u <= 0; alpha(m_, u * (1 - .72 * on(t, 69.4, 70.4)) * (1 - .7 * on(t, 84.6, 86.2)) * (1 - on(t, 74.6, 75.6) * (k_ != "chest"))); glow(m_, .9 * (1 + .8 * on(t, *times[k_]) * (1 - ease(t, times[k_][1], times[k_][1] + 1))))
    sp = on(t, 69.6, 70.8, 74.2, 75.2); alpha(spare, sp)
    for o, line, obs in helpers: o.hide_render = sp <= 0; put(obs, line, t * .3, .55 if line[0].z > -20 and abs(line[0].x) < 10 else .8, sp > .5)
    clear = on(t, 84.6, 86.2)                                              # for the last look at the heart, what stands in front of it fades
    for m_ in (bone, gristle, cutbone): alpha(m_, inside * (1 - .82 * clear))
    for (h_, obs), home, sg in zip(halves, homes, (-1, 1)):
        h_.location = home + Vector((sg * 4.4 * open_, 0, 0)); h_.rotation_euler = (0, 0, math.radians(-sg * 8 * open_))
        for o in obs: o.hide_render = inside <= 0
    h_ = halves[1][0]; gobj["chest"].matrix_world = h_.matrix_basis @ Matrix.Translation(homes[1]).inverted()      # the chest artery is still on the chest wall, so it goes with it
    machine = on(t, 79, 80.2); [alpha(m_, machine * q_) for m_, q_ in mm]
    for o in rig: o.hide_render = machine <= 0
    joined = on(t, 80, 81.2)
    for k_, o in tobj.items(): o.hide_render = joined <= 0; tube[k_][0].node_tree.nodes["reach"].outputs[0].default_value = joined * 1.01; tube[k_][0].node_tree.nodes["show"].inputs[1].default_value = 1 - .9 * clear; put(tb[k_], tube[k_][1], (t - 81) * .22, .95, 81.1 < t < 85.4)


POINTS = {"Narrowing": lambda: c[(i0 + i1) // 2], "Plaque": lambda: cc[int(n * .56)] + side[int(n * .56)] * R0 * .7, "Short of blood": lambda: c[-14], "Chest": lambda: R.GRAFTS["chest"][0][4], "Leg": lambda: R.GRAFTS["leg"][0][4], "Forearm": lambda: R.GRAFTS["forearm"][0][2], "Heart-lung machine": lambda: R.STAND + Vector((-24, -10, 108)), "xray": lambda: MID, "Still joined here": lambda: Vector((3.3, -1.2, 10.9)), "2 to 3 mm": lambda: mid1, "2 to 3 mm, graft": lambda: mid2, "Human hair": lambda: jn.hair.matrix_world @ (J + jn.side * .45 + jn.down * .1), "Clamp": lambda: clamp.grip.matrix_world.translation, "Second graft (vein)": lambda: veinway[len(veinway) // 2], "Narrowings remain": lambda: c[(i0 + i1) // 2], "Bleeding": lambda: Vector((J.x + .8, J.y - .4, J.z - 2.6)), "Stroke": lambda: lodge, "Urgent operation": lambda: BASE[0] + Vector((0, 0, -141)), "Older age": lambda: BASE[1] + Vector((0, 0, -141)), "Other illness": lambda: BASE[2] + Vector((0, 0, -141)), "Such as lung, kidney or diabetes": lambda: BASE[2] + Vector((0, 0, -155)), "Wound infection": lambda: line_[20]}
if a.at: todo = [(f"t{float(q):05.1f}", float(q)) for q in a.at.split(",")]
else: i, k = map(int, a.part.split("/")); todo = [(f"{f:05d}", f / a.fps) for f in range(i, round(END * a.fps), k) if a.first <= f <= a.last]
if a.whole:
    fine = os.path.join(a.out, "..", "figure-in-pain-fine.npz"); STEPS = 48
    if not os.path.exists(fine): sys.exit("make figure-in-pain-fine.npz first: whole_poses.py")
    z = np.load(fine); poses = []
    for i in range(STEPS + 1): me = bpy.data.meshes.new("whole"); me.from_pydata(z[f"v{i}"].tolist(), [], z[f"f{i}"].tolist()); me.shade_smooth(); me.materials.append(glass); o = bpy.data.objects.new("whole", me); sc.collection.objects.link(o); poses.append(o)
    # clip seconds: camera aim, height of the frame, az, el. Before 0 it pulls out of the heart, 0 to 7.2 is the clip Omni changes, after that it goes back in to the heart
    WHOLE = [(-2.5, (1.5, -3, -2), 17, 10, 4), (0, (0, -4, -43), 200, 24, 1), (3.6, (0, -4, -43), 200, 24, 1), (7.2, (0, -10, -6), 118, 27, 1), (9.2, (1, -1, 1.5), 27, 2, 4)]
    todo = [(f"{f:05d}", f / 24 - 2.5) for f in range(int(a.part.split("/")[0]), 282, int(a.part.split("/")[1])) if a.first <= f <= a.last] if not a.at else todo


def whole(s):
    T = 36.9 + (s + 2.5) * 1.3 / 2.5 if s < 0 else 38.2 if s < 7.2 else 45.2 + (s - 7.2) * .2; film(T); second(T)                   # times when nothing leans, so the lean below is the only one
    gl.inputs[1].default_value = 1.7 * ease(s, -2.3, -.9) * (1 - ease(s, 8.1, 9.2)); act = ease(s, 2.4, 4.8) * (1 - ease(s, 7.2, 8.8)); n_ = round(act * STEPS)
    for o in hurt: o.hide_render = True
    pain.hide_render = True
    for i, o in enumerate(poses): o.hide_render = i != n_ or gl.inputs[1].default_value <= .002
    turn = pose.lean(n_ / STEPS)
    for o in inchest: o.matrix_world = turn @ (Matrix.LocRotScale(o.location, None, o.scale) if o.name.startswith("bead") else Matrix())
    for p, q in zip(WHOLE, WHOLE[1:]):
        if s <= q[0]: break
    k = ease(s, p[0], q[0]); h = math.exp(math.log(p[2]) + math.log(q[2] / p[2]) * k); go = k if abs(math.log(q[2] / p[2])) < .4 else (h - p[2]) / (q[2] - p[2])
    if 3.6 < s < 7.2: h = p[2] + (q[2] - p[2]) * k; go = k                              # as in the clip already sent to Omni
    mid = Vector(p[1]).lerp(Vector(q[1]), go); rot = look(p[3] + (q[3] - p[3]) * k, p[4] + (q[4] - p[4]) * k); cam.data.lens = 85; cam.rotation_quaternion = rot; cam.location = mid + rot @ Vector((0, 0, h * 85 / 20.25))
    global hurts; hurts = turn @ seat, turn @ (seat + Vector((0, 0, 10)))


if a.whole: POINTS |= {"Pain": lambda: hurts[0], "Pain and 10 cm": lambda: hurts[1]}
if a.jpg: sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 93
for name, t in todo:
    path = f"{a.out}/{name}.{'jpg' if a.jpg else 'png'}"
    if os.path.exists(path) and not a.at: continue
    (whole(t) if a.whole else (film(t), second(t))); bpy.context.view_layer.update(); json.dump({"t": t, "points": {k: [round(float(q), 4) for q in world_to_camera_view(sc, cam, f())] for k, f in POINTS.items()}}, open(f"{a.out}/{name}.json", "w")); sc.render.filepath = path; t0 = time.time(); bpy.ops.render.render(write_still=True); print("FRAME", name, round(time.time() - t0, 2), flush=True)
print("DONE", len(todo))
