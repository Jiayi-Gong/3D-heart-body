"""The graft for the film: the chest artery coming down, the join on the LAD, thread, needle, hair, clamp, and the second graft. Centimetres.

True to size: both arteries 2 to 3 mm wide, thread 0.06 mm (a 7-0 stitch), hair 0.09 mm. Shapes and the way each vessel runs are ESTIMATES."""
import math
import bpy, numpy as np
from mathutils import Matrix, Vector
import props as R
from props import B

THREAD, HAIR, STITCHES = .003, .0045, 14


def even(pts, n):
    """n places at equal steps along a line."""
    p = np.array([q[:] for q in B.spline([tuple(q) for q in pts], 12)]); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); return np.stack([np.interp(np.linspace(0, d[-1], n), d, p[:, k]) for k in range(3)], 1)


class Hose:
    """A tube whose line can change from frame to frame."""
    def __init__(self, name, n, mat, m=14, lining=None):
        """lining: a material for the inside. The tube then has a wall, and its far end is open."""
        self.n, self.m, self.lined = n, m, lining is not None; fs = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n - 1) for j in range(m)]; outside = len(fs); z = n * m
        if lining: fs += [tuple(q + z for q in f[::-1]) for f in fs] + [(z - m + j, z - m + (j + 1) % m, 2 * z - m + (j + 1) % m, 2 * z - m + j) for j in range(m)]
        me = bpy.data.meshes.new(name); me.from_pydata([(0, 0, i) for i in range(z * (2 if lining else 1))], [], fs); me.materials.append(mat)
        if lining: me.materials.append(lining); me.polygons.foreach_set("material_index", [0] * outside + [1] * (len(fs) - outside))
        self.ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(self.ob); me.shade_smooth()

    def set(self, pts, rad, foot=None, rows=12, take=1.):
        """foot: a ring of m places that the far end spreads on to, over the last rows."""
        p = np.asarray(pts, float); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); up = np.array([1., 0, 0]); v = np.empty((self.n, self.m, 3)); a = np.linspace(0, 2 * math.pi, self.m, endpoint=False)
        for i in range(self.n):
            x = up - t[i] * (up @ t[i]); x /= np.linalg.norm(x); up = x; y = np.cross(t[i], x); v[i] = p[i] + rad[i] * (np.outer(np.cos(a), x) + np.outer(np.sin(a), y))
        if foot is not None:
            foot = np.asarray(foot, float); best = min(((np.linalg.norm(np.roll(q, k, 0) - v[-rows], axis=1).sum(), k, z) for z, q in enumerate((foot, foot[::-1])) for k in range(self.m)), key=lambda q: q[0]); ring = np.roll((foot, foot[::-1])[best[2]], best[1], 0)
            base = v[-rows].mean(0)
            for i in range(rows): u = (i + 1) / rows; u = u * u * (3 - 2 * u) * take; lifted = ring + (base - ring.mean(0)) * (1 - (i + 1) / rows); v[self.n - rows + i] = v[self.n - rows + i] * (1 - u) + lifted * u
        if self.lined: mid = v.mean(1, keepdims=True); v = np.concatenate([v, mid + (v - mid) * .7])
        self.ob.data.vertices.foreach_set("co", v.astype(np.float32).ravel()); self.ob.data.update()


