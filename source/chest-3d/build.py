"""The breastbone and ribs 1 to 10, in two halves that open. Centimetres, in the body's own places (body.py: x to the right as you look at it, y away
from you, z up from the floor).

    <blender python> build.py check | view --out <folder> [--shots front,side,open]

Shape read off Gray's Anatomy, 20th edition, 1918, figs 113 to 117 (public domain; archive.org/details/anatomyofhumanbo1918gray, leaves 116 to 119), in
picture points: FRONT is fig. 115, SIDE is fig. 114, EDGE and DEPTH are figs 116 and 117. Scaled so that the breastbone is as long as the average
man's on CT. E marks an estimate.
"""
import argparse, math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
import bpy
from mathutils import Matrix, Vector
import body

LONG = 15.41              # breastbone without its tip, men's average: doi.org/10.5603/FM.a2018.0002 (manubrium 5.12, body 10.24)
TOP = 143.                # E: height of the notch at the top
PX = 610 / LONG           # points to a cm in figs 115 and 116
# fig. 116, from behind: (row, half width). Scallops are where the cartilages sit
EDGE = [(540, 34), (552, 52), (570, 104), (590, 109), (622, 104), (650, 78), (680, 57), (702, 47), (724, 39), (745, 49), (770, 55), (798, 60), (822, 53), (850, 63), (875, 66), (903, 69), (928, 61), (952, 72), (978, 74), (1002, 77), (1025, 67), (1048, 72), (1072, 69), (1092, 57), (1112, 60), (1135, 50), (1152, 42), (1175, 37), (1200, 32), (1230, 25), (1252, 12)]
# fig. 117, from the side: (row, front, back)
DEPTH = [(540, 838, 866), (560, 808, 866), (600, 796, 852), (650, 780, 822), (700, 741, 790), (722, 737, 782), (760, 733, 765), (800, 724, 757), (850, 714, 746), (900, 710, 737), (950, 705, 738), (1000, 703, 734), (1050, 698, 733), (1100, 700, 733), (1152, 708, 731), (1200, 717, 733), (1252, 723, 728)]
LEAN = math.tan(math.radians(6))                 # E: how much further the lower end comes forward, so that the bone follows our figure's chest
FACE = -6.55                                      # E: the front of the bone at the top
# fig. 115, the side that shows more: joint on the breastbone, bends in the cartilage, where bone starts
FRONT = {1: [(556, 458), (528, 455), (500, 447)], 2: [(624, 593), (565, 590), (508, 580)], 3: [(612, 700), (545, 692), (480, 682)], 4: [(600, 797), (510, 800), (427, 796)], 5: [(600, 880), (530, 914), (450, 944), (366, 936)], 6: [(602, 946), (550, 1005), (470, 1062), (400, 1078), (342, 1066)], 7: [(606, 992), (565, 1045), (490, 1112), (420, 1160), (360, 1172), (298, 1146)],
         8: [(470, 1146), (420, 1205), (350, 1238), (290, 1240), (238, 1222)], 9: [(412, 1228), (360, 1290), (290, 1324), (232, 1310)], 10: [(352, 1320), (300, 1368), (262, 1382), (232, 1372)]}
# fig. 114, from the side, back to front. Its breastbone runs from row 520 to 1054
SIDE = {1: [(585, 462), (620, 490), (660, 517), (700, 533), (780, 545)], 2: [(545, 470), (540, 505), (560, 550), (600, 588), (650, 602), (710, 615), (830, 635)], 3: [(505, 520), (500, 562), (520, 610), (560, 650), (620, 685), (700, 700), (860, 722)], 4: [(465, 570), (465, 622), (490, 680), (540, 728), (600, 762), (700, 795), (870, 812)], 5: [(430, 625), (435, 690), (470, 750), (520, 797), (600, 845), (700, 885), (875, 910)],
        6: [(410, 710), (430, 770), (480, 830), (560, 888), (650, 940), (760, 985), (895, 1015)], 7: [(397, 770), (410, 830), (460, 890), (550, 952), (650, 1005), (760, 1055), (870, 1095)], 8: [(395, 850), (415, 905), (480, 975), (570, 1032), (680, 1087), (760, 1130), (845, 1170)], 9: [(405, 910), (430, 1000), (500, 1062), (600, 1120), (700, 1167), (820, 1235)], 10: [(415, 960), (435, 1060), (480, 1130), (560, 1190), (660, 1242), (770, 1300)]}
