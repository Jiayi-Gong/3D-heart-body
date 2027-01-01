"""Sounds for the film, made here from plain tones: free, no licence to record.  python make_sfx.py <folder>

Three camera-transition sounds to choose from. None has broad noise in it."""
import os, sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfiltfilt
R = 48000; out = sys.argv[1]; os.makedirs(out, exist_ok=True); rng = np.random.default_rng(4)


def t(d): return np.arange(int(d * R)) / R
def bell(x, peak, rise, fall): return np.where(x < peak, np.exp(-((x - peak) / rise) ** 2), np.exp(-((x - peak) / fall) ** 2))
def glide(x, f0, f1, mid, w): f = f0 + (f1 - f0) / (1 + np.exp(-(x - mid) / w)); return 2 * np.pi * np.cumsum(f) / R
def low(s, f): return sosfiltfilt(butter(2, f, "low", fs=R, output="sos"), s)
def room(s, d=.9, wet=.22):
    n = int(d * R); k = rng.normal(size=(2, n)) * np.exp(-np.arange(n) / (.22 * R)); k = np.stack([low(q, 2600) for q in k]); k /= np.sqrt((k ** 2).sum(1, keepdims=True)); m = len(s) + n
    w = np.stack([np.fft.irfft(np.fft.rfft(s, m) * np.fft.rfft(q, m), m) for q in k]); dry = np.pad(s, (0, n)); return dry * (1 - wet) + w * wet


def save(name, s, peak=-9.): s = s / np.abs(s).max() * 10 ** (peak / 20); f = int(.03 * R); s[..., :f] *= np.linspace(0, 1, f); s[..., -f:] *= np.linspace(1, 0, f); wavfile.write(f"{out}/{name}.wav", R, (s.T * 32767).astype(np.int16))


x = t(1.7)      # A, glide: a deep, rounded swell that rises and settles as the camera passes
save("transition-a-deep-glide", room(bell(x, .8, .34, .3) * (np.sin(glide(x, 62, 118, .8, .13)) + .45 * np.sin(glide(x, 124, 236, .8, .13)) + .16 * np.sin(glide(x, 186, 354, .8, .13)))))
x = t(1.5)      # B, sweep: a soft chord that opens and closes, brightest in the middle
s = sum(np.sin(glide(x, f * .72, f, .62, .1) + p) / (i + 1.4) for i, (f, p) in enumerate(((196, 0), (293.7, 1), (392, 2), (587.3, .5), (784, 1.7)))); dark, bright = low(s, 330), low(s, 2400); m = bell(x, .72, .2, .24); save("transition-b-soft-sweep", room(bell(x, .72, .3, .3) * (dark * (1 - m) + bright * m)))
x = t(2.)       # C, glass: quiet high partials over a low breath of tone, for the glass figure
s = .8 * bell(x, .6, .3, .34) * np.sin(glide(x, 82, 110, .6, .12)) + sum(.13 / (1 + .5 * i) * bell(x, .62 + .06 * i, .09, .42) * np.sin(2 * np.pi * f * x + i) for i, f in enumerate((880, 1318.5, 1760, 2637))); save("transition-c-glass", room(s, 1.2, .3))


# B again in a major key. notes: where each starts and where it ends, both in the same key
def sweep(name, notes, d=1.5, close=330, open_=2400):
    x = t(d); s = sum(a * np.sin(glide(x, f0, f1, .62, .1) + 1.3 * i) for i, (f0, f1, a) in enumerate(notes)); m = bell(x, .72, .2, .24); save(name, room(bell(x, .72, .3, .3) * (low(s, close) * (1 - m) + low(s, open_) * m)))


C, D, E, F_, G, A, B_ = 261.63, 293.66, 329.63, 349.23, 392., 440., 493.88
sweep("transition-b1-major", [(C * .5, C * .5, .8), (G * .5, C, .7), (C, E, .75), (E, G, .5), (G, C * 2, .3), (C * 2, E * 2, .16)])                          # C major, rising through its own notes
sweep("transition-b2-major-lift", [(F_ * .5, G * .5, .7), (A * .5, B_ * .5, .55), (C, D, .6), (F_, G, .45), (A, B_, .38), (C * 2, D * 2, .16)], close=420, open_=2800)      # one major chord lifts to the next
sweep("transition-b3-major-light", [(G * .5, C, .6), (C, E, .7), (E, G, .55), (G, C * 2, .36), (C * 2, D * 2, .16), (E * 2, G * 2, .12)], 1.3, 520, 3400)        # higher and lighter, no bass


# one heartbeat, "lub-dub", as heard from inside the chest. The upper tones are there so that a phone's speaker still carries it
def thud(d, f0, f1, fall, a): x = t(d); ph = 2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-x / .028)) / R; e = (1 - np.exp(-x / .006)) * np.exp(-x / fall); return a * e * (np.sin(ph) + .5 * np.sin(2 * ph + .4) + .22 * np.sin(3 * ph + .9))
beat = np.zeros(int(.8 * R)); q = thud(.42, 92, 50, .075, 1.); beat[:len(q)] += q; q = thud(.34, 112, 64, .05, .62); k = int(.29 * R); beat[k:k + len(q)] += q
save("heartbeat", room(low(beat, 420), .35, .12))