class Join:
    """The place on the LAD: J, along it (down the artery), up out of the heart, and across."""
    def __init__(self, c, r, k, t, mats):
        self.J = c[k].copy(); self.r = r[k]; self.down = (c[k + 3] - c[k - 3]).normalized(); q, nv = t.find_nearest(self.J)[:2]; nv = nv if nv.y < 0 else -nv; self.out = (nv - self.down * nv.dot(self.down)).normalized(); self.side = self.down.cross(self.out); self.top = self.J + self.out * self.r; self.long, self.wide = .3, self.r * .74
        self.gap = self.patch("gap", mats["dark"], 1., .016); self.lip = self.patch("lip", mats["lip"], 1.24, .006); self.loops = [self.loop(i, mats["thread"]) for i in range(STITCHES)]
        self.needle = B.tube("needle", [Vector((.2 * math.cos(a), 0, .2 * math.sin(a))) for a in np.linspace(0, math.pi, 41)], [.006] * 34 + np.linspace(.006, .0006, 7).tolist(), mats["steel"], 14); self.tail = Hose("tail", 24, mats["thread"], 6); self.hair = B.tube("hair", B.spline([tuple(self.top + self.side * (.62 * .72 + .05 * math.sin(k * 1.3)) + self.down * (.34 * (k - 3)) + self.out * (.05 + .02 * math.sin(k * 2))) for k in range(7)], 14), [HAIR] * 85, mats["hair"], 8)

    def edge(self, a, k=1., lift=0.):
        """A place on the rim of the opening. It follows the round of the artery."""
        x = self.wide * k * math.sin(a); return self.top + self.down * (self.long * k * math.cos(a)) + self.side * x - self.out * (x * x / (2 * self.r)) + self.out * (.012 + lift)

    def patch(self, name, m, k, lift=0.):
        N, rows = 96, 10; vs = [self.top + self.out * (.012 + lift)] + [self.edge(2 * math.pi * i / N, k * q / rows, lift) for q in range(1, rows + 1) for i in range(N)]; me = bpy.data.meshes.new(name); me.from_pydata([tuple(q - self.top) for q in vs], [], [(0, 1 + i, 1 + (i + 1) % N) for i in range(N)] + [(1 + N * q + i, 1 + N * (q + 1) + i, 1 + N * (q + 1) + (i + 1) % N, 1 + N * q + (i + 1) % N) for q in range(rows - 1) for i in range(N)]); me.shade_smooth(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); o.location = self.top; me.materials.append(m); B.attribute(o, "deep", [0.] + [1 - (q / rows) ** 3 for q in range(1, rows + 1) for _ in range(N)]); o.data.attributes["deep"].data[0].value = 1.; return o

    def loop(self, i, m):
        a = 2 * math.pi * (i + .5) / STITCHES; p, q = self.edge(a, 1.46, .0), self.edge(a, 1.12, .07); mid = (p + q) / 2 + (p - self.top).normalized() * .03 + self.out * .035; return B.tube(f"stitch{i}", B.spline([tuple(p - self.out * .01), tuple(p + self.out * .012), tuple(mid), tuple(q), tuple(q - self.out * .015)], 6), [THREAD] * 25, m, 7)

    def graft(self, start, n=70):
        """The chest artery's last way: from its own start under the collarbone, over the front of the heart, down on to the join."""
        J, up = self.top, -self.down; return even([*start, J + self.out * 2.1 + up * 4.2 + self.side * .1, J + self.out * 1.05 + up * 1.9, J + self.out * .5 + up * .66, J + self.out * .2 + up * .16, J + self.out * .03], n)

    def foot(self, m, lift=0.):
        """The rim of the graft's opened end, just outside the opening."""
        return [self.edge(2 * math.pi * i / m, 1.22, .02) + self.out * lift for i in range(m)]

    def show(self, opened, sewn, busy):
        """opened, sewn 0 to 1; busy: the needle is there."""
        for o in (self.gap, self.lip): o.hide_render = opened <= 0; o.scale = (max(.001, opened),) * 3
        k = sewn * STITCHES
        for i, o in enumerate(self.loops): o.hide_render = i >= k
        self.needle.hide_render = self.tail.ob.hide_render = not busy
        if busy:
            a = 2 * math.pi * (min(k, STITCHES - .01) + .5) / STITCHES; at = self.edge(a, 1.15, .03); away = (self.edge(a, 1.5) - self.top).normalized(); swing = (k % 1) * math.pi * 1.1; z = away.cross(self.out).normalized(); f = Matrix((away, z, self.out)).transposed(); self.needle.matrix_world = Matrix.Translation(at + self.out * .06) @ (f @ Matrix.Rotation(swing - 1.2, 3, "Y")).to_4x4(); end = self.needle.matrix_world @ Vector((.2, 0, 0)); self.tail.set(even([self.edge(a - .4, 1.1, .02), at + away * .25 + self.out * .3, end + away * .35 + self.out * .25, end], 24), [THREAD] * 24)


class Twigs:
    """Side branches, cut short, each with a small metal clip, as a surgeon leaves them. places: how far along (0 to 1) and which way round (degrees)."""
    def __init__(self, places, mat, steel, size=1.):
        self.places, self.size = places, size; self.parts = []
        for _ in places:
            bpy.ops.mesh.primitive_cylinder_add(radius=.05 * size, depth=.24 * size, vertices=12); stub = bpy.context.object; stub.data.materials.append(mat); stub.data.shade_smooth(); self.parts.append((stub, R.soft(R.box("clip", (0, 0, 0), (1, 1, 1), steel))))

    def set(self, pts, rad, shown=1.):
        """shown: only as far along as the graft has been drawn."""
        for (u, turn), (stub, clip) in zip(self.places, self.parts):
            i = min(len(pts) - 2, max(1, int(u * (len(pts) - 1)))); at = Vector(pts[i]); t = (Vector(pts[i + 1]) - Vector(pts[i - 1])).normalized(); x = t.cross(Vector((0, -1, 0))).normalized(); y = x.cross(t); a = math.radians(turn); out = x * math.cos(a) + y * math.sin(a); f = Matrix((t, out.cross(t), out)).transposed().to_4x4(); k = self.size
            stub.matrix_world = Matrix.Translation(at + out * (rad[i] + .07 * k)) @ f; clip.matrix_world = Matrix.Translation(at + out * (rad[i] + .15 * k)) @ f @ Matrix.Diagonal((.17 * k, .06 * k, .05 * k, 1)); stub.hide_render = clip.hide_render = u > shown


class Clamp:
    """Two small jaws across the graft."""
    def __init__(self, mat): self.jaws = [R.soft(R.box("jaw", (0, 0, 0), (1.5, .09, .13), mat)), R.soft(R.box("jaw", (0, 0, 0), (1.5, .09, .13), mat))]; self.grip = R.soft(R.box("grip", (0, 0, 0), (.16, .7, .2), mat))

    def set(self, at, along, out, r, off):
        """off 0 to 1: opens, then lifts away. r = how thick the graft is where it is pinched. The jaws lie square across it, one on top and one under it, never in it."""
        out = (out - along * out.dot(along)).normalized(); x = along.cross(out).normalized(); f = Matrix((x, out, along)).transposed().to_4x4(); lift = out * (3.2 * B.ease(off, .3, 1)) + x * (5.5 * B.ease(off, .3, 1)); gone = off >= 1
        for sg, o in zip((-1, 1), self.jaws): o.matrix_world = Matrix.Translation(at + lift + out * sg * (r + .05 + .3 * B.ease(off, 0, .35))) @ f @ Matrix.Diagonal((1.5, .09, .13, 1)); o.hide_render = gone
        self.grip.matrix_world = Matrix.Translation(at + lift + x * .78) @ f @ Matrix.Diagonal((.16, .5 + .6 * B.ease(off, 0, .35), .2, 1)); self.grip.hide_render = gone
