import cv2, numpy as np, sys, json
P = cv2.imread('comp/pillow_roi.png').astype(np.float32); PM = cv2.imread('comp/pillow_mask.png', 0)
Pl = cv2.cvtColor(P.astype(np.uint8), cv2.COLOR_BGR2GRAY)
PM[(Pl < 90)] = 0
PM = cv2.erode(PM, np.ones((5, 5), np.uint8)); PM = ((cv2.GaussianBlur(PM, (0, 0), 2.5) > 127) * 255).astype(np.uint8)
n_, l_, st_, c_ = cv2.connectedComponentsWithStats(PM); PM = ((l_ == 1 + np.argmax(st_[1:, 4])) * 255).astype(np.uint8)
ys, xs = np.where(PM > 0); P = P[ys.min():ys.max()+1, xs.min():xs.max()+1]; PM = PM[ys.min():ys.max()+1, xs.min():xs.max()+1]
def person_mask(im, box):
    x0, y0, x1, y1 = box; r = im[y0:y1, x0:x1].astype(np.int32)
    B, G, R = r[..., 0], r[..., 1], r[..., 2]; luma = 0.3 * R + 0.59 * G + 0.11 * B
    m = ((B < G - 6) | ((R - G > 55) & (luma < 150)) | (luma < 70)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    n, l, st, c = cv2.connectedComponentsWithStats(m); keep = np.zeros_like(m)
    for i in range(1, n):
        if st[i, 4] > 1500: keep[l == i] = 1
    cnts, _ = cv2.findContours(keep, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); f = np.zeros_like(keep); cv2.drawContours(f, cnts, -1, 1, -1)
    out = np.zeros(im.shape[:2], np.uint8); out[y0:y1, x0:x1] = f; return out
def run(src, dst, cfg):
    im = cv2.imread(src); H, W = im.shape[:2]
    pers = person_mask(im, cfg['person']) if cfg.get('person') else np.zeros((H, W), np.uint8)
    rm = np.zeros((H, W), np.uint8)
    for (x0, y0, x1, y1) in cfg['old']: rm[y0:y1, min(x0,x1):max(x0,x1)] = 1
    rm[cfg['sheet_y']:, :] = 0; rm[pers > 0] = 0
    bg = im.astype(np.float32).copy(); hy = cfg['head_y']
    ref = np.median(im[hy - 30:hy, :].astype(np.float32), axis=0)
    yy = np.arange(H, dtype=np.float32)
    for y in range(hy, cfg['sheet_y']):
        k = 1 - 0.12 * (y - hy) / max(1, cfg['sheet_y'] - hy)
        row = rm[y] > 0; bg[y, row] = ref[row] * k
    bg = bg * (1 - cv2.GaussianBlur(rm.astype(np.float32), (0, 0), 1.5)[..., None]) + cv2.GaussianBlur(bg, (0, 0), 1.5) * cv2.GaussianBlur(rm.astype(np.float32), (0, 0), 1.5)[..., None]
    # нижняя часть старых подушек ниже линии матраса: заменяем простынёй, взятой из строки чуть ниже
    out = bg.copy(); cover = np.zeros((H, W), np.float32)
    for (cx, by, w, flip) in cfg['new']:
        h = int(round(w * P.shape[0] / P.shape[1])); p = cv2.resize(P, (w, h), interpolation=cv2.INTER_AREA); m = cv2.resize(PM, (w, h)).astype(np.float32) / 255
        if flip: p = p[:, ::-1]; m = m[:, ::-1]
        m = cv2.GaussianBlur(m, (0, 0), 0.9); x0 = int(cx - w / 2); y0 = by - h
        # тень от подушки на изголовье/простыне
        sh = np.zeros((H, W), np.float32); sh[y0:y0+h, x0:x0+w] = m; sh = cv2.GaussianBlur(np.roll(sh, 6, 0), (0, 0), 10) * 0.22
        out *= (1 - sh[..., None])
        reg = out[y0:y0+h, x0:x0+w]; out[y0:y0+h, x0:x0+w] = reg * (1 - m[..., None]) + p * m[..., None]
        cover[y0:y0+h, x0:x0+w] = np.maximum(cover[y0:y0+h, x0:x0+w], m)
    pf = cv2.GaussianBlur(pers.astype(np.float32), (0, 0), 0.8)[..., None]
    out = out * (1 - pf) + im.astype(np.float32) * pf
    out += np.random.default_rng(1).normal(0, 1.6, (H, W, 1)) * cover[..., None]
    cv2.imwrite(dst, np.clip(out, 0, 255).astype(np.uint8))
    cv2.imwrite(dst.replace('.png', '_person.png'), pers * 255)
cfg = json.loads(sys.argv[3]); run(sys.argv[1], sys.argv[2], cfg)
