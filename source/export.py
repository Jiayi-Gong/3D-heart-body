"""Files that other programs can open, made from build.py (the heart) and body.py (the see-through body).

    <blender python> export.py --out DIR [--size 1100] [--samples 24]

Writes heart.blend (full materials), heart.glb and heart-in-body.glb (colours baked on to the surface), and heart-in-body.png.
"""
import argparse, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import body
import build as B

a = argparse.ArgumentParser(); a.add_argument("--out", required=True); a.add_argument("--size", type=int, default=1100); a.add_argument("--samples", type=int, default=24); a = a.parse_args()
OUT = os.path.abspath(a.out); os.makedirs(OUT, exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True)
parts = B.build(); hub = B.stage(a.size, a.samples); sc = bpy.context.scene
bpy.ops.wm.save_as_mainfile(filepath=OUT + "/heart.blend", compress=True)


def only(obs): bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in obs]; bpy.context.view_layer.objects.active = obs[0]


# the body, already in centimetres round the heart
skin = body.build()
glass = bpy.data.materials.new("glass"); p = next(n for n in glass.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); N, L = glass.node_tree.nodes, glass.node_tree.links
for k, v in {"Base Color": (.55, .75, .85, 1), "Roughness": .25, "Alpha": .12}.items(): p.inputs[k].default_value = v
skin.data.materials.clear(); skin.data.materials.append(glass)

# colours baked on to the points of the surface, because the web format cannot carry computed ones
sc.cycles.samples = 1; sc.render.bake.use_pass_direct = sc.render.bake.use_pass_indirect = False; sc.render.bake.target = "VERTEX_COLORS"; plain = {}
for o in parts.values(): c = o.data.color_attributes.new("Col", "BYTE_COLOR", "POINT"); o.data.color_attributes.active_color = c
only(list(parts.values())); bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"}); full = {o: o.data.materials[0] for o in parts.values()}
web = bpy.data.materials.new("tissue_web"); q = next(n for n in web.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); at = web.node_tree.nodes.new("ShaderNodeVertexColor"); at.layer_name = "Col"; web.node_tree.links.new(at.outputs[0], q.inputs["Base Color"]); q.inputs["Roughness"].default_value = .4
for o in full: o.data.materials[0] = web


def glb(name, obs): only(obs); bpy.ops.export_scene.gltf(filepath=f"{OUT}/{name}.glb", use_selection=True, export_apply=True, export_vertex_color="ACTIVE", export_all_vertex_colors=False)


glb("heart", list(parts.values())); glb("heart-in-body", [*parts.values(), skin])
for o, m in full.items(): o.data.materials[0] = m

# the picture: the body as thin glass, brighter at its edges
fres = N.new("ShaderNodeLayerWeight"); fres.inputs[0].default_value = .35; rng = N.new("ShaderNodeMapRange"); rng.inputs["To Min"].default_value = .03; rng.inputs["To Max"].default_value = .55; L.new(fres.outputs["Facing"], rng.inputs[0]); L.new(rng.outputs[0], p.inputs["Alpha"])
cam = sc.camera; sc.cycles.samples = a.samples; sc.cycles.transparent_max_bounces = 16
def area(at_, e, s_): l = bpy.data.lights.new("l", "AREA"); l.energy = e; l.size = s_; o = bpy.data.objects.new("l", l); sc.collection.objects.link(o); o.location = at_; o.rotation_euler = (Vector((0, 0, -40)) - Vector(at_)).to_track_quat("-Z", "Y").to_euler()
area((-170, -200, 90), 350000, 120); area((190, 120, 40), 500000, 100); area((-150, 190, 0), 300000, 120)
for name, lens, at_, w, h in (("heart-in-body", 95, (0, -560, -41), .62, 1), ("heart-in-chest", 95, (0, -215, 6), 1, .9)): cam.data.lens = lens; cam.location = at_; sc.render.resolution_x, sc.render.resolution_y = int(a.size * w), int(a.size * h); sc.render.filepath = f"{OUT}/{name}.png"; bpy.ops.render.render(write_still=True)
print("DONE")
