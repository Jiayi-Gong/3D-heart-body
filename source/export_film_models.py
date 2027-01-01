"""The film's finished models as files other programs open: ribs, heart-lung machine, and the heart with both grafts on.

    <blender python> export_film_models.py --xray <the angiogram, 512 x 512> --out <folder> [--only ribs,machine,grafts]
"""
import argparse, os, runpy, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [here]
SCENE = os.path.join(here, "..", "film", "scene.py")
import bpy, importlib.util
a = argparse.ArgumentParser(); a.add_argument("--xray"); a.add_argument("--out", required=True); a.add_argument("--only", default="ribs,machine,grafts"); a = a.parse_args(); OUT = os.path.abspath(a.out); os.makedirs(OUT, exist_ok=True)


def model(folder): q = importlib.util.spec_from_file_location(folder, f"{here}/{folder}/build.py"); m = importlib.util.module_from_spec(q); q.loader.exec_module(m); return m
def save(name, obs):
    bpy.ops.object.select_all(action="DESELECT"); [(setattr(o, "hide_render", False), o.hide_set(False), o.select_set(True)) for o in obs]; bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.export_scene.gltf(filepath=f"{OUT}/{name}.glb", use_selection=True, export_apply=True, export_vertex_color="ACTIVE", export_all_vertex_colors=False); print(name, len(obs), "parts", os.path.getsize(f"{OUT}/{name}.glb") // 1000, "kB")
def bsdf(m): return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
def plain(obs):
    """Colours that Blender works out as it draws are put on the points of the surface, because the web format cannot carry them."""
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = 1; sc.render.bake.use_pass_direct = sc.render.bake.use_pass_indirect = False; sc.render.bake.target = "VERTEX_COLORS"
    for o in obs: o.data.color_attributes.active_color = o.data.color_attributes.new("Col", "BYTE_COLOR", "POINT"); o.hide_render = False
    bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in obs]; bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"})
    web = bpy.data.materials.new("web"); at = web.node_tree.nodes.new("ShaderNodeVertexColor"); at.layer_name = "Col"; web.node_tree.links.new(at.outputs[0], bsdf(web).inputs["Base Color"]); bsdf(web).inputs["Roughness"].default_value = .4
    for o in obs: o.data.materials.clear(); o.data.materials.append(web)


if "ribs" in a.only:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    def mat(n, c, r): m = bpy.data.materials.new(n); bsdf(m).inputs["Base Color"].default_value = (*c, 1); bsdf(m).inputs["Roughness"].default_value = r; return m
    halves = model("chest-3d").chest(mat("bone", (.72, .62, .46), .6), mat("gristle", (.50, .58, .60), .4), mat("cut", (.45, .12, .09), .7), False); save("ribs", [o for _, obs in halves for o in obs])
if "machine" in a.only: bpy.ops.wm.read_factory_settings(use_empty=True); H = model("heart-lung-machine-3d"); save("heart-lung-machine", [o for o in H.machine(H.materials()) if o.type == "MESH"])
if "grafts" in a.only:
    with tempfile.TemporaryDirectory() as t:
        sys.argv = [SCENE, "--xray", a.xray, "--out", t + "/out", "--size", "64", "--samples", "1", "--at", "139.5"]
        import numpy as np; np.savez(t + "/figure-in-pain.npz", **{f"{k}{i}": np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], "f") if k == "v" else np.array([[0, 1, 2]]) for i in range(14) for k in "vf"})      # the figure in pain is not in these models
        g = runpy.run_path(SCENE, run_name="__main__")
    obs = [*g["parts"].values(), *g["left"], g["marked"], g["tight2"], g["vein2"], g["hose"].ob, *[q for t_ in (g["twigs"], g["twigs2"]) for w in t_.parts for q in w]]; names = {g["hose"].ob: "graft_chest_artery", g["vein2"]: "graft_leg_vein", g["marked"]: "narrowing_1", g["tight2"]: "narrowing_2"}
    for o in obs: o.name = names.get(o, o.name)
    bpy.ops.object.select_all(action="DESELECT"); plain(obs); save("heart-with-grafts", obs)
