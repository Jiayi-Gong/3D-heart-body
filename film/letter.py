"""Puts the words, the few labels and a clock on the rough cut's frames, then makes the film.  python letter.py <frames> <out.mp4> [--fps 12] [--final: 1920 x 1080, no clock]"""
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
src, out = sys.argv[1:3]; fps = int(sys.argv[sys.argv.index("--fps") + 1]) if "--fps" in sys.argv else 12; W, H = 1280, 720; FINAL = "--final" in sys.argv; K = 1.5 if FINAL else 1; OUT = round(W * K), round(H * K); here = os.path.dirname(os.path.abspath(__file__))
find = lambda bold: next(p for p in (f"/usr/share/fonts/truetype/liberation/LiberationSans-{'Bold' if bold else 'Regular'}.ttf", f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if bold else ''}.ttf") if os.path.exists(p))
F = {k: ImageFont.truetype(find(b), round(z * K)) for k, (b, z) in dict(words=(0, 27), label=(1, 23), small=(0, 17), title=(1, 62)).items()}
lines = json.load(open(here + "/times.json"))["lines"]
#        text, from, to, which side of its point, None = top left corner
LABELS = [("Real angiogram", 2.2, 7, None), ("Narrowing", 11.9, 16.6, "left"), ("3D shape estimated from one X-ray", 17.8, 27, None), ("Plaque", 29.4, 32.5, "right"), ("Short of blood", 35.5, 37.4, "right"), ("Chest", 60.7, 75.5, "right"), ("Leg", 65.1, 75.5, "farleft"), ("Forearm", 68.3, 75.5, "right"), ("Heart-lung machine", 82.1, 85.5, "over"),
          ("Still joined here", 93.8, 97.2, "right"), ("2 to 3 mm", 107.8, 111.2, "beside"), ("Human hair", 112.4, 119, "left"), ("Clamp", 123.4, 124.5, "right"), ("Second graft (vein)", 135.8, 137.6, "left"), ("Narrowings remain", 137.4, 140, "right"),
          ("Medicines", 140.8, 145.6, None), ("Not smoking", 142.6, 145.6, "below"), ("99 in 100", 150.6, 154.2, "head"), ("Risk is higher with:", 156.4, 164.8, "row"), ("Urgent operation", 156.4, 164.8, "mid"), ("Older age", 158.5, 164.8, "mid"), ("Other illness", 161.4, 164.8, "mid"), ("Such as lung, kidney or diabetes", 161.9, 164.8, "sub"), ("Bleeding", 171.7, 174.0, "right"), ("Stroke", 175.3, 176.7, "right"), ("Wound infection", 177.4, 179.7, "left")]


class Pen:
    """Draws in 1280 x 720 numbers on a picture of any size."""
    def __init__(self, im): self.d = ImageDraw.Draw(im)
    def go(self, what, xy, *a, **k):
        k |= {q: max(1, round(k[q] * K)) for q in ("width",) if q in k}; flat = [q for z in xy for q in (z if isinstance(z, tuple) else (z,))]; return getattr(self.d, what)(tuple(q * K for q in flat), *a, **k)
    def text(self, *a, **k): self.go("text", *a, **k)
    def line(self, *a, **k): self.go("line", *a, **k)
    def ellipse(self, *a, **k): self.go("ellipse", *a, **k)
    def rounded_rectangle(self, xy, r, **k): self.go("rounded_rectangle", xy, r * K, **k)
    def textbbox(self, xy, t, font): return tuple(q / K for q in self.d.textbbox(xy, t, font=font))
    def textlength(self, t, font): return self.d.textlength(t, font=font) / K


# a dot moved on to the thing it names, in 1280 x 720 numbers, and further dots on the same label
NUDGE = {"Narrowings remain": (7, 21), "Short of blood": (62, -46), "Human hair": (23, 0)}; ASIDE = {23: 690}          # a caption moved off what it would cover
ALSO = {"Narrowings remain": [(-204, 98)], "2 to 3 mm": ["2 to 3 mm, graft"]}


def fade(t, a, b, d=.35): return max(0., min(1., (t - a) / d, (b - t) / d))


def pill(d, xy, text, f, k, pad=9):
    x0, y0, x1, y1 = d.textbbox((0, 0), text, font=f); w, h = x1 - x0, y1 - y0; d.rounded_rectangle((xy[0], xy[1], xy[0] + w + 2 * pad, xy[1] + h + 2 * pad), 7, fill=(10, 20, 24, int(190 * k))); d.text((xy[0] + pad - x0, xy[1] + pad - y0), text, font=f, fill=(255, 255, 255, int(255 * k))); return w + 2 * pad, h + 2 * pad


names = sorted(n for n in os.listdir(src) if n.endswith((".png", ".jpg"))); p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OUT[0]}x{OUT[1]}", "-r", str(fps), "-i", "-", "-r", "24", "-c:v", "libx264", "-crf", "16" if FINAL else "20", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
for n in names:
    m = json.load(open(f"{src}/{n[:-4]}.json")); t = m["t"]; im = Image.open(f"{src}/{n}").convert("RGB").resize(OUT, Image.LANCZOS); lay = Image.new("RGBA", OUT); d = Pen(lay); show = m.get("show", 1)
    for text, a, b, side in LABELS:
        k = fade(t, a, b) * show
        if k <= 0: continue
        if side is None: pill(d, (28, 26), text, F["small" if "estimated" in text else "label"], k); continue
        if side == "row": pill(d, (24, 112), text, F["label"], k); continue
        if side == "below": pill(d, (28, 74), text, F["label"], k); continue
        if side == "head": pill(d, (70, H / 2 - 20), text, F["label"], k); continue          # beside the hundred, not over anybody's head
        x, y, z = m["points"][text]; dx, dy = NUDGE.get(text, (0, 0)); x0, y0 = x * W, (1 - y) * H; x, y = x0 + dx, y0 + dy; tw = d.textlength(text, font=F["label"]) + 18
        if side == "sub": sw = d.textlength(text, font=F["small"]); pill(d, (x - sw / 2 - 6, 49), text, F["small"], k, 6); continue      # over the symbols: under the feet, the spoken words cover them
        if side == "mid": pill(d, (x - tw / 2, 10), text, F["label"], k); continue
        at = dict(left=(x - 90 - tw, y - 50), farleft=(x - 200 - tw, y - 50), over=(x - 150 - tw, 20), beside=(x + 230, y - 170), right=(x + 90, y - 50), up=(x + 40, y - 96))[side]; at = (max(20, min(W - tw - 20, at[0])), max(20, min(H - 150, at[1])))
        end = (at[0] + (tw if side in ("left", "farleft", "over") else 0), at[1] + 18)
        for more in ALSO.get(text, []):
            ax, ay = more if isinstance(more, tuple) else (m["points"][more][0] * W - x0, (1 - m["points"][more][1]) * H - y0); d.line((x0 + ax, y0 + ay, *end), fill=(255, 255, 255, int(210 * k)), width=2); d.ellipse((x0 + ax - 4, y0 + ay - 4, x0 + ax + 4, y0 + ay + 4), fill=(255, 255, 255, int(255 * k)))
        d.line((x, y, *end), fill=(255, 255, 255, int(210 * k)), width=2); d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=(255, 255, 255, int(255 * k))); pill(d, at, text, F["label"], k)
    k = fade(t, 0.05, 1.7)
    if k > 0: d.text((W / 2, H / 2), "Heart bypass surgery", font=F["title"], anchor="mm", fill=(255, 255, 255, int(255 * k)))
    for q in lines[1:]:
        k = fade(t, q["start"] - .1, q["end"] + .25, .15) * show
        if k > 0 and q["text"]: w = d.textlength(q["text"], font=F["words"]); pill(d, (ASIDE.get(q["line"], (W - w) / 2 - 12), H - 74), q["text"], F["words"], k, 12)
    if not FINAL: d.text((W - 20, 18), f"ROUGH CUT  {m.get('clock', t):04.1f} s", font=F["small"], anchor="ra", fill=(255, 255, 255, 130))
    dark = max(0., min(1., (t - 184.1) / 1.2)); im = Image.blend(im, Image.new("RGB", OUT), dark) if dark else im; p.stdin.write(Image.alpha_composite(im.convert("RGBA"), lay).convert("RGB").tobytes())
p.stdin.close(); p.wait(); print(len(names), "frames ->", out)
