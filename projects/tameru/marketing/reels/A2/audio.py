# Soundtrack for Reel A2: synthesized music bed + sound effects, synced to scene timings.
# Usage: python3 audio.py out.wav [voice.wav]   (voice is mixed on top, music ducks under it)
import numpy as np, wave, sys, json, os
SR = 44100
here = os.path.dirname(os.path.abspath(__file__))
tj = os.path.join(here, 'times.json')
cfg = json.load(open(tj)) if os.path.exists(tj) else {'lines': [0.4, 4.0, 5.8, 11.6, 16.2, 22.8, 25.9], 'dur': 30}
L, DUR = cfg['lines'], cfg['dur']
N = int(SR * DUR); mus = np.zeros(N); fx = np.zeros(N)

def env(n, a=.005, r=.2):
    e = np.ones(n); ai, ri = int(a * SR), int(r * SR)
    if ai: e[:ai] = np.linspace(0, 1, ai)
    if ri: e[-ri:] *= np.linspace(1, 0, ri) ** 2
    return e
def add(buf, sig, at):
    i = int(at * SR)
    if i >= N: return
    j = min(N, i + len(sig)); buf[i:j] += sig[: j - i]
def tone(f, d, vol=.2, a=.005, r=None, harm=(1, .3, .1)):
    n = int(d * SR); tt = np.arange(n) / SR
    s = sum(h * np.sin(2 * np.pi * f * (k + 1) * tt) for k, h in enumerate(harm))
    return vol * s * env(n, a, r if r is not None else d * .9) * np.exp(-tt * 3)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)

beat = 60 / 96; bar = 4 * beat
chords = [[60, 64, 67, 71], [57, 60, 64, 67], [53, 57, 60, 64], [55, 59, 62, 65]]
k, tm = 0, 0.0
while tm < DUR:
    ch = chords[k % 4]; n = int(bar * SR); tt = np.arange(n) / SR
    pad = sum(np.sin(2 * np.pi * hz(m) * tt) + .4 * np.sin(2 * np.pi * hz(m) * 1.003 * tt) for m in ch)
    add(mus, .018 * pad * env(n, .4, .5), tm)
    add(mus, tone(hz(ch[0] - 24), bar, .09, .02, .6, (1, .2)), tm)
    for i in range(8):
        add(mus, tone(hz(ch[[0, 1, 2, 3, 2, 1, 2, 3][i]] + 12), beat * .9, .035, .003, .3, (1, .25, .05)), tm + i * beat / 2)
    tm += bar; k += 1
mus[-int(1.5 * SR):] *= np.linspace(1, 0, int(1.5 * SR))

np.random.seed(7)
def whoosh(d=.35, vol=.06):
    n = int(d * SR); x = np.convolve(np.random.randn(n), np.ones(30) / 30, 'same')
    return vol * x * np.sin(np.linspace(0, np.pi, n)) ** 2
def pop(f=520, vol=.22):
    n = int(.12 * SR); tt = np.arange(n) / SR
    return vol * np.sin(2 * np.pi * np.cumsum(f * (1 + 2 * np.exp(-tt * 60))) / SR) * np.exp(-tt * 35)
def blip(f1, f2, vol=.14):
    return np.concatenate([tone(f1, .09, vol, .002, .05, (1, .2)), tone(f2, .18, vol, .002, .12, (1, .2))])

for x in L[1:6]: add(fx, whoosh(), x - .2)
add(fx, pop(300, .22), .05)
for i in range(3): add(fx, pop(420 + i * 60, .15), .5 + i * .2)
for i in range(9): add(fx, pop(260 - i * 10, .08), L[0] + 1.9 + (i % 3) * .12 + .9)       # coins dropping away
for i, m in enumerate([67, 72, 76, 79]): add(fx, tone(hz(m), .8, .09, .003, .6), L[1] + i * .08)  # meet Qaz
span = L[3] - L[2]
for kk in range(6): add(fx, blip(hz(79), hz(84)) if kk % 2 == 0 else blip(hz(76), hz(83)), L[2] + .5 + kk * (span - 1) / 6)
for x in np.arange(L[3] + .5, L[3] + 1.6, .07): add(fx, tone(2200, .02, .02, .001, .015, (1,)), x)
for i in range(3): add(fx, pop(500 + i * 60, .12), L[3] + 1.4 + i * .5)
for i in range(3):
    for j, m in enumerate([72, 76, 79]): add(fx, tone(hz(m + i * 2), .5, .07, .003, .4), L[4] + 1.6 + i * .5 + j * .06)
for i, m in enumerate([67, 72, 76, 79, 84]): add(fx, tone(hz(m), 1.2, .08, .003, 1.0), L[5] + i * .09)
add(fx, pop(500, .16), L[6])

out = mus + fx
if len(sys.argv) > 2:
    with wave.open(sys.argv[2]) as w:
        sr = w.getframerate(); ch = w.getnchannels()
        v = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float) / 32768
    v = v.reshape(-1, ch).mean(1)
    if sr != SR: v = np.interp(np.arange(int(len(v) * SR / sr)) / SR, np.arange(len(v)) / sr, v)
    voice = np.zeros(N); voice[: min(N, len(v))] = v[:N]
    e = np.convolve(np.abs(voice), np.ones(int(.25 * SR)) / int(.25 * SR), 'same')
    duck = 1 - .6 * np.clip(e / (e.max() * .25 + 1e-9), 0, 1)
    out = mus * duck * 1.0 + fx * .7 + voice * (1.2 / (np.abs(voice).max() + 1e-9)) * .55
out = out / max(1e-9, np.max(np.abs(out))) * .9
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.stack([out, out], 1) * 32767).astype(np.int16).tobytes())
