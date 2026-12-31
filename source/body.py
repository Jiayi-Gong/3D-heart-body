"""A plain adult figure in one smooth skin, to show the heart in. Centimetres.

Proportions: the averages of 4,082 men in the 2012 US Army survey (ANSUR II, NATICK/TR-15/007), listed in SURVEY. `check()` measures the
finished skin against them. What the survey does not measure (where the muscles swell, the face, the pose) is an ESTIMATE, by eye.
Every part is a distance field, and the fields are blended before the surface is made, so there is no joint to smooth afterwards.
x to the right as you look at it, y away from you, z up from the floor. Palms face you.
"""
import math
import numpy as np
import bpy

CELL = .45                                  # the grid the surface is made on
HEART = (1.4, -1.6, 130.)                   # E: where the heart's middle sits: a little to the person's left, behind the breastbone
# height, half width, half depth, how far back the middle lies
TRUNK = [(83.5, 2, 3, .8), (86, 6, 6, .8), (90, 12.5, 9.6, .9), (95, 15.6, 11.2, .7), (100, 16.2, 11.6, .3), (106, 16, 11.6, 0), (112, 15.4, 11.3, -.1), (120, 15.7, 11.6, -.1), (129, 16.6, 12., .1), (135, 17., 11.4, .5), (140, 15.6, 9.6, 1.), (144, 11.6, 7.6, 1.5), (147.5, 7.4, 6.6, 1.6), (151, 5.4, 5.7, 1.2), (158, 5.1, 5.5, .5)]
# chains of (x, y, z, radius); each is blended into the rest over the length given
CHAINS = [
    ([(3.4, 2, 149.2, 2.6), (9, 1.7, 146.2, 3.1), (15.6, 1.1, 143., 3.8), (19.6, .8, 139.4, 5.)], 3.5),                              # the slope of the shoulder
    ([(19.6, .8, 139, 5.1), (20.4, .8, 133.5, 5.2), (21.9, .6, 123, 5.35), (23.6, .8, 113, 4.4), (24.4, .7, 109.5, 4.25), (25.7, .3, 103.5, 4.75), (27.7, -.3, 94, 3.7), (29.4, -.9, 87, 2.6), (30., -1.1, 83, 2.35)], 3.),
    ([(8.3, .8, 91, 8.4), (9.2, .5, 80, 8.9), (9.5, .1, 68, 7.6), (9.5, -.2, 57, 6.05), (9.4, -.4, 49, 5.45), (9.3, .3, 43, 5.1), (9.4, 1.2, 35.5, 5.35), (9.5, 1.3, 27, 4.6), (9.5, 1.2, 16, 3.7), (9.5, 1.2, 9, 3.6), (9.6, 1.6, 6.5, 3.6)], 2.8),
    ([(9.6, 3.2, 3.6, 3.4), (10, -3, 4.6, 3.6), (10.6, -9, 3.2, 3.4)], 2.5),                                                   # heel and instep
    ([(31.4, -1.5, 82, 1.7), (34.2, -2.6, 78.6, 1.3), (35.8, -3.3, 75.2, 1.1), (36.5, -3.6, 72.8, .9)], 1.6),                  # thumb, on the outer side
    ([(2.6, -6.5, 142.6, 1.1), (8, -5.7, 143.6, .85), (13, -3.6, 144., .75), (17, -1.4, 142.6, .6)], 2.6),                           # collarbone
    ([(3.4, -6.2, 145.5, .9), (4.5, -1.8, 152, .9), (5.6, 1.6, 158.5, 1.)], 2.),                                              # the neck's long muscle
]
FINGERS = [([(28.3 + 1.45 * i, -1.4, 76.6, 1.0), (27.6 + 2. * i, -2., 73.4 - n * .3, .88), (27.3 + 2.2 * i, -2.7, 73.4 - n * .75, .8), (27.2 + 2.25 * i, -3.3, 73.4 - n, .7)], .35) for i, n in enumerate((5.2, 7., 7.7, 6.6))]
# (middle), (half sizes), blend
LUMPS = [((0, 1.1, 166.4), (7.6, 10., 9.5), 3.), ((0, -2.6, 161.6), (6.9, 7., 6.4), 2.5), ((0, -4., 157.4), (5., 5.4, 5.), 2.5), ((0, -9.2, 161.8), (1.1, 1.5, 2.4), 1.6), ((7.7, 1.3, 163.2), (.9, 1.8, 3.1), .7),      # skull, face, jaw, nose, ear
         ((30.4, -1.3, 78.6), (4.2, 1.65, 5.6), 2.2), ((7.6, 7.2, 90.5), (7.4, 7.4, 8.), 4.), ((9.4, 4.6, 74), (5.6, 5.8, 13.), 4.), ((7.8, -7.4, 131), (8., 4.6, 6.2), 4.), ((9.4, 4.6, 134), (6.6, 6.6, 9.5), 4.),      # palm, buttock, chest muscle, shoulder blade
         ((7.9, 3.4, 37), (3.3, 3.9, 8.), 2.5), ((11.2, 2.8, 38), (3., 3.6, 7.), 2.5), ((9.3, -4.6, 49.6), (2.8, 1.8, 3.4), 2.5), ((9.2, -4.4, 70), (5.2, 4.6, 14.), 4.), ((10.8, -13., 2.1), (4.9, 7.8, 2.4), 2.)]      # seat, back of the thigh; calf, inner and outer; kneecap; front of the thigh; ball of the foot


