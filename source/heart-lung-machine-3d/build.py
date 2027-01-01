"""A heart-lung machine, plain and unbranded. Centimetres from the middle of its floor: x to the right, y away from you, z up.

    <blender python> build.py check | view --out <folder> [--shots film,front,corner,pump,glass]

What is on it, how each part is made and where it sits: the labelled photographs in Ghosh, Falter and Perrino, Cardiopulmonary Bypass, 2nd ed., 2015,
ch. 1, figs 1.1, 1.5 and 1.7 (publisher's free excerpt), and the labelled reservoir and oxygenator in the Wiley excerpt 9781394366163, figs 1.1 to 1.3.
No maker's shape, name or screen is copied. Every size is an ESTIMATE from the photographs; no measured drawing was found.
"""
import argparse, math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bpy, bmesh
from mathutils import Matrix, Vector
import build as B

WIDE, PUMPS, EACH = 74., 4, 17.6
RES = (-29., -9.)                # the reservoir and the oxygenator hang here, on the side nearest the patient
CLEAR = dict(clear=.09, lid=.16)            # how solid each see-through part is when the machine is fully shown


def mat(n, col, rough=.5, metal=0., glow=0., alpha=1., coat=0.):
    m = bpy.data.materials.new("hlm_" + n); b = next(q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED"); c = B.srgb(col)
    for k, v in {"Base Color": c, "Roughness": rough, "Metallic": metal, "Emission Color": c, "Emission Strength": glow, "Alpha": alpha, "Coat Weight": coat}.items(): b.inputs[k].default_value = v
    return m


def materials():
    return dict(shell=mat("shell", "d9dde0", .42, coat=.2), grey=mat("grey", "7f8b94", .45, coat=.2), dark=mat("dark", "2b3138", .5), rubber=mat("rubber", "17191c", .8), steel=mat("steel", "c9ced3", .28, .9), screen=mat("screen", "0d1b22", .2, coat=.5), teal=mat("teal", "5fd6c0", .5, glow=.9), amber=mat("amber", "f0b04a", .5, glow=.8), coral=mat("coral", "ef7a6a", .5, glow=.8),
                clear=mat("clear", "dfeaf0", .12, alpha=CLEAR["clear"], coat=.6), lid=mat("lid", "dfeaf0", .1, alpha=CLEAR["lid"], coat=.8), venous=mat("venous", "64101c", .3, glow=.10, coat=.2), arterial=mat("arterial", "dc222c", .3, glow=.16, coat=.2), fabric=mat("fabric", "e6e8ef", .9), blue=mat("blue", "2f5fc4", .4), red=mat("red", "c8242c", .4))


def obj(n, bm, m, smooth=True, bevel=0., seg=3):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(n); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("hlm_" + n, me); bpy.context.collection.objects.link(o); me.materials.append(m)
    if bevel: q = o.modifiers.new("b", "BEVEL"); q.width = bevel; q.segments = seg; q.limit_method = "ANGLE"; q.angle_limit = math.radians(35)
    if smooth: me.shade_smooth(); w = o.modifiers.new("w", "WEIGHTED_NORMAL"); w.keep_sharp = True
    return o


def block(n, x, y, z, m, bevel=.6):          # each of x, y, z is (from, to)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.transform(bm, matrix=Matrix.Translation([(a + b) / 2 for a, b in (x, y, z)]) @ Matrix.Diagonal([b - a for a, b in (x, y, z)] + [1]), verts=bm.verts); return obj(n, bm, m, bevel=bevel)


def side(n, outline, x, m, bevel=.6):        # an outline in (y, z), pushed sideways over x
    bm = bmesh.new(); a, b = ([bm.verts.new((q, y, z)) for y, z in outline] for q in x); bm.faces.new(a); bm.faces.new(b[::-1]); k = len(outline); [bm.faces.new((a[i], a[(i + 1) % k], b[(i + 1) % k], b[i])) for i in range(k)]; return obj(n, bm, m, bevel=bevel)


def turned(n, rows, at, m, axis=(0, 0, 1), seg=48, shape=None, hole=False):
    """(radius, height) rows turned about an axis. shape: widths (sx, sy) for an oval. hole: a ring, so the last row joins the first."""
    if hole: rows = rows + [rows[0]]
    bm = bmesh.new(); ring = [[bm.verts.new((max(r, 1e-3) * math.cos(a) * (shape[0] if shape else 1), max(r, 1e-3) * math.sin(a) * (shape[1] if shape else 1), h)) for a in [2 * math.pi * i / seg for i in range(seg)]] for r, h in rows]
    for p, q in zip(ring, ring[1:]): [bm.faces.new((p[i], p[(i + 1) % seg], q[(i + 1) % seg], q[i])) for i in range(seg)]
    if hole: bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    else: bm.faces.new(ring[0][::-1]); bm.faces.new(ring[-1])
    bmesh.ops.transform(bm, matrix=Matrix.Translation(at) @ Vector(axis).to_track_quat("Z", "Y").to_matrix().to_4x4(), verts=bm.verts); return obj(n, bm, m, bevel=.12, seg=2)


def rod(n, a, b, r, m, seg=24): a, b = Vector(a), Vector(b); return turned(n, [(r, 0), (r, (b - a).length)], a, m, (b - a).normalized(), seg)
def hose(n, pts, r, m): c = B.spline(pts, 10); o = B.tube("hlm_" + n, c, [r] * len(c), m, 14); return o


def panel(x, M, kind):
    """The sloping front of one pump: a screen, a knob and two buttons. Lines on the screen, no words."""
    a, b = Vector((0, -24.55, 46.9)), Vector((0, -13., 64.9)); up = (b - a).normalized(); out_ = Vector((0, -up.z, up.y)); tilt = Matrix((Vector((1, 0, 0)), up, out_)).transposed().to_4x4(); obs = []
    def on(n, u, v, w, h, m, lift=.12, thick=.3, bevel=.1): bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector((x, 0, 0)) + a + up * v + out_ * lift) @ tilt @ Matrix.Translation((u, 0, 0)) @ Matrix.Diagonal((w, h, thick, 1)), verts=bm.verts); obs.append(obj(n, bm, m, bevel=bevel, seg=2))
    on("frame", 0, 14.2, 13.4, 11., M["dark"]); on("glass", 0, 14.2, 12., 9.6, M["screen"], .2, .3)
    on("bar", -2.2, 17.6, 6., .8, M["teal"], .33, .1, .02); on("bar2", 3.6, 17.6, 2.6, .8, M["amber" if kind % 2 else "teal"], .33, .1, .02)
    for i in range(4): on("row", -1.5 + .4 * i, 15.4 - 1.5 * i, 7. - 1.1 * i, .22, M["teal"], .33, .1, .02)
    for i in (-1, 1): on("key", i * 2. - 3., 6.6, 1.9, 1.5, M["shell"], .2, .4, .2)
    at = Vector((x + 3.6, 0, 0)) + a + up * 4.2; obs += [turned("knob", [(2., 0), (2., .5), (1.7, 1.6), (1.5, 1.8)], at, M["shell"], out_, 32), turned("dial", [(2.6, 0), (2.6, .12)], at, M["dark"], out_, 32)]
    return obs


