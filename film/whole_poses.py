"""The figure in pain in 49 fine steps, for scene.py --whole.  <blender python> whole_poses.py <out.npz> [part i/4]   Joined by the last run: whole_poses.py <out.npz> join"""
import glob, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "source"))
import numpy as np
out, what = sys.argv[1:3]; d = {}
if what == "join":
    for f in glob.glob(out + ".part*.npz"): d |= dict(np.load(f))
    assert len(d) == 98, len(d); np.savez_compressed(out, **d); [os.remove(f) for f in glob.glob(out + ".part*.npz")]; sys.exit()
import pose
i, k = map(int, what.split("/"))
for n in range(i, 49, k):
    me = pose.figure(n / 48, .8).data; v = np.empty(len(me.vertices) * 3, "f"); me.vertices.foreach_get("co", v); d[f"v{n}"] = v.reshape(-1, 3); d[f"f{n}"] = np.array([list(p.vertices) for p in me.polygons], dtype=object if len({len(p.vertices) for p in me.polygons}) > 1 else int); print(n, flush=True)
np.savez_compressed(f"{out}.part{i}.npz", **d)