WIDE = {1: 6.0, 2: 8.9, 3: 10.8, 4: 12.1, 5: 13., 6: 13.6, 7: 13.9, 8: 14., 9: 13.7, 10: 13.}      # E: half the chest's width at each rib; proportions from fig. 113, size from our figure's chest
DEEP = 1.27                                     # E: fig. 114 stretched front to back, so that the ribs sit under our figure's back
HINGE = (3., 7.6, 134.)                         # E: each half swings about its ribs' back ends


def smooth(p, n):
    """A curve through the points, n places evenly along it."""
    p = np.array(p, float); q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = []
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
        for t in np.linspace(0, 1, 24, endpoint=False): out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out = np.array(out + [p[-1]]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))]; return np.stack([np.interp(np.linspace(0, s[-1], n), s, out[:, k]) for k in range(out.shape[1])], 1)


row = lambda z: 540 + (TOP - z) * PX                            # which row of figs 116 and 117 a height is
e, t = np.array(EDGE, float), np.array(DEPTH, float)
def half(z): return np.interp(row(z), e[:, 0], e[:, 1]) / PX
def front(z): r = row(z); return FACE - (808 - np.interp(r, t[:, 0], t[:, 1])) / PX - (TOP - z) * LEAN
def back(z): r = row(z); return front(z) + np.interp(r, t[:, 0], t[:, 2] - t[:, 1]) / PX


def line(k, side):
    """Rib k and its cartilage: (places along the bone, places along the cartilage), back to front."""
    f = [((658 - x) / PX, TOP - (y - 400) / PX) for x, y in FRONT[k]]; joint = f[0]; meet = f[-1]
    s = np.array(SIDE[k], float); zs = TOP - (s[:, 1] - 520) / (534 / LONG); ys = front(138.) + .5 + (855 - s[:, 0]) / (534 / LONG) * DEEP
    w = (ys.max() - ys) / (ys.max() - ys.min()); zs = zs + (meet[1] - zs[-1]) * w ** 1.5                   # the two drawings are tilted a little differently: the front end is fig. 115's
    yb, yf = ys.max(), max(ys[-1], front(max(meet[1], 127.6)) + .8)                                       # the lower ribs stop further back, as in fig. 114
    W = WIDE[k]; plan = [(2.3, yb - (1.7 if k > 1 else .9)), (2.3 + .17 * W, yb - .35), (1.2 + .47 * W, yb + .1), (.86 * W, yb - .2 * (yb - yf)), (W, yb - .47 * (yb - yf)), (.93 * W, yb - .75 * (yb - yf)), (meet[0], yf)]
    p = smooth(plan, 90); u = (yb - p[:, 1]) / (yb - yf); order = np.argsort(ys)[::-1]; z = np.interp(np.clip(u, 0, 1) * (yb - ys.min()), yb - ys[order], zs[order]); rise = np.clip((1.2 + .47 * W - p[:, 0]) / 3, 0, 1) * (np.arange(90) < 30); z = z + (.9 if k > 1 else .3) * rise
    z = np.convolve(np.pad(z, 8, mode="edge"), np.hanning(17) / np.hanning(17).sum(), "valid"); z[-1] = meet[1]; bone = np.c_[p[:, 0] * side, p[:, 1], z]
    c = [(bone[-2][0] * side, *bone[-2][1:]), (bone[-1][0] * side, *bone[-1][1:])]                       # it starts just inside the bone, so that no gap shows
    end = np.array((half(joint[1]) - .25, (front(joint[1]) + back(joint[1])) / 2, joint[1]))
    if k > 7: above = line(k - 1, 1)[1]; end = above[np.argmin(np.hypot(above[:, 0] - joint[0], above[:, 2] - joint[1]))] + np.array((0, .1, -.25))          # 8, 9 and 10 each run into the cartilage above
    for x, q in f[-2:0:-1]: w_ = (c[1][0] - x) / (c[1][0] - end[0]); c.append((x, c[1][1] + (end[1] - c[1][1]) * (1 - (1 - min(1, w_)) ** 1.7), q))
    c.append(tuple(end)); g = smooth(c, 60); g[:, 0] *= side; return smooth(bone, 70), g


