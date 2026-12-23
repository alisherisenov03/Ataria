"""Machine photo -> the site's set. python comp.py <id> ...   masks m/, plates p/, sources src/, result c/"""
import sys, glob, numpy as np, cv2, json
from scipy.ndimage import gaussian_filter as gf
W, H = 960, 1200; SC = 1.0
C = json.load(open('conf.json'))
lin = lambda x: np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)
srg = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.clip(x, 0, None) ** (1 / 2.4) - .055)
rd = lambda p: cv2.imread(p)[:, :, ::-1].astype(np.float64) / 255
def run(n):
    global W, H
    c = C[n]; W, H = c.get('size', [960, 1200]); sn = c.get('src', n); a = rd(glob.glob(f'src/{sn}.*')[0]); h0, w0 = a.shape[:2]
    # frame inside the source: x, y, w (fractions of the width / height), 4:5
    fx, fy, fw = c.get('frame', [0, 0, 1]); sw = fw * w0; sh = sw * H / W; M = np.array([[W / sw, 0, -fx * w0 * W / sw], [0, H / sh, -fy * h0 * H / sh]])
    if 'move' in c: M[0, 2] += c['move'][0] * W; M[1, 2] += c['move'][1] * H
    warp = lambda im, bv: cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_AREA if W / sw < 1 else cv2.INTER_CUBIC, borderMode=bv)
    k = max(.6, .5 * sw / W); ab = np.stack([gf(a[..., i], k * .55) for i in range(3)], 2) if sw / W > 1.2 else a
    I = warp(ab, cv2.BORDER_REPLICATE).clip(0, 1); m = np.zeros((h0, w0))
    for p in c.get('masks', [sn]): m = np.maximum(m, cv2.imread(f'm/{p}.png', 0) / 255.)
    for poly in c.get('poly', []): q = np.zeros((h0, w0), np.uint8); cv2.fillPoly(q, [np.int32([[x * w0, y * h0] for x, y in poly])], 255, cv2.LINE_AA); m = np.maximum(m, q / 255.)
    for poly in c.get('cut', []): q = np.zeros((h0, w0), np.uint8); cv2.fillPoly(q, [np.int32([[x * w0, y * h0] for x, y in poly])], 255, cv2.LINE_AA); m = m * (1 - q / 255.)
    m = warp(gf(m, k * .6), cv2.BORDER_REPLICATE if c.get('bleed') else cv2.BORDER_CONSTANT).clip(0, 1)
    # exact edge and clean edge colours
    import hashlib, os; key = hashlib.md5((json.dumps([c.get(z) for z in ('src', 'frame', 'move', 'masks', 'poly', 'cut', 'band', 'unsure', 'cf', 'bleed')]) + n).encode()).hexdigest()[:8]; f = f'c/{n}-{key}.npz'
    hard = (m > .5).astype(np.uint8)
    if os.path.exists(f): z = np.load(f); al, F = z['al'].astype(float), z['F'].astype(float)
    else:
        from pymatting import estimate_alpha_cf, estimate_foreground_ml
        e = c.get('band', 3); hard = (m > .5).astype(np.uint8); K = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * e + 1, 2 * e + 1)); fg = cv2.erode(hard, K); bg = 1 - cv2.dilate(hard, K); tri = np.where(fg, 1., np.where(bg, 0., .5))
        for x0, y0, x1, y1 in c.get('unsure', []):   # thin things and glass: let the matting decide
            s = (slice(int(y0 * H), int(y1 * H)), slice(int(x0 * W), int(x1 * W))); q = tri[s]; q[(q == 1)] = .5; tri[s] = q
        al = estimate_alpha_cf(I, tri, laplacian_kwargs={'epsilon': 1e-5}) if c.get('cf', 1) else m; al = np.clip((al - .04) / .92, 0, 1); F = estimate_foreground_ml(I, al)
        np.savez_compressed(f, al=al.astype(np.float32), F=F.astype(np.float32))
    P = lin(cv2.resize(rd(f"p/{c.get('plate', n)}.png"), (W, H), interpolation=cv2.INTER_CUBIC).clip(0, 1)); J = lin(F.clip(0, 1)); S0 = lin(I)
    if 'pframe' in c:
        q = rd(f"p/{c.get('plate', n)}.png"); hq, wq = q.shape[:2]; X, Y, Q = [int(z) for z in (c['pframe'][0] * wq, c['pframe'][1] * hq, c['pframe'][2] * wq)]; q = cv2.resize(q[Y:Y + int(Q * H / W), X:X + Q], (W, H), interpolation=cv2.INTER_CUBIC); b = c.get('pblur', 0); q = np.stack([gf(q[..., i], b) for i in range(3)], 2) if b else q; P = lin(q.clip(0, 1))
    if 'pflat' in c: P = P * (1 - c['pflat']) + np.stack([gf(P[..., i], 60, mode='nearest') for i in range(3)], 2) * c['pflat']
    # plate look: a little greyer and deeper, like on the dish photos
    g = P.mean(2, keepdims=True); P = (g + (P - g) * c.get('psat', .78)) * c.get('pev', .86)
    # real shadows of the photo: brightness of the paper against its own soft average
    L = S0.mean(2); out = cv2.dilate(hard, np.ones((9, 9))) == 0; sig = c.get('sig', 90); wgt = out.astype(float); base = np.exp(gf(np.log(L + 1e-4) * wgt, sig) / (gf(wgt, sig) + 1e-4)); hi = gf(np.where(out, L / base, 1.), 1.2)
    Sh = np.clip(hi / c.get('white', 1.02), 0, 1) ** c.get('sh', 1.1); yy = np.arange(H)[:, None] / H; gr = np.clip((yy - c['gy'] + .10) / .08, 0, 1); Sh = 1 - (1 - Sh) * gr; Sh = np.where(out, Sh, np.nan)
    v = np.isfinite(Sh).astype(float); Sh = np.where(v > 0, np.nan_to_num(Sh), 0); fill = gf(Sh, 6) / (gf(v, 6) + 1e-3); Sh = np.where(v > 0, Sh, np.clip(fill, 0, 1)); Sh = np.minimum(Sh, gf(cv2.erode(Sh, np.ones((13, 13))), 3) * np.clip(gf(1 - hard.astype(float), 7) * 2, 0, 1) + (1 - np.clip(gf(1 - hard.astype(float), 7) * 2, 0, 1)) * .3 + 0)
    # contact + cast shadow made from the outline: light comes from the upper left, soft
    low = al * np.clip((yy - c['gy'] + .02) / .05, 0, 1); ct = np.zeros((H, W))
    for dx, dy, s, q in c.get('cast', [[0, 3, 2.5, .9], [2, 7, 6, .7], [8, 9, 15, .5], [36, 14, 36, .42]]): k2 = c.get('scale', 1); ct = 1 - (1 - ct) * (1 - q * np.clip(gf(cv2.warpAffine(low, np.float64([[1, 0, dx * k2], [0, 1, dy * k2]]), (W, H)), s * k2) * 1.15, 0, 1))
    ct = ct * np.clip((yy - c['gy'] + .06) / .06, 0, 1); T = P * (Sh * (1 - ct * c.get('ct', .85)))[..., None]
    # machine: same warm light, a bit deeper; blue of the digits stays
    ev, warm = c.get('ev', .86), np.array(c.get('warm', [1.075, 1.0, .885])); blue = np.clip((J[..., 2] - J[..., 0] * 1.5) * 6, 0, 1)[..., None]
    lm = (J @ np.array([.25, .65, .1]))[..., None]; J = lm + (J - lm) * (c.get('sat', 1) * (1 - blue) + blue)
    G = J * ev; G = G * (warm * (1 - blue) + blue * np.array([1, 1, 1.05])); G = G ** c.get('gam', 1.07)
    lx = np.linspace(1.12, .86, W)[None, :, None] * np.linspace(1.08, .90, H)[:, None, None]; G = G * lx
    # table bounce at the bottom, wall colour wrapped round the edge
    G = G * (1 + np.array([.09, .035, -.02]) * np.clip((yy - .6) / .3, 0, 1)[..., None]); rim = np.clip(gf(1 - al, 5) * al, 0, 1)[..., None]; G = G * (1 - .22 * rim) + np.stack([gf(T[..., i], 14) for i in range(3)], 2) * .22 * rim
    O = G * al[..., None] + T * (1 - al[..., None])
    for x0, y0, x1, y1, q in c.get('glass', []):   # clear parts: see the wall through them
        s = (slice(int(y0 * H), int(y1 * H)), slice(int(x0 * W), int(x1 * W))); bgc = np.array(c.get('paper', [.62, .58, .54])); tr = np.clip(S0[s] / bgc, 0, 1.6); ma = cv2.GaussianBlur((np.ones(O[s].shape[:2]) * (al[s] > .02)).astype(np.float64), (0, 0), 3)[..., None] * q * np.clip(al[s][..., None] * 1.5, 0, 1); trg = tr.mean(2, keepdims=True); O[s] = O[s] * (1 - ma) + (P[s] * (trg * .75 + tr * .25) * 1.12 + np.clip(trg - 1.02, 0, 1) * .5) * ma
    for *pts, q in c.get('gpoly', []):   # the same, free outline
        ma = np.zeros((H * 2, W * 2), np.uint8); cv2.fillPoly(ma, [np.int32([[x * W * 2, y * H * 2] for x, y in pts])], 255); ma = gf(cv2.resize(ma, (W, H), interpolation=cv2.INTER_AREA) / 255., 1.6)[..., None] * q * np.clip(al[..., None] * 1.5, 0, 1)
        tr = np.clip(S0 / np.array(c.get('paper', [.62, .58, .54])), 0, 1.6); trg = tr.mean(2, keepdims=True); O = O * (1 - ma) + (P * (trg * .75 + tr * .25) * 1.12 + np.clip(trg - 1.02, 0, 1) * .5) * ma
    vg = 1 - .24 * np.clip(np.hypot((np.arange(W)[None] / W - .5) / .75, (yy - .5) / .72) - .45, 0, 1) ** 1.4; O = O * vg[..., None]
    o = srg(np.clip(O, 0, 1)); o = o + (np.random.default_rng(3).normal(0, 1, (H, W, 1)) * .0055); cv2.imwrite(f'c/{n}.png', (o.clip(0, 1) * 255 + .5).astype(np.uint8)[:, :, ::-1]); print(n, flush=True)
for n in sys.argv[1:]: run(n)
