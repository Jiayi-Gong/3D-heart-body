"""A plain adult figure in one smooth skin, to show the heart in. Sizes in centimetres, all ESTIMATES for an adult 172 cm tall.

Every part is a distance field, and the fields are blended before the surface is made, so there is no joint to smooth afterwards.
x to the right as you look at it, y away from you, z up from the floor. Palms face you.
"""
import math
import numpy as np
import bpy

CELL = .45                                  # the grid the surface is made on
HEART = (1.3, -1.2, 127.)                   # E: where the heart's middle sits: a little to the person's left, behind the breastbone
# height, half width, half depth, how far back the middle lies
TRUNK = [(72, 1.5, 2, 1), (76, 4.5, 4.5, 1), (81, 9.5, 7.4, 1), (87, 14, 9.8, 1), (94, 16.2, 10.8, .8), (101, 15.6, 10.2, .3), (108, 14.3, 9.6, 0), (116, 15, 10.4, 0), (125, 16.4, 11.3, 0), (133, 17, 11, .3), (139, 15.6, 9.2, .9), (143, 11.6, 7.6, 1.4), (146.5, 7.2, 6.2, 1.5), (150, 5.6, 5.8, 1.1), (156, 5.2, 5.6, .6)]
# chains of (x, y, z, radius); each is blended into the rest over the length given
CHAINS = [
    ([(5, 1.4, 146, 3.6), (11, 1.2, 142.5, 4.2), (17, .8, 138.5, 5.6)], 5.),                                                  # the slope of the shoulder
    ([(17.6, .8, 138, 5.6), (20.2, .8, 131, 5.2), (22.4, .8, 121, 4.6), (24.6, .8, 110.5, 4.), (26, .3, 104, 4.2), (28, -.4, 95, 3.5), (30.2, -1, 85.5, 2.6), (31, -1.2, 82, 2.5)], 3.5),
    ([(8.3, .8, 92, 8.6), (8.9, .5, 80, 8.4), (9.3, .2, 65, 7.1), (9.5, .1, 50, 5.6), (9.6, .8, 44, 5.1), (9.7, 1.8, 35, 5.6), (9.8, 1.6, 24, 4.4), (9.9, 1.4, 11, 3.3), (9.9, 1.6, 7, 3.5)], 6.),
    ([(9.9, 3.4, 3.4, 3.2), (10.4, -3, 4.2, 3.4), (11.2, -10, 2.7, 3.5), (11.6, -14.5, 2., 2.7)], 2.5),
    ([(33.2, -1.6, 80.6, 1.5), (35.6, -2.6, 77.4, 1.25), (36.9, -3.2, 74.4, 1.05), (37.4, -3.5, 72.4, .85)], 1.6),                # thumb, on the outer side
]
FINGERS = [([(30 + 1.3 * i, -1.4, 75, .95), (29.3 + 1.95 * i, -1.9, 72 - n * .3, .84), (29. + 2.15 * i, -2.6, 72 - n * .75, .78), (28.9 + 2.2 * i, -3.2, 72 - n, .68)], .35) for i, n in enumerate((5.4, 7., 7.6, 6.6))]
LUMPS = [((0, .8, 164.2), (7.6, 9.3, 8.3), 3.), ((0, -1.6, 157.2), (5.6, 6.8, 6.6), 3.5), ((32, -1.3, 76.8), (3.9, 1.6, 5.), 2.2), ((7.4, 5.6, 89), (7., 6.4, 8.4), 7.)]      # skull, jaw, palm, buttock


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
    lo, hi = np.array([-42., -20., -1.]), np.array([42., 18., 175.]); ax = [np.arange(a, b, CELL, dtype=np.float32) for a, b in zip(lo, hi)]; x, y, z = np.meshgrid(*ax, indexing="ij"); pts, quads = surface(field(x, y, z), lo, CELL)
    me = bpy.data.meshes.new("body"); me.from_pydata((pts - np.array(HEART)).tolist(), [], quads.tolist()); me.validate(); ob = bpy.data.objects.new("body", me); bpy.context.collection.objects.link(ob)
    m = ob.modifiers.new("s", "SMOOTH"); m.factor = .5; m.iterations = 6; new = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); ob.modifiers.clear(); ob.data = new; new.shade_smooth()
    if mat: new.materials.append(mat)
    return ob
