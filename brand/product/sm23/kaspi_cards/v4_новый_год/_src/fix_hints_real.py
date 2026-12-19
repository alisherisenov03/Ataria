"""Подсказки скоростей на кадрах 1, 5, 6, 8: печать с реального фото панели (08_speed_guide_display.jpg),
сжатие и наклон — по плашкам на корпусе в каждом кадре; фактура под стёртым — клон соседнего участка."""
import numpy as np, cv2
from PIL import Image
S = '/tmp/claude-0/-home-user-Ataria/35acc8e7-3670-50d9-bc8d-f2f812161a25/scratchpad/'
r = np.array(Image.open('/home/user/Ataria/brand/product/sm23/refs/08_speed_guide_display.jpg').convert('L')).astype(np.float32)
R0 = r[365:935, 330:855]; rb = cv2.medianBlur(R0.astype(np.uint8), 31).astype(np.float32)
P = np.clip((R0 - rb - 18) / 70, 0, 1); ys, xs = np.nonzero(P > .1); P = P[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; h0, w0 = P.shape
# кадр: (исходник, зона стирания, левый-верх блока, ширина, высота, наклон, сдвиг клона по x, размытие, яркость)
CFG = {1: ('v1.png', (1662, 856, 1760, 984), (1670, 862), 80, 114, 0.0, -100, .5, .97),
       5: ('v5.png', (1818, 1000, 1886, 1120), (1829.5, 1009), 50, 104, -0.086, -75, .6, .95),
       6: ('v6.png', (1782, 404, 1860, 550), (1795, 417), 58, 126, -0.13, -80, .6, .95),
       8: ('v8.png', (1728, 808, 1808, 950), (1731.5, 826), 73, 119, -0.172, -85, .55, .95)}
for k, (src, (x0, y0, x1, y1), TL, W, H, sl, dx, blur, br) in CFG.items():
    a = np.array(Image.open(S + src).convert('RGB')).astype(np.float32); rng = np.random.default_rng(k)
    roi = a[y0:y1, x0:x1].mean(2); bg = cv2.medianBlur(roi.astype(np.uint8), 21).astype(np.float32)
    g = ((roi - bg) > 10).astype(np.uint8); m = cv2.dilate(g, np.ones((5, 5), np.uint8))
    col = np.percentile(a[y0:y1, x0:x1][g > 0], 97, axis=0)
    full = np.zeros(a.shape[:2], np.uint8); full[y0:y1, x0:x1] = m * 255
    b = cv2.cvtColor(cv2.inpaint(cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_RGB2BGR), full, 6, cv2.INPAINT_TELEA), cv2.COLOR_BGR2RGB).astype(np.float32)
    pat = a[y0:y1, x0 + dx:x1 + dx]; det = pat - cv2.GaussianBlur(pat, (0, 0), 2)
    low = cv2.GaussianBlur(b, (0, 0), 2)[y0:y1, x0:x1]; mm = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1)[..., None]
    b[y0:y1, x0:x1] = b[y0:y1, x0:x1] * (1 - mm) + (low + det) * mm
    M = np.float32([[W / w0, 0, TL[0]], [sl * W / w0, H / h0, TL[1]]])
    al = cv2.warpAffine(cv2.GaussianBlur(P, (0, 0), 1.2), M, (a.shape[1], a.shape[0]), flags=cv2.INTER_AREA)
    al = cv2.GaussianBlur(al, (0, 0), blur)[..., None]
    c = col * br + rng.normal(0, 2.0, a.shape[:2])[..., None]
    Image.fromarray(np.clip(b * (1 - al) + c * al, 0, 255).astype(np.uint8)).save(f'fixed/{k}.png'); print(k, col.round())
