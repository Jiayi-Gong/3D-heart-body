"""Lay the music under the finished film.  python mix_music.py <shaped music.wav> <voice.wav, as placed> <film in> <film out> [--breathe]

steady: one level all through, UNDER LU below the film. --breathe: the same level under her words, LIFT dB more in the longer pauses.
Never lifts while he is in pain or over the risks. Both take a little out of the music where a voice sits (1 to 4 kHz)."""
import re, subprocess, sys
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfiltfilt
music, voice, film, out = sys.argv[1:5]; UNDER, LIFT, LONG = 18., 6., 1.5; KEEP = [(36., 49.5), (149., 182.3)]
def lufs(p, *cut): return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", subprocess.run(["ffmpeg", "-hide_banner", *cut, "-i", p, "-map", "0:a", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr)[-1])
v, r = sf.read(voice); d = len(v) / r; n = int(d * 100); loud = np.abs(v[:n * (r // 100)].reshape(n, -1)).max(1) > .004; m, R = sf.read(music); m = m[:int(d * R)]
m = np.pad(m, ((0, max(0, int(d * R) - len(m))), (0, 0))); m = m - .37 * sosfiltfilt(butter(1, (1000, 4000), "band", fs=R, output="sos"), m, axis=0)          # about 4 dB out, gently
g = np.zeros(n); i = 0; lifts = []
while i < n:
    if loud[i]: i += 1; continue
    j = i
    while j < n and not loud[j]: j += 1
    a, b = i / 100, j / 100
    if b - a >= LONG and not any(a < q and b > p for p, q in KEEP): lifts.append((round(a, 1), round(b, 1))); t = np.arange(i, j) / 100; up = np.clip((t - a - .2) / .9, 0, 1); down = np.clip((b - .1 - t) / .7, 0, 1) if j < n else 1; g[i:j] = np.minimum(up, down)
    i = j
g = g * g * (3 - 2 * g) if "--breathe" in sys.argv else g * 0; x = np.arange(len(m)) / R; env = 10 ** (np.interp(x, np.arange(n) / 100, g) * LIFT / 20) * np.clip(x / 1.5, 0, 1) * np.clip((d - x) / 3.5, 0, 1)
tmp = out + ".bed.wav"; sf.write(tmp, m, R); gain = 10 ** ((lufs(film) - UNDER - lufs(tmp)) / 20); sf.write(tmp, m * gain * env[:, None], R)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", film, "-i", tmp, "-filter_complex", "[0:a]aresample=48000[f];[f][1:a]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.84:level=false[a]", "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], check=True)
print(out.split("/")[-1], "music", round(lufs(film) - lufs(tmp), 1), "LU under overall;", len(lifts) if "--breathe" in sys.argv else 0, "pauses lifted", lifts if "--breathe" in sys.argv else ""); __import__("os").remove(tmp)
