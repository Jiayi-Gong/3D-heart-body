"""The same figure in pain: one open hand comes up and presses flat on the chest, its spread fingers gripping a little, while the body doubles over and the head drops.

figure(p): p = 0 standing as in body.py's shape, 1 = clutching the chest. The right hand (viewer's left). Every angle is an ESTIMATE, by eye.
lean(p) is the turn that anything inside the chest has to follow.
"""
import math
import numpy as np
import bpy
from mathutils import Matrix, Vector
import body

LEAN, BOW, HIP = 27., 24., (0, .5, 100.)           # degrees forward at the waist, degrees more at the neck, and where the waist bends
HOLD = dict(held=(9.4, -14.3, 127.), point=(-.95, .02, .3), face=(-.06, 1., 0), joints=(-.2, .36, .42))      # where the raised hand ends, which way it points, which way the palm looks, how the fingers bend
S = lambda t: max(0., min(1., t)) ** 2 * (3 - 2 * max(0., min(1., t)))
V = lambda *q: np.array(q, float)
unit = lambda v: v / np.linalg.norm(v)


def lean(p, heart=True):
    h = Vector(HIP) - (Vector(body.HEART) if heart else Vector()); return Matrix.Translation(h) @ Matrix.Rotation(math.radians(LEAN * S(p)), 4, "X") @ Matrix.Translation(-h)


def arm(p, raised):
    """Places along the arm, on the side where x > 0: upper arm, elbow, forearm, palm, fingers, thumb."""
    sh, up, low = V(19.6, .8, 139), 29.9, 27.; rest, held = V(30, -1.1, 83), V(*HOLD["held"]); k = S(p) if raised else 0
    wrist = rest + (held - rest) * k + V(3., -13., 0) * math.sin(math.pi * k)                      # it swings out in front on the way
    if not raised: wrist = rest + V(-1., -4., 0) * S(p)
    d = wrist - sh; r = min(np.linalg.norm(d), up + low - .15); d = unit(d); a = (up * up + r * r - low * low) / (2 * r); hgt = math.sqrt(max(0, up * up - a * a)); pole = V(.75, .15, -.65); pole = unit(pole - d * (pole @ d)); elbow = sh + d * a + pole * hgt; wrist = sh + d * r
    f = unit(wrist - elbow); face = unit(V(0, -1, 0) * (1 - k) + V(*HOLD["face"]) * k + V(-.8, 0, 0) * math.sin(math.pi * k)); f = unit(f * (1 - .86 * k) + V(*HOLD["point"]) * .86 * k); n = unit(face - f * (face @ f)); s = np.cross(f, n);
    if s @ (V(1, 0, 0) * (1 - k) + V(0, 0, 1) * k) < 0: s = -s                                      # the thumb's side: outwards when hanging, upwards on the chest
    lerp = lambda u, v, t: u + (v - u) * t
    limb = [(*sh, 5.1), (*lerp(sh, elbow, .2), 5.2), (*lerp(sh, elbow, .55), 5.3), (*lerp(sh, elbow, .88), 4.4), (*elbow, 4.25), (*lerp(elbow, wrist, .22), 4.7), (*lerp(elbow, wrist, .58), 3.7), (*lerp(elbow, wrist, .87), 2.6), (*wrist, 2.35)]
    palm = [(*(wrist + f * 1.5 + s * t), r_) for t, r_ in ((1.6, 1.5), (-1.5, 1.45))], [(*(wrist + f * 7.6 + s * t), r_) for t, r_ in ((2.6, 1.45), (-2.6, 1.3))]; plates = [([(*lerp(np.array(palm[0][0][:3]), np.array(palm[0][1][:3]), t), 1.5), (*lerp(np.array(palm[1][0][:3]), np.array(palm[1][1][:3]), t), 1.45)], 1.4) for t in (0, .33, .67, 1)]
    hold = S((p - .3) / .6) if raised else 0; joints = [.16 + (u - .16) * hold for u in HOLD["joints"]] if raised else [.16 + .2 * S(p)] * 3; fingers = []      # the first joints lift, the last two press: a grip, not a fist
    for i, ln in enumerate((7.4, 8.4, 7.8, 6.2)):
        q = wrist + f * 8.4 + s * (2.7 - 1.75 * i); pts = [(*q, 1.12)]; ang = 0; fan = (.2, .07, -.08, -.24)[i] * (.35 + .9 * hold); along = f * math.cos(fan) + s * math.sin(fan)
        for j, part in enumerate((.46, .3, .24)): ang += joints[j]; q = q + (along * math.cos(ang) + n * math.sin(ang)) * ln * part; pts.append((*q, (1.06, 1., .88)[j]))
        fingers.append((pts, .4))
    t0 = wrist + f * 2.4 + s * 2.6; t1 = t0 + f * (2.8 - .6 * k) + s * (2.4 + .5 * k) + n * (.9 - .7 * k); t2 = t1 + f * (2.7 - .7 * k) + s * (.9 + 1.4 * k) + n * (.8 - .5 * k); t3 = t2 + f * 1.7 + s * (.3 + .8 * k) + n * .5
    return [(limb, 3.)] + plates + [([(*t0, 1.6), (*t1, 1.3), (*t2, 1.1), (*t3, .9)], 1.5)] + fingers


def turned(x, y, z, deg, at):           # the places looked up, turned back, so that the shape itself turns forward
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg)); dy, dz = y - at[1], z - at[2]; return x, at[1] + dy * c + dz * s, at[2] - dy * s + dz * c


def figure(p, cell=.8, mat=None):
    old = body.CHAINS, body.FINGERS, body.LUMPS, body.CELL
    try:
        body.CELL = cell; body.CHAINS = [q for i, q in enumerate(old[0]) if i not in (1, 4)]; body.FINGERS = []; body.LUMPS = [q for q in old[2] if q[0] != (30.4, -1.3, 78.6)]
        lo, hi = np.array([-46., -34. - 30. * S(p), -1.]), np.array([46., 19., 178.]); ax = [np.arange(a, b, cell, dtype=np.float32) for a, b in zip(lo, hi)]; x, y, z = np.meshgrid(*ax, indexing="ij"); k = S(p)
        w = np.clip((z - 92) / 26, 0, 1); w = w * w * (3 - 2 * w); X, Y, Z = turned(x, y, z, LEAN * k * w, HIP); n = np.clip((Z - 144) / 14, 0, 1); n = n * n * (3 - 2 * n); X, Y, Z = turned(X, Y, Z, BOW * k * n, (0, 1.4, 149)); d = body.field(X.astype(np.float32), Y.astype(np.float32), Z.astype(np.float32))
        X, Y, Z = (q.astype(np.float32) for q in turned(x, y, z, LEAN * k, HIP))
        for sg in (-1, 1):
            for rows, b in arm(p, sg < 0): box, e = body.chain(rows, X * sg, Y, Z); d[box] = body.blend(d[box], e, b)
        pts, quads = body.surface(d, lo, cell)
    finally: body.CHAINS, body.FINGERS, body.LUMPS, body.CELL = old
    me = bpy.data.meshes.new("figure"); me.from_pydata((pts - np.array(body.HEART)).tolist(), [], quads.tolist()); me.validate(); ob = bpy.data.objects.new("figure", me); bpy.context.collection.objects.link(ob); m = ob.modifiers.new("s", "SMOOTH"); m.factor = .5; m.iterations = 5; new = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); ob.modifiers.clear(); ob.data = new; new.shade_smooth()
    if mat: new.materials.append(mat)
    return ob
