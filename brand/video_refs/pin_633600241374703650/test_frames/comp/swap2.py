import cv2, numpy as np, sys, json
cfg = json.loads(sys.argv[3]); im = cv2.imread(sys.argv[1]); H, W = im.shape[:2]
# --- вырезка правильной подушки (из нижней полосы), без бирки
P = cv2.imread('comp/pillow_roi.png'); PM = cv2.imread('comp/pillow_mask.png', 0); PM[:, 415:] = 0
n_, l_, st_, c_ = cv2.connectedComponentsWithStats(PM); PM = ((l_ == 1 + np.argmax(st_[1:, 4])) * 255).astype(np.uint8)
ys, xs = np.where(PM > 0); P = P[ys.min():ys.max()+1, xs.min():xs.max()+1].astype(np.float32); PM = PM[ys.min():ys.max()+1, xs.min():xs.max()+1]
# --- человек: GrabCut внутри грубого контура
pers = np.zeros((H, W), np.uint8)
for poly in cfg.get('person_polys', []):
    pm = np.zeros((H, W), np.uint8); cv2.fillPoly(pm, [np.array(poly, np.int32)], 1); pers |= pm
if pers.any():
    gc = np.full((H, W), cv2.GC_BGD, np.uint8)
    gc[cv2.dilate(pers, np.ones((41, 41), np.uint8)) > 0] = cv2.GC_PR_BGD
    gc[pers > 0] = cv2.GC_PR_FGD; gc[cv2.erode(pers, np.ones((21, 21), np.uint8)) > 0] = cv2.GC_FGD
    ys_, xs_ = np.where(gc != cv2.GC_BGD); y0, y1, x0, x1 = ys_.min(), ys_.max() + 1, xs_.min(), xs_.max() + 1
    sub = gc[y0:y1, x0:x1].copy(); b = np.zeros((1, 65)); f = np.zeros((1, 65))
    cv2.grabCut(im[y0:y1, x0:x1], sub, None, b, f, 6, cv2.GC_INIT_WITH_MASK)
    pers = np.zeros((H, W), np.uint8); pers[y0:y1, x0:x1] = ((sub == 1) | (sub == 3)).astype(np.uint8)
    pers = cv2.morphologyEx(pers, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
# --- новые подушки
out = im.astype(np.float32).copy(); cover = np.zeros((H, W), np.float32)
for (cx, by, w) in cfg['new']:
    h = int(round(w * P.shape[0] / P.shape[1])); p = cv2.resize(P, (w, h), interpolation=cv2.INTER_AREA)
    m = cv2.GaussianBlur(cv2.resize(PM, (w, h)).astype(np.float32) / 255, (0, 0), 0.8); x0 = int(cx - w / 2); y0 = by - h
    cover[y0:y0+h, x0:x0+w] = np.maximum(cover[y0:y0+h, x0:x0+w], m)
    out[y0:y0+h, x0:x0+w] = out[y0:y0+h, x0:x0+w] * (1 - m[..., None]) + p * m[..., None]
# --- остатки старых подушек вне новых: заливка по соседям
old = np.zeros((H, W), np.uint8)
for (x0, y0, x1, y1) in cfg['old']: old[y0:y1, x0:x1] = 1
old[cfg['sheet_y']:, :] = 0
resid = (old > 0) & (cover < 0.5) & (pers == 0)
resid = cv2.dilate(resid.astype(np.uint8), np.ones((3, 3), np.uint8))
hy = cfg['head_y']; ref = np.median(im[hy - 25:hy - 3, :].astype(np.float32), axis=0)   # цвет изголовья по столбцам
ref = cv2.GaussianBlur(ref[None], (0, 0), sigmaX=6, sigmaY=0.1)[0]
fillimg = np.zeros_like(out)
for y in range(H):
    k = 1 - cfg.get('grad', 0.10) * np.clip((y - hy) / max(1, cfg['sheet_y'] - hy), 0, 1)
    fillimg[y] = ref * k
fillimg += np.random.default_rng(4).normal(0, 1.8, (H, W, 1))
rf = cv2.GaussianBlur(resid.astype(np.float32), (0, 0), 1.2)[..., None]
out = out * (1 - rf) + fillimg * rf
# мягкая тень по контуру подушек на изголовье и простыне
ring = np.clip(cv2.GaussianBlur(cover, (0, 0), 9) - cover, 0, 1) * 0.35
out *= (1 - ring[..., None])
# рука/тело героини поверх
pf = cv2.GaussianBlur(pers.astype(np.float32), (0, 0), 0.9)[..., None]
out = out * (1 - pf) + im.astype(np.float32) * pf
cv2.imwrite(sys.argv[2], np.clip(out, 0, 255).astype(np.uint8)); cv2.imwrite(sys.argv[2].replace('.png', '_person.png'), pers * 255)
