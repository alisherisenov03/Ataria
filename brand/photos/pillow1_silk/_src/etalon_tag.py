"""Поставить на подушку бирку ровно как на утверждённом эталоне (brand/ETALON), вместо бирки ИИ.
python3 etalon_tag.py in out cx,cy,scale,rot   cx,cy — центр бирки ИИ; scale — ширина подушки в кадре / ширина на эталоне;
rot — поворот в градусах (+ = против часовой)."""
import sys, cv2, numpy as np
src, dst, spec = sys.argv[1], sys.argv[2], sys.argv[3]
cx, cy, sc, rot = [float(v) for v in spec.split(',')]
E = '/home/user/Ataria/brand/ETALON/'
raw = cv2.imread(E + 'silk_butterfly_ETALON_raw.png'); lab_img = cv2.imread(E + 'silk_butterfly_ETALON.png')
def tagmask(img, x, y, r=90):
    x0, y0 = int(x - r), int(y - r); g = cv2.cvtColor(img[y0:y0 + 2 * r, x0:x0 + 2 * r], cv2.COLOR_BGR2GRAY)
    t, _ = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    d = cv2.morphologyEx((g < min(t, 110)).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    n, l, st, cen = cv2.connectedComponentsWithStats(d)
    k = 1 + int(np.argmin([np.hypot(*(cen[i] - [x - x0, y - y0])) - st[i, 4] * 0.01 for i in range(1, n)]))
    cnts, _ = cv2.findContours((l == k).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    m = np.zeros(img.shape[:2], np.uint8); cv2.drawContours(m, [c + [x0, y0] for c in cnts], -1, 255, -1); return m
# 1) эталонная бирка (с логотипом), вырезка по маске
em = tagmask(raw, 461, 1702)
ys, xs = np.where(em > 0); x0, x1, y0, y1 = xs.min() - 6, xs.max() + 7, ys.min() - 6, ys.max() + 7
patch = lab_img[y0:y1, x0:x1].astype(np.float32); pm = cv2.GaussianBlur(em[y0:y1, x0:x1].astype(np.float32) / 255, (0, 0), 0.8)
pc = np.array([(xs.mean() - x0), (ys.mean() - y0)])
# 2) убрать бирку ИИ
im = cv2.imread(src); H, W = im.shape[:2]
am0 = tagmask(im, cx, cy)
ay, ax = np.where(am0 > 0); acx, acy = ax.mean(), ay.mean()
# 3) масштаб + поворот + перенос в центр старой бирки
M = cv2.getRotationMatrix2D(tuple(pc), rot, sc); M[:, 2] += [acx - pc[0], acy - pc[1]]
P = cv2.warpAffine(patch, M, (W, H), flags=cv2.INTER_AREA); Pm = cv2.warpAffine(pm, M, (W, H))
# убрать только ту часть старой бирки, которую новая не закрывает (чтобы не размазать край подушки)
rest = cv2.dilate(am0, np.ones((7, 7), np.uint8))
im = cv2.inpaint(im, rest, 3, cv2.INPAINT_NS)
P = cv2.GaussianBlur(P, (0, 0), max(0.3, 0.9 - 0.4 * sc))
# тень на ткани под биркой
sh = cv2.GaussianBlur(cv2.warpAffine(Pm, np.float32([[1, 0, 2], [0, 1, 3]]), (W, H)), (0, 0), 3) * 0.30
out = im.astype(np.float32) * (1 - sh[..., None]); out = out * (1 - Pm[..., None]) + P * Pm[..., None]
cv2.imwrite(dst, np.clip(out, 0, 255).astype(np.uint8))