def strap(name, p, tall, thick, mat, turn=None, m=14):
    """A flattened bar along p: tall up and down, thick in and out, its outer face turned away from the middle of the chest."""
    n = len(p); v = []; d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); mid = np.array([0, -1., 0])
    for i in range(n):
        out_ = np.array([p[i][0], (p[i][1] - mid[1]) * 1.15, 0]); out_ /= np.linalg.norm(out_); out_ -= d[i] * (out_ @ d[i]); out_ /= np.linalg.norm(out_); up = np.cross(d[i], out_); up *= np.sign(up[2]) or 1
        if turn is not None: a = turn[i]; out_, up = out_ * math.cos(a) + up * math.sin(a), up * math.cos(a) - out_ * math.sin(a)
        for a in np.linspace(0, 2 * math.pi, m, endpoint=False):
            c, s = math.cos(a), math.sin(a); flat = abs(c) ** .8 * np.sign(c); high = abs(s) ** .8 * np.sign(s); thin = 1 - .22 * max(0, -s)                      # the upper edge is thick and round, the lower one thin
            v.append(p[i] + out_ * flat * thick[i] / 2 * thin + up * high * tall[i] / 2)
    f = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n - 1) for j in range(m)] + [tuple(range(m))[::-1], tuple(range((n - 1) * m, n * m))]
    return solid(name, v, f, mat)


def solid(name, v, f, mat):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, q)) for q in v], [], f); me.validate(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); me.materials.append(mat); import bmesh; b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free(); me.shade_smooth(); return o


def sternum(side, mat, cut):
    """Half of the breastbone. Its cut face is flat and has its own colour."""
    zs = np.linspace(TOP + .0, TOP - (1250 - 540) / PX, 120); v, m = [], 18; ring = 2 * m + 1
    for i, z in enumerate(zs):
        h, a, b = float(half(z)), float(front(z)), float(back(z)); mid, th = (a + b) / 2, (b - a) / 2; notch = .55 * max(0, 1 - (TOP - z) / 1.) ** 2                 # the dip at the top, in the middle
        for j in range(ring):                     # from the middle in front, round the edge, to the middle behind
            u = -math.pi / 2 + math.pi * j / (ring - 1); x = h * (1 - abs(math.sin(u)) ** 3.2) ** (1 / 2.2) if abs(math.sin(u)) < 1 else 0; y = mid + th * (abs(math.sin(u)) ** .55) * np.sign(math.sin(u)) * (1 + .0 * x)
            bow = .10 * (x / max(h, .1)) ** 2 * th - (.05 * sum(math.exp(-((row(z) - q) / 7) ** 2) for q in (724, 820, 928, 1026)) * (u < 0) * abs(math.sin(u)) ** .5); v.append((side * x, y + bow, z - notch * max(0, 1 - x / 1.3)))
    n = len(zs); f = [(i * ring + j, i * ring + j + 1, (i + 1) * ring + j + 1, (i + 1) * ring + j) for i in range(n - 1) for j in range(ring - 1)]; face = [(i * ring, (i + 1) * ring, (i + 1) * ring + ring - 1, i * ring + ring - 1) for i in range(n - 1)]; caps = [tuple(range(ring)), tuple(range((n - 1) * ring, n * ring))[::-1]]
    o = solid("bone", v, f + face + caps, mat); o.data.materials.append(cut)
    for p in o.data.polygons:
        if all(abs(o.data.vertices[q].co.x) < 1e-4 for q in p.vertices): p.material_index = 1; p.use_smooth = False
    return o


def chest(mat, gristle, cut=None, moved=True):
    """[(hinge, [parts])] for the person's right, then left, like the stand-in in props.py. moved: put the heart's middle at the origin."""
    halves = []; shift = Vector(body.HEART) if moved else Vector()
    for side in (-1, 1):
        obs = [sternum(side, mat, cut or mat)]
        for k in range(1, 11):
            bone, soft = line(k, side); u = np.linspace(0, 1, len(bone)); w = np.linspace(0, 1, len(soft)); big = 1.36 if k > 1 else 1.6      # E: heights and thicknesses; flatter towards the front, as on CT (doi.org/10.3389/fbioe.2023.1158242)
            tall = big * (.72 + .28 * np.clip(u / .12, 0, 1) + .22 * u ** 3); thick = .76 - .26 * u ** 1.5 + .12 * np.clip((u - .93) / .07, 0, 1); turn = np.full(len(bone), side * (.95 if k == 1 else .35 if k == 2 else .12)) * np.linspace(1, .55, len(bone))
            obs.append(strap("rib", bone, tall, thick, mat, turn)); end = tall[-1]; last = 1.15 if k < 6 else .8 if k < 8 else .5
            obs.append(strap("gristle", soft, end * 1.05 + (last - end) * w ** .8, .74 + .06 * np.sin(w * math.pi), gristle, np.full(len(soft), turn[-1]) * (1 - w)))
        h = bpy.data.objects.new("half", None); bpy.context.collection.objects.link(h); h.location = Vector((side * HINGE[0], HINGE[1], HINGE[2])) - shift
        for o in obs: o.data.transform(Matrix.Translation(-shift))
        bpy.context.view_layer.update()
        for o in obs: o.parent = h; o.matrix_parent_inverse = h.matrix_world.inverted()
        halves.append((h, obs))
    return halves


