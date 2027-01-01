"""Lay the sounds on the film.  python mix_sfx.py <folder of sounds> <film in> <film out>

B3 when the camera goes in, B1 when it comes out. Long moves only: none on the figure in
pain, where a bright chord would be wrong, and none on the stitching or the risks. The figure in pain has a heartbeat, each
beat landing as the red pulse behind the hand is brightest: scene.py makes it 1.15 a second, counted from 39 s."""
import subprocess, sys
folder, film, out = sys.argv[1:4]; PERSON = "--person" in sys.argv       # --person: the version where the glass man becomes real, 3 s longer
PEAK, LEVEL = .72, -6       # where both sounds are loudest, in seconds; dB under the file's own level
IN, OUT = "transition-b3-major-light", "transition-b1-major"
MOVES = [(28.7, IN, "into the narrowed artery"), (53.2, OUT, "out to the whole body"), (98.8, IN, "down to the join"), (148., OUT, "out to the hundred"), (155.3, IN, "across to who is at higher risk")]
if PERSON: MOVES = [(t + 3 * (t > 45), k, w) for t, k, w in MOVES]
f = "".join(f"[{1 if k == IN else 2}:a]" + f"asplit={sum(m[1] == k for m in MOVES)}" + "".join(f"[{'i' if k == IN else 'o'}{n}]" for n in range(sum(m[1] == k for m in MOVES))) + ";" for k in (IN, OUT)); seen = {IN: 0, OUT: 0}
for i, (t, k, _) in enumerate(MOVES): f += f"[{'i' if k == IN else 'o'}{seen[k]}]adelay={round((t - PEAK) * 1000)}:all=1,volume={LEVEL}dB[s{i}];"; seen[k] += 1
BEATS = [((42.7 if PERSON else 39) + (n + .25) / 1.15 - .05, v) for n, v in enumerate((-9, -5, -3, -3, -4, -9))]          # when, and how loud: it comes up and goes away again
f += f"[3:a]asplit={len(BEATS)}" + "".join(f"[h{i}]" for i in range(len(BEATS))) + ";" + "".join(f"[h{i}]adelay={round(t * 1000)}:all=1,volume={v}dB[b{i}];" for i, (t, v) in enumerate(BEATS))
f += "".join(f"[s{i}]" for i in range(len(MOVES))) + "".join(f"[b{i}]" for i in range(len(BEATS))) + f"amix=inputs={len(MOVES) + len(BEATS)}:normalize=0:duration=longest,apad[a]"
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", film, "-i", f"{folder}/{IN}.wav", "-i", f"{folder}/{OUT}.wav", "-i", f"{folder}/heartbeat.wav", "-filter_complex", f, "-map", "0:v", "-map", "[a]", "-shortest", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", out], check=True); print(len(MOVES), "camera sounds and", len(BEATS), "heartbeats laid")