def pump(x, M, kind, turn=.5):
    """One roller pump: body, sloping panel, and a round head with a clear lid, two rollers on an arm, and the loop of tube they press."""
    w = EACH / 2 - .35; X = (x - w, x + w); obs = [side("body", [(-24.5, 30), (-24.5, 46), (-24., 47), (-12.4, 65.2), (-10.4, 66), (21, 66), (21, 30)], X, M["grey"], .9), side("face", [(-24.9, 33), (-24.9, 46.2), (-24.3, 47.3), (-18.4, 56.5), (-17.4, 55.9), (-23.4, 46.4), (-23.9, 33)], (x - w + .5, x + w - .5), M["dark"], .3), side("face2", [(-18.4, 56.5), (-12.7, 65.4), (-11.7, 64.8), (-17.4, 55.9)], (x - w + .5, x + w - .5), M["shell"], .3)] + panel(x, M, kind)
    at = Vector((x, 5., 66)); R = 7.6; blood = M["arterial"] if kind == 0 else M["venous"]
    obs += [turned("bowl", [(8.1, -1.), (8.1, 3.4), (7.5, 3.6), (7.5, .8)], at, M["shell"]), turned("floor", [(7.5, 0), (7.5, .9)], at, M["dark"]), turned("lid", [(8.0, 3.5), (8.0, 6.6), (7.4, 7.2), (0, 7.25)], at, M["lid"]), turned("hub", [(4., .9), (4., 4.4), (3.6, 4.8)], at, M["steel"]), turned("cap", [(1.2, 4.7), (1.2, 5.5), (.9, 5.7)], at, M["shell"])]
    for s in (0, math.pi): a = turn + s + kind * .7; d = Vector((math.cos(a), math.sin(a), 0)); obs += [rod("arm", at + d * 2. + Vector((0, 0, 4.)), at + d * 5.4 + Vector((0, 0, 4.)), .8, M["steel"]), rod("roller", at + d * 5.5 + Vector((0, 0, 1.1)), at + d * 5.5 + Vector((0, 0, 4.7)), 1.15, M["shell"])]
    loop = [tuple(at + Vector((6.75 * math.cos(a), 6.75 * math.sin(a), 2.4))) for a in [math.radians(q) for q in range(-60, 241, 20)]]
    obs.append(hose("loop", [tuple(at + Vector((2.4, -10.5, 2.0)))] + [tuple(at + Vector((2.8, -7.6, 2.4)))] + loop + [tuple(at + Vector((-2.8, -7.6, 2.4))), tuple(at + Vector((-2.4, -10.5, 2.)))], .55, blood)); return obs


