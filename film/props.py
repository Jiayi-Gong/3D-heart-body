"""The things round the heart. The ribs and the heart-lung machine are the finished models in source/chest-3d and source/heart-lung-machine-3d.
Where the grafts and the machine stand is an ESTIMATE. Centimetres, the heart's middle at the origin; P() turns body places (feet at z 0) into them."""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "source"))
import bpy, bmesh
from mathutils import Matrix, Vector
import importlib.util
import build as B, body
def finished(name, folder):          # each model's file is called build.py
    q = importlib.util.spec_from_file_location(name, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "source", folder, "build.py")); m = importlib.util.module_from_spec(q); q.loader.exec_module(m); return m


C, H = finished("chest3d", "chest-3d"), finished("hlm3d", "heart-lung-machine-3d")

P = lambda x, y, z: Vector((x, y, z)) - Vector(body.HEART)


def flat(name, col, alpha=1., glow=0., rough=.6):
    m = bpy.data.materials.new(name); b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); c = B.srgb(col)
    for k, v in {"Base Color": c, "Alpha": alpha, "Roughness": rough, "Emission Color": c, "Emission Strength": glow}.items(): b.inputs[k].default_value = v
    return m


def line(name, pts, r, mat, m=8, n=8): c = B.spline(pts, n); return B.tube(name, c, [r] * len(c), mat, m)


def box(name, at, size, mat): bpy.ops.mesh.primitive_cube_add(size=1, location=at); o = bpy.context.object; o.scale = size; o.name = name; o.data.materials.append(mat); return o


def soft(o):
    """Rounded edges, as on a real instrument."""
    k = o.modifiers.new("b", "BEVEL"); k.width, k.segments = .16, 4; o.data.shade_smooth(); return o


def rod(name, at, r, h, mat, axis="Z"):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=at, vertices=24); o = bpy.context.object; o.name = name; o.rotation_euler = dict(Z=(0, 0, 0), Y=(math.pi / 2, 0, 0), X=(0, math.pi / 2, 0))[axis]; o.data.materials.append(mat); o.data.shade_smooth_by_angle() if hasattr(o.data, "shade_smooth_by_angle") else None; return o


def bones():
    """Materials for the chest: bone, cartilage, and the spongy red inside where the breastbone is cut."""
    return B.tissue("bone", "d2bf9a", "ebdfc4", .62, .05, .9, .06), B.tissue("gristle", "b4c8cc", "d9e6e6", .34, .45, .7, .05), B.tissue("cutbone", "5f1712", "b2564a", .55, .25, 5., .5)


def living(name, dark, light, glow=.1):
    """A graft's own colour on a wet, living surface. The colours are a code, not nature: the new route has to be found at a glance."""
    m = B.tissue(name, dark, light, .46, .12, 2.2, .1); b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Emission Color"].default_value = B.srgb(light); b.inputs["Emission Strength"].default_value = glow; b.inputs["Subsurface Radius"].default_value = (.5, .6, .6); return m


GRAFTS = {      # the person's left is x > 0
    "chest": ([Vector((2.7, 1.5, 9.7)), Vector((2.7, -2.2, 11.3))] + [P(float(C.half(max(z, 128.5))) + 1.24, float(C.back(max(z, 128.))) + .55, z) for z in (139.6, 136, 132, 128, 124.5, 121)], .2),      # 1.24 cm out from the edge of the breastbone: CT of 164 people, doi.org/10.4261/1305-3825.DIR.4788-11.1
    "forearm": ([P(24.6, -2.9, 108), P(26.8, -3.6, 102), P(29.2, -3.2, 94), P(31., -2.7, 86.5)], .16),
    "leg": ([P(-6.6, -1.2, 9), P(-5.4, 0, 20), P(-4.9, 2., 34), P(-4.6, 2.6, 48), P(-3.4, 0, 62), P(-3.2, -3.4, 76), P(-6.6, -7., 89)], .24),
}


STAND = Vector((80, 8, -77))                # the machine's floor, on the person's left (viewer's right), lifted so that it shares the picture with the chest


def machine():
    """The finished model, standing on its floor: (its materials with how solid each is when fully shown, its parts)."""
    M = H.materials(); obs = H.machine(M); bpy.context.view_layer.update()
    for o in obs: o.matrix_world = Matrix.Translation(STAND) @ o.matrix_world
    return [(m, H.CLEAR.get(k, 1.)) for k, m in M.items()], obs


TUBES = {   # dark blood out of the right atrium to the machine; bright blood back to the aorta. Drawn thicker than life
    "out": ([Vector((-4.4, -1.2, 1.6)), Vector((-3.6, -7., 7)), Vector((-1., -14., 12.5)), Vector((12, -20, 14)), Vector((30, -17, 15)), STAND + Vector((-38, -10, 118)), STAND + Vector((-29, -8, 109))], .65),
    "back": ([STAND + Vector((-35., -9.5, 67.5)), STAND + Vector((-41, -14, 66)), Vector((32, -20, 2)), Vector((16, -22, 8)), Vector((3., -15., 9.5)), Vector((-1.2, -7.5, 8)), Vector((-1.9, -1.6, 5.6))], .55)}
