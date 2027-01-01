"""Packs figure-in-pain-fine.npz (35 MB) to about 6 MB, so that it fits in one parcel for the render app, and unpacks it there. Places are kept to 0.1 mm.

    python pack_poses.py pack <figure-in-pain-fine.npz> <poses.xz>      python pack_poses.py unpack <poses.xz> <figure-in-pain-fine.npz>"""
import lzma, sys
import numpy as np
job, src, out = sys.argv[1:4]; STEPS = 49
if job == "pack":
    z = np.load(src); sizes, parts = [], []
    for i in range(STEPS):
        v = np.round(z[f"v{i}"] / .01).astype(np.int32); f = z[f"f{i}"].astype(np.int32); g = f.copy(); g[:, 1:] -= f[:, :1]; g[:, 0] = np.diff(f[:, 0], prepend=0); sizes.append((len(v), len(f)))
        parts += [np.diff(v, axis=0, prepend=0).T.ravel(), g.T.ravel()]
    small = np.concatenate([p for p in parts[::2]]); assert np.abs(small).max() < 32767
    open(out, "wb").write(lzma.compress(np.array(sizes, np.int32).tobytes() + small.astype(np.int16).tobytes() + np.concatenate(parts[1::2]).astype(np.int32).tobytes(), preset=6))
else:
    b = lzma.decompress(open(src, "rb").read()); sizes = np.frombuffer(b, np.int32, STEPS * 2).reshape(-1, 2); a = np.frombuffer(b, np.int16, sizes[:, 0].sum() * 3, STEPS * 8); q = np.frombuffer(b, np.int32, sizes[:, 1].sum() * 4, STEPS * 8 + a.nbytes); d = {}; i = j = 0
    for n, (nv, nf) in enumerate(sizes):
        d[f"v{n}"] = (np.cumsum(a[i:i + nv * 3].reshape(3, nv).T.astype(np.int32), axis=0) * .01).astype(np.float32); g = q[j:j + nf * 4].reshape(4, nf).T.copy(); g[:, 0] = np.cumsum(g[:, 0]); g[:, 1:] += g[:, :1]; d[f"f{n}"] = g; i += nv * 3; j += nf * 4
    np.savez(out, **d)
