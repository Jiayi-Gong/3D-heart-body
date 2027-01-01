"""Cut the eight recordings into the 41 lines and lay each on the film where that line starts.
python place_voice.py <folder of whisper json, scene-NN.json> <out.wav>   prints how each line fits. Changes no recording."""
import difflib, json, os, re, sys
import numpy as np, soundfile as sf
here = os.path.dirname(os.path.abspath(__file__)); jd, out = sys.argv[1:3]
T = json.load(open(here + "/../times.json")); L = {q["line"]: q for q in T["lines"]}
if "--person" in sys.argv:                                                  # the version where the glass man becomes real: 3 s longer, and line 9 waits for him
    T["total"] += 3
    for k, q in L.items(): q["start"] += 1.4 if k == 9 else 3 if k > 9 else 0
BLOCKS = [(1, 4), (5, 9), (10, 16), (17, 20), (21, 28), (29, 31), (32, 36), (37, 41)]
letters = lambda s: re.sub(r"[^a-z0-9]", "", s.lower()); R = None; pieces = {}
for b, (a, z) in enumerate(BLOCKS, 1):
    x, r = sf.read(f"{here}/scenes/scene-{b:02d}.wav"); x = x.mean(1) if x.ndim > 1 else x; assert R in (None, r); R = r
    h = int(.01 * r); n = len(x) // h; e = 20 * np.log10(np.sqrt((x[:n * h].reshape(n, h) ** 2).mean(1)) + 1e-9); quiet = e < e.max() - 38
    gaps = []; i = 0
    while i < n:
        if quiet[i]:
            j = i
            while j < n and quiet[j]: j += 1
            gaps.append((i * .01, j * .01)); i = j
        else: i += 1
    heard, when = "", []
    for seg in json.load(open(f"{jd}/scene-{b:02d}.json"))["transcription"]:
        for t in seg["tokens"]:
            w = letters(t["text"]) if not t["text"].startswith("[_") else ""; heard += w; when += [t["t_dtw"] / 100] * len(w)
    said = [letters(L[k]["text"]) for k in range(a, z + 1)]; m = difflib.SequenceMatcher(None, "".join(said), heard, autojunk=False).get_matching_blocks(); cuts = []
    for c in np.cumsum([len(w) for w in said])[:-1]:                        # the last letter heard before the line ends, the first after it
        before = [when[q.b + min(q.size, c - q.a) - 1] for q in m if q.size > 2 and q.a < c]; after = [when[q.b + max(0, c - q.a)] for q in m if q.size > 2 and q.a + q.size > c]
        at = (before[-1] + after[0]) / 2 if before else after[0]
        near = [g for g in gaps if abs((g[0] + g[1]) / 2 - at) < .9 and g[0] > (cuts[-1][1] + .2 if cuts else .1) and g[1] - g[0] > .05]
        if not near: i0 = max(0, int((at - .3) * 100)); q0 = i0 + int(np.argmin(np.convolve(e[i0:i0 + 60], np.ones(5) / 5, 'same')[2:-2])) + 2; near = [(q0 * .01, q0 * .01)]     # no pause: the quietest moment
        g = max(near, key=lambda g: (g[1] - g[0]) - .25 * abs((g[0] + g[1]) / 2 - at)); cuts.append(g)
    first = gaps[0][1] if gaps and gaps[0][0] == 0 else 0; last = gaps[-1][0] if gaps and gaps[-1][1] > n * .01 - .03 else n * .01
    if "-v" in sys.argv: print(b, [round(g[0], 2) for g in gaps if g[1] - g[0] > .1], cuts, first, last)
    starts = [first] + [g[1] for g in cuts]; ends = [g[0] for g in cuts] + [last]
    lows = [max(0, first - .05)] + [max(g[1] - .05, (g[0] + g[1]) / 2) for g in cuts]; highs = [min(g[0] + .09, (g[0] + g[1]) / 2) for g in cuts] + [last + .09]      # never past the middle of the pause, or a sliver of the next word is heard
    for k, s, f, lo, hi in zip(range(a, z + 1), starts, ends, lows, highs):
        p = x[int(lo * r):int(hi * r)].copy(); q = int(.015 * r); p[:q] *= np.linspace(0, 1, q); p[-q:] *= np.linspace(1, 0, q); pieces[k] = (p, s, f)
film = np.zeros(int(T["total"] * R)); prev = 0
for k, (p, s, f) in pieces.items():
    at = max(L[k]["start"], prev); nxt = L[k + 1]["start"] if k + 1 in L else T["total"]; i = int(at * R); film[i:i + len(p)] += p[:len(film) - i]; d = f - s
    print(f"{k:3d} at {at:6.2f}{' LATE' if at > L[k]['start'] + .01 else ''} lasts {d:5.2f} (guess {L[k]['end'] - L[k]['start']:5.2f}) gap after {nxt - at - d:5.2f}  {len(L[k]['text'].split()) / d:.1f} w/s  {L[k]['text'][:44]}"); prev = at + d + .12
sf.write(out, film, R); print("voice", sum(f - s for _, s, f in pieces.values()))
