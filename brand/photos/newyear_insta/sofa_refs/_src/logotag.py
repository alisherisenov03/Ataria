"""Заменить бирку ИИ на тканую бирку с настоящим логотипом ATARIA (крылья + надпись).
python3 logotag.py in out cx,cy,scale[,angle,w,h]
cx,cy — центр бирки ИИ; scale — во сколько раз крупнее; если бирки нет — задать angle,w,h вручную."""
import sys, cv2, numpy as np
src, dst, spec = sys.argv[1], sys.argv[2], sys.argv[3]
v = [float(x) for x in spec.split(',')]
im = cv2.imread(src); H, W = im.shape[:2]
cx, cy, sc = int(v[0]), int(v[1]), v[2]
if len(v) > 3:
    ang, w, h = v[3], v[4], v[5]; ccx, ccy = cx, cy
else:
    r = 90; x0, y0 = cx - r, cy - r
    g = cv2.cvtColor(im[y0:cy + r, x0:cx + r], cv2.COLOR_BGR2GRAY)
    m = (g < 70).astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lab, st, cen = cv2.connectedComponentsWithStats(m)
    k = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    pts = np.column_stack(np.where(lab == k))[:, ::-1].astype(np.float32)
    (ccx, ccy), (w, h), ang = cv2.minAreaRect(pts)
    if w < h: w, h, ang = h, w, ang + 90
    if ang > 45: ang -= 180
    if ang < -45: ang += 180
    ccx += x0; ccy += y0
    print('found tag', round(ccx), round(ccy), round(w), round(h), round(ang, 1))
# новая бирка: крупнее, верхний край остаётся у шва
W2, H2 = w * sc, h * sc
a = np.deg2rad(ang); ux = np.array([np.cos(a), np.sin(a)]); uy = np.array([-np.sin(a), np.cos(a)])
top_c = np.array([ccx, ccy]) - uy * h / 2           # середина верхнего края (у шва)
c = top_c + uy * H2 / 2
quad = np.float32([c - ux * W2 / 2 - uy * H2 / 2, c + ux * W2 / 2 - uy * H2 / 2,
                   c + ux * W2 / 2 + uy * H2 / 2, c - ux * W2 / 2 + uy * H2 / 2])
# рисуем бирку в высоком разрешении
TW, TH = 800, int(800 * H2 / W2)
logo = cv2.imread('/home/user/Ataria/brand/ataria_logo_reference.jpg', cv2.IMREAD_GRAYSCALE)
ys, xs = np.where(logo > 128); logo = logo[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
lw = int(TW * 0.66); lh = int(lw * logo.shape[0] / logo.shape[1])
if lh > TH * 0.72: lh = int(TH * 0.72); lw = int(lh * logo.shape[1] / logo.shape[0])
L = np.zeros((TH, TW), np.float32)
oy, ox = (TH - lh) // 2, (TW - lw) // 2
L[oy:oy + lh, ox:ox + lw] = cv2.resize(logo, (lw, lh), interpolation=cv2.INTER_AREA) / 255.
rng = np.random.default_rng(3)
weave = (np.sin(np.arange(TW) * 0.9)[None, :] * np.sin(np.arange(TH) * 0.9)[:, None]) * 3 + rng.normal(0, 3, (TH, TW))
base = np.array([24, 22, 22], np.float32); ink = np.array([196, 198, 202], np.float32)
T = base * (1 - L[..., None]) + ink * L[..., None] + weave[..., None]
T *= np.linspace(1.08, 0.86, TH)[:, None, None]          # низ бирки чуть в тени
# подогнать свет под место
pad = cv2.cvtColor(im[int(c[1]) - 60:int(c[1]) + 60, int(c[0]) - 80:int(c[0]) + 80], cv2.COLOR_BGR2GRAY).mean()
T *= float(np.clip(pad / 170., 0.6, 1.1))
Mk = np.ones((TH, TW), np.float32)
M = cv2.getPerspectiveTransform(np.float32([[0, 0], [TW, 0], [TW, TH], [0, TH]]), quad)
Tw = cv2.warpPerspective(np.clip(T, 0, 255).astype(np.float32), M, (W, H), flags=cv2.INTER_AREA)
Mw = cv2.warpPerspective(Mk, M, (W, H), flags=cv2.INTER_LINEAR)
Mw = cv2.GaussianBlur(Mw, (0, 0), 0.7); Tw = cv2.GaussianBlur(Tw, (0, 0), 0.6)
# тень под биркой
sh = cv2.GaussianBlur(cv2.warpAffine(Mw, np.float32([[1, 0, 2], [0, 1, 4]]), (W, H)), (0, 0), 4) * 0.35
out = im.astype(np.float32) * (1 - sh[..., None])
out = out * (1 - Mw[..., None]) + Tw * Mw[..., None]
# лёгкое зерно как у кадра
out += (rng.normal(0, 2.2, (H, W, 1)) * Mw[..., None])
cv2.imwrite(dst, np.clip(out, 0, 255).astype(np.uint8))
