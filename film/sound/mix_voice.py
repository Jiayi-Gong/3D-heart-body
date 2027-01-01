"""Lay the voice on the film that already has its sounds; the sounds dip while she speaks.  python mix_voice.py <voice.wav> <film in> <film out>"""
import re, subprocess, sys
voice, film, out = sys.argv[1:4]
loud = float(re.findall(r"I:\s+(-[\d.]+) LUFS", subprocess.run(["ffmpeg", "-hide_banner", "-i", voice, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr)[-1])
f = f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={-16.5 - loud:.2f}dB,asplit[v][k];[0:a][k]sidechaincompress=threshold=0.03:ratio=5:attack=60:release=450[s];[s][v]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.84:level=false[a]"
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", film, "-i", voice, "-filter_complex", f, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", out], check=True); print("voice raised", round(-16.5 - loud, 1), "dB")
