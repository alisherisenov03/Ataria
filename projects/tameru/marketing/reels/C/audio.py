# Soundtrack for Reel C: synthesized music bed + sound effects, synced to scene timings.
# Usage: python3 audio.py full|short out.wav   (voice_el.mp3 is cut by the 'voice' list: [src_from, src_to, at])
import numpy as np, wave, sys, json, os, subprocess
SR = 44100
here = os.path.dirname(os.path.abspath(__file__))
cfg = json.load(open(os.path.join(here, sys.argv[1] + '.json'))); DUR = cfg['dur']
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

S = cfg['scenes']; C = cfg['chat']; first = min(a for a, b in S.values())
for a, b in S.values():
    if a > first: add(fx, whoosh(), a - .2)
for i, m in enumerate([67, 63, 60]): add(fx, tone(hz(m), .5, .06, .003, .4), cfg['t1b'] + i * .12)
for j, m in enumerate([72, 76, 79]): add(fx, tone(hz(m), .6, .07, .003, .5), S['s2'][0] + .35 + j * .07)
for i, at in enumerate(C): add(fx, pop(420, .16) if i % 2 == 0 else blip(hz(79), hz(84), .1), at)
if 's4' in S:
    for k in range(3): add(fx, pop(480 + k * 90, .14), S['s4'][0] + 1.1 + k * .5)
if 's5' in S:
    for d in (.5, 1.8): add(fx, blip(hz(79), hz(86), .13), S['s5'][0] + d)
if 's6' in S:
    for j, m in enumerate([72, 76, 79, 84]): add(fx, tone(hz(m), .8, .08, .003, .6), S['s6'][0] + 2.4 + j * .08)
for i, at in enumerate(cfg['tr']): add(fx, pop(460 + i * 80, .16), at)
for i, m in enumerate([67, 72, 76, 79, 84]): add(fx, tone(hz(m), 1.2, .08, .003, 1.0), S['s8'][0] + i * .09)
add(fx, pop(500, .16), cfg['btn'])

raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(here, 'voice_el.mp3'), '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
v = np.frombuffer(raw, np.int16).astype(float) / 32768
voice = np.zeros(N)
for a, b, at in cfg['voice']:
    p = v[int(a * SR):int(b * SR)].copy(); k = int(.012 * SR); p[:k] *= np.linspace(0, 1, k); p[-k:] *= np.linspace(1, 0, k); add(voice, p, at)
w_ = int(.25 * SR); cs = np.cumsum(np.concatenate([np.zeros(w_ // 2 + 1), np.abs(voice), np.zeros(w_)])); e = (cs[w_:w_ + N] - cs[:N]) / w_  # moving average
duck = 1 - .6 * np.clip(e / (e.max() * .25 + 1e-9), 0, 1)
out = mus * duck + fx * .7 + voice / (np.abs(voice).max() + 1e-9) * .66
out = out / np.max(np.abs(out)) * .9
with wave.open(sys.argv[2], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.stack([out, out], 1) * 32767).astype(np.int16).tobytes())
