"""KEMET reel soundtrack (12 s): Mixkit #129 (120 BPM) from 13.59 s so its drop (16.09 s) lands on the gold flood at 2.5 s.
SFX synthesized in code on the same timeline, fade the last 0.8 s, two-pass loudnorm to -14 LUFS."""
import json, subprocess
from pathlib import Path
import numpy as np
import imageio_ffmpeg

HERE = Path(__file__).parent
FF, SR, T = imageio_ffmpeg.get_ffmpeg_exe(), 48000, 12.0
N = int(round(T * SR)); START = 16.09 - 2.5


def load(p):
    raw = subprocess.run([FF, "-v", "quiet", "-i", str(p), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


mix = load(HERE / "assets/audio/m129.mp3")[int(START * SR):][:N].copy() * 0.8
fi = int(0.15 * SR); mix[:fi] *= np.linspace(0, 1, fi)[:, None]

rng = np.random.default_rng(7)
def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / d)
def tick(f=1800, dur=.06):
    n = int(dur * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * t) * env(n, .001, .012)
def pop(dur=.12):
    n = int(dur * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * (500 * t + 2500 * t * t)) * env(n, .002, .03)
def whoosh(dur=.5):
    n = int(dur * SR); x = rng.standard_normal(n)
    k = 60; x = np.convolve(x, np.ones(k) / k, "same") * 6   # low-passed noise
    w = np.sin(np.pi * np.arange(n) / n) ** 2
    return x * w
def thump(dur=.35):
    n = int(dur * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * (90 * t - 60 * t * t)) * env(n, .003, .09)

EV = [(0.05, pop(), .10)]
EV += [(0.5 + i * .5, tick(), .10) for i in range(3)]            # hook words
EV += [(2.0, whoosh(.45), .05), (2.5, thump(), .35)]               # dot -> flood on the drop
EV += [(3.7, whoosh(.5), .07)]                                     # navy wipe
EV += [(4.0 + i, tick(1400), .09) for i in range(5)]               # one tick per service
EV += [(8.95, whoosh(.5), .07), (9.45, thump(), .25), (10.55, pop(), .10)]  # end sweep, KEMET, CTA
for t, s, gain in EV:
    s = s / (np.abs(s).max() + 1e-9) * gain
    i0 = int(round(t * SR)) - int(np.abs(s).argmax())             # land the peak on t
    lo, hi = max(0, i0), min(N, i0 + len(s))
    if hi > lo: mix[lo:hi] += s[lo - i0:hi - i0, None]
f0 = int(11.2 * SR); mix[f0:] *= np.linspace(1, 0, N - f0)[:, None] ** 1.3
rawp = HERE / "out/raw.wav"; rawp.parent.mkdir(exist_ok=True)
subprocess.run([FF, "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", str(rawp)], input=mix.astype(np.float32).tobytes(), check=True)
m = subprocess.run([FF, "-hide_banner", "-i", str(rawp), "-af", "loudnorm=I=-14:TP=-1:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
j = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
af = (f"loudnorm=I=-14:TP=-1:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
      f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
subprocess.run([FF, "-v", "error", "-y", "-i", str(rawp), "-af", af, "-ar", str(SR), str(HERE / "out/audio.wav")], check=True)
print("audio ->", HERE / "out/audio.wav")