def blend(a, b, k):
    if k <= 0: return np.minimum(a, b)
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)


def field(x, y, z):
    x = np.abs(x); t = np.array(TRUNK, float); fine = np.linspace(t[0, 0], t[-1, 0], 400)
    def smooth(c): v = np.interp(fine, t[:, 0], t[:, c]); w = np.hanning(41); w /= w.sum(); return np.convolve(np.pad(v, 20, mode="edge"), w, "valid")
    a, b, c = (np.interp(z, fine, smooth(i)).astype(np.float32) for i in (1, 2, 3)); n = 2.35
    d = (((x / a) ** n + (np.abs(y - c) / b) ** n) ** (1 / n) - 1) * np.minimum(a, b); d = np.maximum(d, np.maximum(t[0, 0] - z, z - t[-1, 0]))
    def chain(rows):                        # a smooth line first, then many short cones, so that no ring shows where two meet
        p = np.array(rows, float); p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); line = [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d_) * t * t + (3 * b - a - 3 * c + d_) * t ** 3) for a, b, c, d_ in zip(p, p[1:], p[2:], p[3:]) for t in np.arange(0, 1, .125)] + [p[-2]]
        lo, hi = p[1:-1, :3].min(0) - p[:, 3].max() - 7, p[1:-1, :3].max(0) + p[:, 3].max() + 7; box = np.where((x >= lo[0]) & (x <= hi[0]) & (y >= lo[1]) & (y <= hi[1]) & (z >= lo[2]) & (z <= hi[2])); X, Y, Z = x[box], y[box], z[box]; best = np.full(X.shape, 1e3, np.float32)
        for p, q in zip(line, line[1:]):
            v = q[:3] - p[:3]; s = np.clip(((X - p[0]) * v[0] + (Y - p[1]) * v[1] + (Z - p[2]) * v[2]) / (v @ v), 0, 1); best = np.minimum(best, np.sqrt((X - p[0] - s * v[0]) ** 2 + (Y - p[1] - s * v[1]) ** 2 + (Z - p[2] - s * v[2]) ** 2) - (p[3] + s * (q[3] - p[3])))
        return box, best
    for (cx, cy, cz), (rx, ry, rz), k in LUMPS:
        u = np.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + ((z - cz) / rz) ** 2); d = blend(d, (u - 1) * min(rx, ry, rz), k)
    for rows, k in CHAINS + FINGERS: box, e = chain(rows); d[box] = blend(d[box], e, k)
    return np.maximum(d, .3 - z)            # flat soles


def surface(f, lo, h):
    """The zero surface of a grid of distances: one point in each cell the surface goes through, joined into squares."""
    s = f < 0; n = f.shape; c = np.zeros([k - 1 for k in n], int); acc = np.zeros([k - 1 for k in n] + [3]); cnt = np.zeros([k - 1 for k in n])
    corner = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]; at = lambda a, q: a[q[0]:n[0] - 1 + q[0], q[1]:n[1] - 1 + q[1], q[2]:n[2] - 1 + q[2]]
    for p in corner:
        for ax in range(3):
            if p[ax]: continue
            q = list(p); q[ax] = 1; a, b = at(f, p), at(f, q); m = at(s, p) != at(s, q); t = np.where(m, a / np.where(m, a - b, 1), 0)
            for e in range(3): acc[..., e] += m * (p[e] + (t if e == ax else 0))
            cnt += m
    cell = np.argwhere(cnt > 0); idx = np.full(cnt.shape, -1); idx[tuple(cell.T)] = np.arange(len(cell)); pts = (cell + acc[tuple(cell.T)] / cnt[tuple(cell.T)][:, None]) * h + lo; quads = []
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3; a = np.take(s, range(n[ax] - 1), ax); b = np.take(s, range(1, n[ax]), ax); e = np.argwhere(a != b); e = e[(e[:, u] > 0) & (e[:, v] > 0) & (e[:, u] < n[u] - 1) & (e[:, v] < n[v] - 1)]; flip = a[tuple(e.T)]
        def c_(du, dv): w = e.copy(); w[:, u] -= du; w[:, v] -= dv; return idx[tuple(w.T)]
        q = np.stack([c_(0, 0), c_(1, 0), c_(1, 1), c_(0, 1)], 1); quads.append(np.where(flip[:, None], q, q[:, ::-1]))
    return pts, np.concatenate(quads)


