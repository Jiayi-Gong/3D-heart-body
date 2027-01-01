"""The film as pictures, camera sounds and music only: no captions, labels or voice. For the public repo, which holds none of the original film's words.

    python clean_film.py <pictures, 24 a second> <folder of sounds> <shaped music.wav> <out.mp4> [crf]"""
import os, subprocess, sys, tempfile
pics, sounds, music, out = sys.argv[1:5]; crf = sys.argv[5] if len(sys.argv) > 5 else "20"; here = os.path.dirname(os.path.abspath(__file__))
names = sorted(n for n in os.listdir(pics) if n.endswith((".jpg", ".png"))); long = len(names) / 24
from PIL import Image
W, H = Image.open(f"{pics}/{names[-1]}").size
with tempfile.TemporaryDirectory() as t:
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "24", "-i", "-", "-vf", f"scale=out_color_matrix=bt709:out_range=tv,fade=t=out:st={long - 1.3}:d=1.2", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-c:v", "libx264", "-preset", "medium", "-crf", crf, "-pix_fmt", "yuv420p", t + "/a.mp4"], stdin=subprocess.PIPE)
    for n in names: p.stdin.write(Image.open(f"{pics}/{n}").convert("RGB").resize((W, H)).tobytes())
    p.stdin.close(); assert p.wait() == 0
    subprocess.run([sys.executable, here + "/mix_sfx.py", sounds, t + "/a.mp4", t + "/b.mp4", "--person"], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", t + "/b.mp4", "-i", music, "-filter_complex", f"[1:a]loudnorm=I=-22:TP=-3:LRA=11,aresample=48000,afade=t=in:d=1.5,afade=t=out:st={long - 3.5}:d=3.4[m];[0:a][m]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.84:level=false[a]", "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", str(long), out], check=True)
print(len(names), "pictures", round(long, 1), "s", os.path.getsize(out) // 1000000, "MB")
