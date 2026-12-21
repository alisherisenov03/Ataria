# Synthesizes the soundtrack for Reel A (music bed + sound effects). No samples used.
import numpy as np, wave, sys
SR = 44100; DUR = 25.0
N = int(SR * DUR); out = np.zeros(N)
t_all = np.arange(N) / SR

def env(n, a=0.005, r=0.2):
    e = np.ones(n); ai = int(a * SR); ri = int(r * SR)
    if ai: e[:ai] = np.linspace(0, 1, ai)
    if ri: e[-ri:] *= np.linspace(1, 0, ri) ** 2
    return e

def add(sig, at):
    i = int(at * SR); j = min(N, i + len(sig)); out[i:j] += sig[: j - i]

def tone(f, d, vol=.2, a=.005, r=None, harm=(1, .3, .1)):
    n = int(d * SR); tt = np.arange(n) / SR
    s = sum(h * np.sin(2 * np.pi * f * (k + 1) * tt) for k, h in enumerate(harm))
    return vol * s * env(n, a, r if r is not None else d * .9) * np.exp(-tt * 3)

def hz(m): return 440 * 2 ** ((m - 69) / 12)

# music bed: soft pad + pluck arpeggio, 96 bpm, chords C - Am - F - G (2 bars each loop)
bpm = 96; beat = 60 / bpm
chords = [[60, 64, 67, 71], [57, 60, 64, 67], [53, 57, 60, 64], [55, 59, 62, 65]]
bar = 4 * beat
k = 0; tm = 0.0
while tm < DUR:
    ch = chords[k % 4]
    n = int(bar * SR); tt = np.arange(n) / SR
    pad = sum(np.sin(2 * np.pi * hz(m) * tt) + .4 * np.sin(2 * np.pi * hz(m) * 1.003 * tt) for m in ch)
    add(0.018 * pad * env(n, .4, .5), tm)
    add(tone(hz(ch[0] - 24), bar, .09, .02, .6, (1, .2)), tm)
    for i in range(8):
        m = ch[[0, 1, 2, 3, 2, 1, 2, 3][i]] + 12
        add(tone(hz(m), beat * .9, .035, .003, .3, (1, .25, .05)), tm + i * beat / 2)
    tm += bar; k += 1
# fade music: duck a bit, fade out last 1.5s
fade = np.ones(N); fade[-int(1.5 * SR):] = np.linspace(1, 0, int(1.5 * SR))
out *= fade

def noise_whoosh(d=.35, vol=.06):
    n = int(d * SR); x = np.random.randn(n)
    x = np.convolve(x, np.ones(30) / 30, 'same')
    return vol * x * np.sin(np.linspace(0, np.pi, n)) ** 2

def pop(f=520, vol=.22):
    n = int(.12 * SR); tt = np.arange(n) / SR
    fr = f * (1 + 2 * np.exp(-tt * 60))
    return vol * np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-tt * 35)

def blip(f1, f2, vol=.16):
    return np.concatenate([tone(f1, .09, vol, .002, .05, (1, .2)), tone(f2, .18, vol, .002, .12, (1, .2))])

np.random.seed(7)
for at in [2.7, 6.4, 11.6, 16.2, 19.9]: add(noise_whoosh(), at - .2)          # scene changes
add(pop(300, .25), .15); add(pop(420, .2), .8)                                 # hook
for i in range(5): add(pop(380 - i * 25, .2), 3.2 + i * .42)                   # notifications pile up
add(blip(hz(79), hz(84)), 7.0)                                                 # voice message sent
add(blip(hz(76), hz(83)), 9.5); add(blip(hz(76), hz(83)), 10.2)               # Qaz replies
for x in np.arange(12.3, 13.8, .075): add(tone(2200, .02, .025, .001, .015, (1,)), x)  # counter ticks
for i, m in enumerate([72, 76, 79, 84]): add(tone(hz(m), .6, .1, .003, .5), 13.85 + i * .07)  # success chime
for i in range(7): add(pop(600 + i * 40, .1), 16.6 + i * .3)                    # chips
for i, m in enumerate([67, 72, 76, 79, 84]): add(tone(hz(m), 1.2, .09, .003, 1.0), 20.0 + i * .09)  # CTA sparkle
add(pop(500, .18), 21.4)

out = out / max(1e-9, np.max(np.abs(out))) * 0.85
pcm = (np.stack([out, out], 1) * 32767).astype(np.int16)
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