def build(mat=None):
    """The figure, moved so that the heart's middle is at the origin."""
    lo, hi = np.array([-43., -23., -1.]), np.array([43., 19., 178.]); ax = [np.arange(a, b, CELL, dtype=np.float32) for a, b in zip(lo, hi)]; x, y, z = np.meshgrid(*ax, indexing="ij"); pts, quads = surface(field(x, y, z), lo, CELL)
    me = bpy.data.meshes.new("body"); me.from_pydata((pts - np.array(HEART)).tolist(), [], quads.tolist()); me.validate(); ob = bpy.data.objects.new("body", me); bpy.context.collection.objects.link(ob)
    m = ob.modifiers.new("s", "SMOOTH"); m.factor = .5; m.iterations = 6; new = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); ob.modifiers.clear(); ob.data = new; new.shade_smooth()
    if mat: new.materials.append(mat)
    return ob


SURVEY = {      # name: (survey's average, what is measured on the skin). cm
    "height": 175.6, "head width": 15.4, "head length": 20., "neck round": 39.8, "shoulders, outside the arms": 51., "chest depth": 25.4, "waist width": 32.6, "waist depth": 23.8, "hip width": 34.6, "hip depth": 24.6,
    "crotch height": 84.6, "upper arm round": 35.8, "forearm round": 31., "wrist round": 17.6, "hand width": 8.8, "hand length": 19.3, "top of thigh round": 62.5, "above the knee round": 40.9, "calf round": 39.2, "ankle round": 22.9, "foot length": 27.1, "foot width": 10.2}


def check(ob):
    v = np.array([p.co[:] for p in ob.data.vertices]) + np.array(HEART)
    def cut(z, lo=-99, hi=99, t=.35): q = v[np.abs(v[:, 2] - z) < t]; return q[(q[:, 0] >= lo) & (q[:, 0] <= hi)]
    def wide(q, k): return q[:, k].max() - q[:, k].min()
    def girth(q):       # round the outside, like a tape
        p = sorted(map(tuple, q[:, :2]))
        def hull(r):
            h = []
            for c in r:
                while len(h) > 1 and (h[-1][0] - h[-2][0]) * (c[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (c[0] - h[-2][0]) <= 0: h.pop()
                h.append(c)
            return h
        h = hull(p)[:-1] + hull(p[::-1])[:-1]; return sum(math.dist(a, b) for a, b in zip(h, h[1:] + h[:1]))
    head = v[v[:, 2] > 163]; hand = v[(v[:, 0] > 24) & (v[:, 2] < 84.8)]; foot = v[(v[:, 0] > 0) & (v[:, 2] < 6)]; mid = v[(np.abs(v[:, 0]) < .4) & (v[:, 2] < 100)]; skull = v[(v[:, 2] > 167)]
    got = {"height": wide(v, 2), "head width": wide(skull, 0), "head length": wide(skull, 1), "neck round": girth(cut(153.5)), "shoulders, outside the arms": max(wide(cut(z), 0) for z in range(128, 142)), "chest depth": wide(cut(129, -15, 15), 1), "waist width": wide(cut(105.7, -20, 20), 0), "waist depth": wide(cut(105.7, -15, 15), 1),
           "hip width": wide(cut(90, -21, 21), 0), "hip depth": wide(cut(89, -15, 15), 1), "crotch height": mid[:, 2].min(), "upper arm round": girth(cut(121, 16.9)), "forearm round": girth(cut(103.5, 19.5)), "wrist round": girth(cut(85.5, 24)), "hand width": wide(cut(77.5, 24, 34.6), 0), "hand length": 84.8 - hand[:, 2].min(),
           "top of thigh round": girth(cut(81, 0, 21)), "above the knee round": girth(cut(56, 0, 21)), "calf round": girth(cut(36.5, 0, 21)), "ankle round": girth(cut(12, 0, 21)), "foot length": wide(foot, 1), "foot width": wide(foot, 0)}
    for k, want in SURVEY.items(): print(f"{'ok ' if abs(got[k] / want - 1) < .06 else 'OFF'} {k:28s} survey {want:6.1f}   ours {got[k]:6.1f}   {100 * (got[k] / want - 1):+.0f}%")
