"""Trace the heart arteries in the angiogram: lines and widths, in pixels of the 512 x 512 picture. The picture is never saved in this repo.

It is in the ARCADE set, CC0 (Popov 2024, doi.org/10.5281/zenodo.10390295): stenosis/test 73.png, the same picture as syntax/test 166.png.
Copy read: huggingface.co/datasets/MedOtter/ARCADE. The experts' outlines there name the main artery's parts and mark the narrowing.

    python trace_xray.py --set <folder with stenosis_test.parquet and syntax_test.parquet> --out arteries.json [--look look.png]
"""
import argparse, json
import cv2, numpy as np, pyarrow.parquet as pq
from scipy import ndimage as nd
from skimage.filters import frangi
from skimage.graph import route_through_array

# the branches: a few places each passes through, read by eye off the picture on a 1000 x 1000 grid; the line between them follows the shadow. half width in pixels at the start and at the end
BRANCHES = {
    "circumflex": ((5.2, 4.4), [(288, 113), (390, 72), (440, 42), (497, 12)]),
    "marginal_1": ((3.8, 2.), [(500, 15), (545, 62), (570, 110), (582, 168), (625, 197), (690, 208), (725, 240), (765, 235), (770, 275), (757, 318), (800, 330), (825, 360), (808, 412)]),
    "marginal_2": ((3.2, 1.4), [(515, 12), (560, 52), (600, 90), (680, 112), (735, 150), (770, 185), (790, 235), (820, 290), (855, 360), (880, 405), (903, 445), (915, 490)]),
    "marginal_3": ((2.8, 1.8), [(497, 18), (482, 60), (497, 125), (512, 190), (540, 235), (585, 250)]),
    "diagonal_1": ((2.6, 1.2), [(430, 145), (497, 130), (540, 190), (603, 270), (603, 300), (645, 330), (690, 360), (727, 400), (702, 432)]),
    "diagonal_2": ((3., 1.4), [(545, 383), (590, 410), (598, 490), (628, 500), (615, 560), (650, 590), (690, 628), (745, 638)]),
    "diagonal_2b": ((1.8, 1.), [(615, 560), (655, 543), (710, 555), (778, 590)]),
    "septal_1": ((1.7, .9), [(478, 200), (440, 245), (415, 290), (413, 350)]), "septal_2": ((1.8, .9), [(505, 240), (470, 300), (452, 370), (448, 440)]),
    "lad_b": ((2., 1.1), [(737, 790), (727, 740), (735, 713), (780, 675), (808, 630)]), "lad_c": ((2., 1.), [(817, 812), (845, 745), (905, 675), (930, 665), (930, 622)]),
}


def load(folder, part, name):
    for b in pq.ParquetFile(f"{folder}/{part}.parquet").iter_batches(64):
        for r in b.to_pylist():
            if r["file_name"] == name: return [cv2.imdecode(np.frombuffer(r[k]["bytes"], np.uint8), 0) for k in ("image", "mask")]


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--set", required=True); a.add_argument("--out", required=True); a.add_argument("--look"); a = a.parse_args()
    img, narrow = load(a.set, "stenosis_test", "73.png"); same, part = load(a.set, "syntax_test", "166.png"); assert (img == same).all()
    f = img.astype(float); flat = f - cv2.GaussianBlur(f, (0, 0), 18); v = frangi(flat, sigmas=(1.2, 1.8, 2.6, 3.6, 5), beta=.6, gamma=None, black_ridges=True); v /= np.percentile(v, 99.7)
    parts = {}; cost = 1 / (np.clip(v, 0, 1) + .03)
    for name, ((r0, r1), way) in BRANCHES.items():
        q = [(min(511, round(y * .512)), min(511, round(x * .512))) for x, y in way]; line = []
        for u, w in zip(q, q[1:]): line += route_through_array(cost, u, w, geometric=True)[0][bool(line):]
        z = np.array(line, float); z = np.stack([nd.gaussian_filter1d(z[:, i], 2.5, mode="nearest") for i in (0, 1)], 1)[::3]; k = np.linspace(0, 1, len(z)); parts[name] = dict(xy=[[round(float(c), 1), round(float(d), 1)] for d, c in z], r=[round(float(r0 + (r1 - r0) * t), 2) for t in k])
    # the main artery as one line, from the catheter's tip to its far end, down the middle of the outlines
    main = np.isin(part, (5, 6, 7, 8)); d = nd.distance_transform_edt(main); cost = np.where(main, 1 / (d + .3) ** 2, 1e3); ends = [(100, 82), (419, 420)]; ends = [tuple(np.argwhere(main)[np.argmin(((np.argwhere(main) - e) ** 2).sum(1))]) for e in ends]; path, _ = route_through_array(cost, *ends, geometric=True)
    # its width where the dye is, half way up each side of the shadow, not the hand-drawn outline
    s = np.array(path, float); s = np.stack([nd.gaussian_filter1d(s[:, i], 3, mode="nearest") for i in (0, 1)], 1); t = np.gradient(s, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); n = np.stack([-t[:, 1], t[:, 0]], 1); o = np.arange(-11, 11.01, .25)
    prof = np.stack([nd.map_coordinates(f, (s + n * k).T, order=1, mode="nearest") for k in o], 1); prof = nd.gaussian_filter1d(prof, 2, axis=0); half = []
    for row in prof:
        i0 = 28 + np.argmin(row[28:61]); low = row[i0]; sides = []
        for side in (row[i0::-1], row[i0:]): top = side[:36].max(); j = np.argmax(side > (low + top) / 2); sides.append(j * .25)
        half.append(sum(sides) / 2)
    half = nd.median_filter(np.array(half), 9); inside = [bool(narrow[tuple(p)]) for p in path]; cuts = [k for k, x in enumerate(inside) if x]
    json.dump(dict(source="ARCADE stenosis/test 73.png, CC0, doi.org/10.5281/zenodo.10390295", size=512, main=dict(xy=[[round(float(p[1]), 1), round(float(p[0]), 1)] for p in s], r=[round(float(h), 2) for h in half], narrowing=[cuts[0], cuts[-1]]), branches=parts), open(a.out, "w"))
    print(len(parts), "branches;", "main", len(path), "steps; narrowing at steps", cuts[0], "to", cuts[-1])
    for i in range(0, len(path), 25): print(i, "part", part[tuple(path[i])], "width px %.1f" % (2 * half[i]), "NARROWING" if inside[i] else "")
    if a.look:
        c = cv2.resize(cv2.cvtColor(img, cv2.COLOR_GRAY2BGR), (1024, 1024), interpolation=cv2.INTER_CUBIC); b = c.copy()
        for q in parts.values(): cv2.polylines(b, [np.int32(np.array(q["xy"]) * 2)], False, (80, 255, 80), 2)
        for i, p in enumerate(s): cv2.circle(b, (int(p[1] * 2), int(p[0] * 2)), max(1, int(half[i] * 2)), (0, 0, 255) if inside[i] else (0, 200, 255), 1)
        cv2.imwrite(a.look, np.hstack([c, b]))