def glass(M):
    """The reservoir: clear, wide at the top and narrowing to its outlet, half full of dark blood round a pale filter. Under it the oxygenator, a drum on its side."""
    x, y = RES; oval = (1.18, .86); obs = [turned("reservoir", [(1.1, 80.5), (1.5, 83), (4.4, 85), (5.6, 92), (7.6, 95.5), (8.4, 108)], (x, y, 0), M["clear"], shape=oval), turned("pool", [(.9, 81), (1.3, 83.2), (4.1, 85.3), (5.3, 92), (7.2, 95.6), (7.7, 100.4)], (x, y, 0), M["venous"], shape=oval), turned("rim", [(8.9, 107.4), (8.9, 109.), (8.5, 109.4)], (x, y, 0), M["shell"], shape=oval), turned("filter", [(2.1, 86), (3., 100), (3.1, 107.4)], (x, y, 0), M["fabric"], shape=oval)]
    for s in (-1, 1): obs.append(block("scale", (x + s * 3.3 - .5, x + s * 3.3 + .5), (y - 6.95, y - 6.75), (96.5, 106.5), M["fabric"], .02)); obs += [block("tick", (x + s * 3.3 - (.42 if i % 5 == 0 else .25), x + s * 3.3 + .42), (y - 7.02, y - 6.95), (97 + .9 * i, 97.14 + .9 * i), M["blue"], 0) for i in range(11)]
    ports = [(-5.5, 1, "blue", 2.6), (-2.2, -2.5, "shell", 1.8), (1., 2.6, "red", 1.6), (3.6, -2.2, "amber", 1.4), (6.2, 1.5, "blue", 1.8)]
    for a, b, c, h in ports: obs += [rod("port", (x + a, y + b, 109.2), (x + a, y + b, 109.4 + h), .75, M["clear"]), rod("plug", (x + a, y + b, 109.2 + h * .6), (x + a, y + b, 109.6 + h), .95, M[c])]
    o = Vector((x, y + 1, 71)); f = Vector((0, -1, 0)); obs += [turned("drum", [(6.9, -4.6), (7.2, -4.2), (7.2, 4.2), (6.9, 4.6)], o, M["clear"], f), turned("bundle", [(6.3, -4.1), (6.5, -3.8), (6.5, 4.), (6.2, 4.3)], o, M["arterial"], f), turned("ring", [(7.6, 3.4), (7.6, 4.9), (6.7, 5.2), (6.6, 3.4)], o, M["shell"], f, hole=True), turned("core", [(3., 4.2), (3., 5.6), (2.2, 6.), (2.1, 5.)], o, M["steel"], f), turned("back", [(7.6, -5.), (7.6, -3.7)], o, M["shell"], f), turned("eye", [(2., 5.), (2., 5.4)], o, M["dark"], f)]
    obs += [rod("neck", (x - 1.5, y + 3, 77), (x - 2.5, y + 4, 88), .8, M["clear"]), rod("neck", (x + 2, y + 3, 77), (x + 3, y + 4, 90), .8, M["clear"])]
    obs += [hose("feed", [(x, y, 81), (x - .6, y - .4, 78.5), (x - 9, y - 3, 76), (x - 9.6, y + 3, 69), (x - 2.6, y + 2.4, 67.7), (x + .2, -5.6, 68)], .55, M["venous"]), hose("rise", [(x + 5.3, -5.6, 68), (x + 9.5, -7.5, 67.8), (x + 10.2, -9.5, 70.5), (x + 6., -9, 73.5)], .55, M["arterial"])]; return obs


