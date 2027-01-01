"""The film with the glass man becoming real. Makes a new set of pictures, 24 a second, beside the approved film's; then letter.py --fps 24.

    python with_person.py <the film's pictures, 24 a second> <scene.py --whole, where the glass shows> <its small run, for the points> <Omni's clip, as pictures> <out>

New film seconds: the old film up to IN, then clip second -2.5 to 9.2, then the old film from OUT, LONGER seconds later.
"""
import json, os, sys
import numpy as np
from PIL import Image
old, link, pts, omni, out = sys.argv[1:6]; os.makedirs(out, exist_ok=True)
IN, OUT, LONGER, FPS, ZERO = 36.9, 45.6, 3., 24, 39.4                     # ZERO = the film second where Omni's clip starts
MAP = [(36.9, 36.9), (38.4, 37.1), (38.5, 37.45), (43., 43.), (47.85, 44.85), (48.6, 45.6)]    # new second -> the old second whose words are shown
S = lambda t, a, b: (lambda q: q * q * (3 - 2 * q))(min(1, max(0, (t - a) / (b - a))))
have = {int(n[:5]): f"{link}/{n}" for n in os.listdir(link) if n.endswith((".png", ".jpg"))}; W, H = Image.open(next(iter(have.values()))).size
rgb = lambda p: np.asarray(Image.open(p).convert("RGB").resize((W, H), Image.LANCZOS), np.float32) / 255
Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
end = json.load(open(f"{old}/{max(n for n in os.listdir(old) if n.endswith('.json'))}"))["t"] + LONGER
patch = lambda q: q[H // 12:H * 5 // 12, W * 3 // 64:W * 13 // 64].reshape(-1, 3).mean(0)
off = np.array([patch(rgb(have[min(have, key=lambda q: abs(q - 60 - k))])) - patch(rgb(f"{omni}/{k + 1:03d}.png")) for k in range(192)]); pad = np.pad(off, ((6, 6), (0, 0)), "edge")
OFF = np.stack([pad[k:k + 13].mean(0) for k in range(192)]).astype(np.float32)          # smoothed over half a second: matched picture by picture, the background jumped a whole step at times
for f in range(round(end * FPS) + 1):
    T = f / FPS; s = T - ZERO; name = f"{out}/{f:05d}"
    if T < IN or T >= OUT + LONGER:
        n = f"{old}/{int((T if T < IN else T - LONGER) * FPS + 1e-6):05d}"; src = next(p for p in (n + ".jpg", n + ".png") if os.path.exists(p)); m = json.load(open(n + ".json")); m["clock"] = T
        ext = src[-4:]; os.path.exists(name + ext) or os.symlink(os.path.abspath(src), name + ext); json.dump(m, open(name + ".json", "w")); continue
    n = min(281, round((s + 2.5) * 24)); k = min(191, max(0, round(s * 24))); P = json.load(open(f"{pts}/{n:05d}.json"))["points"]; a, b = P["Pain"], P["Pain and 10 cm"]
    cx, cy = a[0] * W, (1 - a[1]) * H; cm = np.hypot((b[0] - a[0]) * W, (b[1] - a[1]) * H) / 10; assert n in have or .45 <= s <= 6.6, n; im = rgb(have[min(have, key=lambda q: abs(q - n))]); real = 0.        # where only the real man shows, any glass picture will do for its background
    if 0 <= s <= 7.5:
        man = rgb(f"{omni}/{k + 1:03d}.png")
        man = man + OFF[k] * (1 - man.mean(2, keepdims=True)) + np.random.default_rng(f).uniform(-.5, .5, (H, W, 1)).astype(np.float32) / 255          # Omni's background came back a little greener than ours
        if s <= 6.6: real = np.full((H, W), S(s, 0, .45), np.float32)
        else: R = np.hypot(X - cx, Y - cy) / cm; edge = 95 * S(s, 6.6, 7.5) ** 1.6; real = 1 - np.clip((edge - R) / 9 + .5, 0, 1) * (edge > .5)                      # the glass opens from the heart outwards
        im = im * (1 - real[..., None]) + man * real[..., None]
    beat = .5 + .5 * np.sin((s - 3.3) * 2 * np.pi * 1.15); hurt = S(s, 3.8, 5.) * (1 - S(s, 7.9, 9.)) * (.34 + .3 * beat)
    if hurt > .003:
        R = np.hypot(X - cx, Y - cy) / cm / (11 + 2.2 * beat); g = np.clip(1 - R * R, 0, 1) ** 1.3 * hurt
        skin = np.clip((im[..., 0] - im[..., 2]) / .12, 0, 1) * real; g = (g * (1 - .8 * skin))[..., None]                                            # behind his hand, over his shirt
        im = im * (1 - g) + np.array([1., .29, .19], np.float32) * g
    Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype(np.uint8)).save(name + ".jpg", quality=94); json.dump({"t": float(np.interp(T, *zip(*MAP))), "clock": T, "show": max(1 - S(T, 36.9, 37.25), S(T, 38.45, 38.6)), "points": P}, open(name + ".json", "w"))
print(f, "pictures, film", round(end, 2), "s")