def open_up(halves, k):
    """k 0 to 1: each half slides out and turns. E: 4.4 cm and 8 degrees a side."""
    for (h, _), sg in zip(halves, (-1, 1)):
        if "home" not in h: h["home"] = tuple(h.location)
        h.location = Vector(h["home"]) + Vector((sg * 4.4 * k, 0, 0)); h.rotation_euler = (0, 0, math.radians(-sg * 8 * k))


def check(halves):
    dg = bpy.context.evaluated_depsgraph_get(); pts = {n: np.array([o.matrix_world @ q.co for _, obs in halves for o in obs if o.name.startswith(n) for q in o.data.vertices]) for n in ("bone", "rib", "gristle")}; b = pts["bone"]; ok = True
    def say(name, got, lo, hi): nonlocal ok; good = lo <= got <= hi; ok &= good; print(f"{'ok ' if good else 'OFF'} {name:52s} {got:6.2f}   wanted {lo} to {hi}")
    say("breastbone without its tip, cm", TOP - (540 + LONG * PX - 540) / PX * 0 - (TOP - LONG), 15.3, 15.5); say("breastbone, widest", b[:, 0].max() * 2, 5.2, 6.4); w = b[(b[:, 2] > 128) & (b[:, 2] < 137)]; say("its body, widest", w[:, 0].max() * 2, 3., 4.4); say("its body, thickest", max(float(back(z) - front(z)) for z in np.linspace(128, 136, 20)), .6, 1.4)
    r = pts["rib"]; say("rib cage, widest", r[:, 0].max() * 2, 26, 30); say("rib cage, front of the bone to the back of the ribs", r[:, 1].max() - b[:, 1].min(), 17, 22)
    # how far under the skin: the figure's own field, plus where the arms are left out of it
    q = np.vstack(list(pts.values())); d = body.field(q[:, 0].astype(np.float32), q[:, 1].astype(np.float32), q[:, 2].astype(np.float32)); say(f"nearest any bone comes to the skin, at {np.round(q[d.argmax()], 1)}", float(-d.max()), .25, 9)
    say("parts that are not closed", sum(any(len([p for p in o.data.polygons if e_ in p.edge_keys]) != 2 for e_ in list(o.data.edge_keys)[:40]) for _, obs in halves for o in obs), 0, 0); return ok


def scene(out, shots, size, samples):
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = size, size; sc.view_settings.view_transform = "Standard"; w = bpy.data.worlds.new("w"); sc.world = w; next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (.5, .52, .55, 1)
    for rot, en in (((.9, 0, -.6), 2.2), ((1.2, 0, 1.), .7)): l = bpy.data.lights.new("s", "SUN"); l.energy = en; l.angle = .2; o = bpy.data.objects.new("s", l); o.rotation_euler = rot; sc.collection.objects.link(o)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"
    views = dict(front=((0, -1, 0), (0, 0, 131), 32), side=((-1, -.02, 0), (0, -1.5, 131), 32), side2=((-1, 0, 0), (0, -1.5, 131), 32), open=((.1, -1, .08), (0, 0, 131), 40), plan=((0, -.3, 1), (0, 0, 131), 32), close=((-.25, -1, .1), (0, -9, 134), 19))
    return sc, cam, views


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("job", choices=["check", "view"]); ap.add_argument("--out", default="."); ap.add_argument("--shots", default="front,side"); ap.add_argument("--size", type=int, default=800); ap.add_argument("--samples", type=int, default=12); a = ap.parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    def mat(n, c, r): m = bpy.data.materials.new(n); b = next(q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = r; return m
    halves = chest(mat("bone", (.72, .62, .46), .6), mat("gristle", (.50, .58, .60), .4), mat("cut", (.45, .12, .09), .7), False)
    if a.job == "check": sys.exit(0 if check(halves) else 1)
    sc, cam, views = scene(a.out, a.shots, a.size, a.samples); os.makedirs(a.out, exist_ok=True)
    for s in a.shots.split(","): d, at, h = views[s]; open_up(halves, 1. if s == "open" else 0.); d = Vector(d).normalized(); cam.data.ortho_scale = h; cam.location = Vector(at) + d * 100; cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); sc.render.filepath = f"{a.out}/{s}.png"; bpy.ops.render.render(write_still=True)


if __name__ == "__main__": main()