def machine(M):
    """Every part, as a list."""
    h = WIDE / 2; obs = [block("deck", (-h - 1, h + 1), (-25, 23), (24, 30), M["dark"], 1.4), block("box", (-h + 2, h - 2), (-21, 20), (14, 24), M["grey"], 1.8), rod("bumper", (-h - 2, -27, 26), (h + 2, -27, 26), 1.3, M["rubber"])]
    for sx in (-1, 1):
        for sy in (-1, 1): at = Vector((sx * (h - 5), sy * 18 - 1, 5.6)); obs += [turned("wheel", [(4.8, -1.5), (5.4, -1.1), (5.4, 1.1), (4.8, 1.5)], at, M["rubber"], (1, 0, 0), 32), turned("hubcap", [(2.6, -1.8), (2.6, 1.8)], at, M["grey"], (1, 0, 0), 24), rod("fork", at + Vector((0, 1.5, 4)), at + Vector((0, 1.5, 9)), 1.5, M["dark"])]
    for i in range(PUMPS): obs += pump((i - (PUMPS - 1) / 2) * EACH, M, i)
    obs += glass(M); rx, ry = RES
    for i, (px, py) in zip(range(1, PUMPS), ((3.6, -2.2), (6.2, 1.5), (-2.2, -2.5))):          # the other pumps bring back what is sucked up during the operation: in from below, out to the top of the reservoir
        x = (i - (PUMPS - 1) / 2) * EACH; obs += [hose("back", [(x + 2.4, -5.3, 68), (x + 2.2, -9.5, 68.6), (x - 1., -12, 74 + i), (x - 9, -11, 84 + 3 * i), ((x + rx) / 2 + 6, -9.5, 104 + 3 * i), (rx + px + 3, ry + py, 118 + 2 * i), (rx + px, ry + py, 110.5)], .42, M["venous"]), hose("in", [(x - 2.4, -5.3, 68), (x - 2.6, -10, 68.2), (x - 5.5, -14.5, 66.5), (x - 8.8, -20, 60), (x - 8.8, -25.6, 50), (x - 8.8, -26.2, 38), (x - 8.8, -27.5, 29), (x - 8.8, -24, 20)], .42, M["venous"])]
    obs += [rod("mast", (RES[0], 14, 30), (RES[0], 14, 152), 1.5, M["steel"]), rod("mast", (h - 8, 16, 30), (h - 8, 16, 146), 1.5, M["steel"]), rod("rail", (RES[0], 14, 124), (h - 8, 16, 124), 1.1, M["steel"]), rod("handle", (h + 2.5, -18, 58), (h + 2.5, 12, 58), 1.2, M["steel"]), rod("stay", (h - .5, -16, 58), (h + 2.5, -16, 58), .9, M["steel"]), rod("stay", (h - .5, 10, 58), (h + 2.5, 10, 58), .9, M["steel"])]
    obs += [rod("holder", (RES[0], 14, 104), (RES[0], -1.5, 104), .9, M["steel"]), rod("holder", (RES[0], 14, 73), (RES[0], -2, 73), .9, M["steel"]), block("clamp", (RES[0] - 2.2, RES[0] + 2.2), (11.6, 16.4), (102, 106), M["dark"], .5), block("clamp", (RES[0] - 2.2, RES[0] + 2.2), (11.6, 16.4), (71, 75), M["dark"], .5)]
    for x, z, w, t in ((8., 103., 33., 22.), (h - 7.5, 121.5, 17., 12.5)):        # two screens, leaning back a little
        T = Matrix.Translation((x, 6, z)) @ Matrix.Rotation(math.radians(-9), 4, "X"); part = [block("case", (-w / 2, w / 2), (-1.6, 1.6), (-t / 2, t / 2), M["shell"], .9), block("glass", (-w / 2 + 1.1, w / 2 - 1.1), (-1.85, -1.5), (-t / 2 + 1.1, t / 2 - 1.1), M["screen"], .1)]
        for k, c in enumerate(("teal", "coral", "amber")):
            top = t / 2 - (2. + k * .9) * t / 7 - .8; n = 60; L = w * .6; pts = [(-w / 2 + 2 + L * i / n, -1.95, top - .5 + (.9 if c != "coral" else 1.2) * t / 22 * (math.exp(-((i % 15 - 5) / 1.1) ** 2) * 1.6 + .5 * math.exp(-((i % 15 - 10) / 2.) ** 2))) for i in range(n + 1)]; part.append(B.tube("hlm_trace", [Vector(q) for q in pts], [.10] * (n + 1), M[c], 6)); part.append(block("value", (w / 2 - w * .27, w / 2 - 2.2), (-1.95, -1.85), (top - .5, top + .7), M[c], .03))
        for o in part: o.matrix_world = T @ o.matrix_world
        obs += part + [rod("arm", (x, 7.5, z), (x if x > 20 else 8, 15.3, z if x > 20 else 103), 1., M["steel"])]
    obs.append(rod("drop", (8, 15, 124), (8, 15, 101), 1.1, M["steel"])); return obs


