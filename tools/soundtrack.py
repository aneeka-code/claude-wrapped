#!/usr/bin/env python3
"""How assets/soundtrack.m4a was made. You do not need to run this: the soundtrack ships with the repo.
Synthesised from scratch with numpy (no samples). Writes soundtrack.wav next to this file; encode with:
  ffmpeg -i tools/soundtrack.wav -c:a aac -b:a 128k assets/soundtrack.m4a"""
import numpy as np, wave, os
HERE = os.path.dirname(os.path.abspath(__file__))
# ---------- part 1: the base track
SR = 44100; DUR = 50.4; n = int(SR * DUR); t = np.arange(n) / SR
WIN = [1.35, 9.1, 15.1, 20.9, 27.1, 32.7, 38.3, 43.7]        # whoosh starts, just ahead of each card
SCENE = [3.5, 9.6, 15.6, 21.4, 27.6, 33.2, 38.8, 44.2]
L = np.zeros(n); Rr = np.zeros(n); rng = np.random.default_rng(7)
def add(sig, at, pan=0.0, g=1.0):
    i = int(at * SR); m = min(len(sig), n - i)
    if m <= 0: return
    L[i:i + m] += sig[:m] * g * (1 - max(0, pan)); Rr[i:i + m] += sig[:m] * g * (1 + min(0, pan))
def env(d, a=.01, r=.3):
    x = np.arange(int(d * SR)) / SR; return np.minimum(1, x / a) * np.minimum(1, (d - x) / r)
def lp(x, k):   # one-pole low-pass, k in (0,1]
    y = np.empty_like(x); acc = 0.0
    for i in range(len(x)): acc += k * (x[i] - acc); y[i] = acc
    return y
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
# warm pad: four chords, two bars each, slow swell
CH = [[45, 57, 60, 64, 67], [41, 53, 57, 60, 64], [48, 55, 60, 64, 67], [43, 55, 59, 62, 66]]
bar = 6.2
for b in range(int(DUR / bar) + 1):
    d = bar + 1.2; x = np.arange(int(d * SR)) / SR; s = np.zeros(len(x))
    for m in CH[b % 4]:
        f = hz(m)
        for det in (-.004, 0, .005): s += np.sin(2 * np.pi * f * (1 + det) * x + rng.random() * 6) / (1 + (m - 45) * .05)
        s += .25 * np.sin(2 * np.pi * f * 2 * x)
    s *= np.minimum(1, x / 2.2) * np.minimum(1, (d - x) / 1.6) * .028
    add(s, b * bar + 1.3 if b == 0 else b * bar, 0, 1 if b else .8)
# gentle pulse from the title onward
beat = bar / 8
for i in range(int((DUR - 3.5) / beat)):
    at = 3.5 + i * beat; x = np.arange(int(.22 * SR)) / SR
    s = np.sin(2 * np.pi * 55 * x * (1 + .6 * np.exp(-x * 40))) * np.exp(-x * 16) * (.22 if i % 4 == 0 else .0)
    if i % 2 == 1: s = s + rng.standard_normal(len(x)) * np.exp(-x * 60) * .03
    add(s, at)
# arpeggio sparkle
for i in range(int((DUR - 3.5) / (beat / 2))):
    at = 3.5 + i * beat / 2; c = CH[int(at / bar) % 4]; m = c[1 + (i * 3) % 4] + 12 + (12 if i % 8 == 5 else 0)
    x = np.arange(int(.5 * SR)) / SR; s = np.sin(2 * np.pi * hz(m) * x) * np.exp(-x * 7) * .035
    add(s, at, pan=(.5 if i % 2 else -.5))
# hook: heartbeat ember, then the bang
for at in (.15, .62, 1.05):
    x = np.arange(int(.3 * SR)) / SR; add(np.sin(2 * np.pi * 48 * x) * np.exp(-x * 14) * .5, at)
def whoosh(d, up=True):
    x = np.arange(int(d * SR)) / SR; nz = rng.standard_normal(len(x)); k = np.linspace(.01, .35, len(x)) if up else np.linspace(.35, .01, len(x))
    y = np.empty(len(x)); acc = 0.0
    for i in range(len(x)): acc += k[i] * (nz[i] - acc); y[i] = acc
    return y * np.sin(np.pi * x / d) ** 2
x = np.arange(int(2.2 * SR)) / SR
add(np.sin(2 * np.pi * (38 + 30 * np.exp(-x * 5)) * x) * np.exp(-x * 1.8) * .75 + rng.standard_normal(len(x)) * np.exp(-x * 5) * .18, 1.35)
for w in WIN[1:]:
    add(whoosh(1.7) * .5, w - .1, pan=-.3); add(whoosh(1.2, False) * .3, w + .9, pan=.3)
    x = np.arange(int(1.4 * SR)) / SR; add(np.sin(2 * np.pi * 52 * x) * np.exp(-x * 3) * .4, w + .95)
# count-up ticks on the token scene, bell on each reveal
for i in range(26):
    at = 4.0 + 1.9 * (1 - (1 - i / 26) ** 2); x = np.arange(int(.05 * SR)) / SR; add(np.sin(2 * np.pi * (1400 + i * 28) * x) * np.exp(-x * 90) * .09, at, pan=(i % 2) - .5)
for j, sc in enumerate(SCENE):
    x = np.arange(int(1.8 * SR)) / SR; m = [76, 79, 81, 84, 83, 79, 88, 91][j]
    add((np.sin(2 * np.pi * hz(m) * x) + .4 * np.sin(2 * np.pi * hz(m) * 2.01 * x) + .2 * np.sin(2 * np.pi * hz(m + 7) * x)) * np.exp(-x * 2.6) * .07, sc + .55)
# final chord
x = np.arange(int(5.5 * SR)) / SR; s = np.zeros(len(x))
for m in (45, 57, 64, 69, 72, 76): s += np.sin(2 * np.pi * hz(m) * x) * np.exp(-x * .5)
add(s * .05, 44.6)
st = np.stack([L, Rr], 1); fade = np.minimum(1, (DUR - t) / 1.6)[:, None]; st *= fade
st = np.tanh(st * 1.5) / 1.5; st = st / np.max(np.abs(st)) * .8
with wave.open(os.path.join(HERE, 'base.wav'), 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype('<i2').tobytes())
# ---------- part 2: the rip, a chime per card and the finale on top
d = HERE
w = wave.open(os.path.join(d, 'base.wav')); a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64).reshape(-1, 2) / 32768; w.close()
a *= .8
rng = np.random.default_rng(7)
def add(sig, at, pan=0.0, g=1.0):
    i = int(at * SR); n = min(len(sig), len(a) - i)
    if n <= 0: return
    a[i:i+n, 0] += sig[:n] * g * (1 - max(0, pan)); a[i:i+n, 1] += sig[:n] * g * (1 + min(0, pan))
def bell(f, dur=1.6, g=1.0):
    t = np.arange(int(dur * SR)) / SR
    return g * sum(amp * np.sin(2 * np.pi * f * k * t) * np.exp(-t * dec) for k, amp, dec in [(1, 1, 3.2), (2.01, .45, 4.5), (3.02, .22, 6), (4.2, .1, 8)]) * np.minimum(1, t / .004)
def noise(dur, lo=.02, hi=.6, rise=.5):
    n = int(dur * SR); x = rng.standard_normal(n); y = np.zeros(n); z = 0; k = np.linspace(lo, hi, n)
    for i in range(n): z += k[i] * (x[i] - z); y[i] = z
    t = np.linspace(0, 1, n); return y * np.minimum(t / rise, 1) ** 2 * np.minimum((1 - t) / (1 - rise + 1e-6), 1)
SC = [3.5, 9.6, 15.6, 21.4, 27.6, 33.2, 38.8]; NOTES = [523.25, 587.33, 659.25, 783.99, 880.0, 1046.5, 1318.5]
add(noise(.34, .05, .9, .85), 2.3, 0, .5)                               # the rip
add(bell(392, 1.2), 2.6, 0, .16); add(bell(784, 1.2), 2.6, 0, .1)
for i, s in enumerate(SC):
    add(noise(.5, .02, .35, .8), s + .5, (-1) ** i * .3, .22)           # the card turning over
    add(bell(NOTES[i]), s + 1.02, (-1) ** i * .25, .14); add(bell(NOTES[i] * 1.5), s + 1.08, (-1) ** (i + 1) * .25, .07)
for j, f in enumerate([1318.5, 1568, 1976, 2637]): add(bell(f, 1.2), 38.8 + 1.02 + j * .09, (j % 2) * .6 - .3, .08)   # holo rare
for j, f in enumerate([523.25, 659.25, 783.99, 1046.5]): add(bell(f, 2.5), 44.2 + 1.3 + j * .05, (j % 2) * .5 - .25, .09)
a = np.tanh(a * 1.05) / np.tanh(1.05); pk = np.abs(a).max(); a = a / pk * .92 if pk > .92 else a
o = wave.open(os.path.join(d, 'soundtrack.wav'), 'w'); o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR); o.writeframes((a * 32767).astype(np.int16).tobytes()); o.close()
os.remove(os.path.join(d, 'base.wav')); print('soundtrack.wav', len(a) / SR, 's')