def check(obs):
    bpy.context.view_layer.update(); v = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]; size = [max(q[i] for q in v) - min(q[i] for q in v) for i in range(3)]; low = min(q.z for q in v); print("size, cm:", [round(q, 1) for q in size], "lowest", round(low, 2), "parts", len(obs)); openings = []
    for o in obs:
        if o.data.name.startswith(("loop", "feed", "rise", "back", "in", "trace")) or "hlm_loop" in o.name: continue
        b = bmesh.new(); b.from_mesh(o.data)
        if any(len(e.link_faces) != 2 for e in b.edges) and not any(k in o.name for k in ("loop", "feed", "rise", "back", "hlm_in", "trace")): openings.append(o.name)
        b.free()
    print("not closed:", openings or "none"); return not openings and 60 < size[0] < 100 and 130 < size[2] < 170 and abs(low) < .6


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("job", choices=["check", "view"]); ap.add_argument("--out", default="."); ap.add_argument("--shots", default="front"); ap.add_argument("--size", type=int, default=800); ap.add_argument("--samples", type=int, default=16); a = ap.parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True); obs = machine(materials())
    if a.job == "check": sys.exit(0 if check(obs) else 1)
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = a.samples; sc.cycles.use_denoising = True; sc.cycles.transparent_max_bounces = 16; sc.cycles.max_bounces = 4; sc.render.resolution_x, sc.render.resolution_y = a.size, a.size; sc.view_settings.view_transform = "Standard"; w = bpy.data.worlds.new("w"); sc.world = w; next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (.30, .33, .36, 1)
    for rot, en in (((.9, 0, -.6), 2.4), ((1.2, 0, 1.), .8)): l = bpy.data.lights.new("s", "SUN"); l.energy = en; l.angle = .2; o = bpy.data.objects.new("s", l); o.rotation_euler = rot; sc.collection.objects.link(o)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 85; os.makedirs(a.out, exist_ok=True); look = lambda az, el: Vector((math.sin(math.radians(az)) * math.cos(math.radians(el)), -math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el))))
    views = dict(film=(look(-8, 8), (-6, 0, 76), 96), front=(look(0, 6), (0, 0, 76), 168), corner=(look(-38, 22), (0, 0, 76), 176), pump=(look(-14, 34), (-8, -4, 62), 52), glass=(look(-16, 8), (-29, -9, 89), 54))
    for s in a.shots.split(","): d, at, h = views[s]; cam.location = Vector(at) + d * (h * 85 / 36); cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); sc.render.filepath = f"{a.out}/{s}.png"; bpy.ops.render.render(write_still=True)


if __name__ == "__main__": main()
