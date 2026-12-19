"""Кадр 2: точный логотип ATARIA (векторный) и подсказки скоростей с реального фото панели (печать перенесена,
в цвет/резкость/зерно кадра; фактура корпуса под стёртым — клон соседнего участка)."""
import numpy as np, cv2
from PIL import Image
S = '/tmp/claude-0/-home-user-Ataria/35acc8e7-3670-50d9-bc8d-f2f812161a25/scratchpad/'
a = np.array(Image.open(S + 'f2_backup.png').convert('RGB')).astype(np.float32)
rng = np.random.default_rng(4)
def erase(a, x0, y0, x1, y1, thr, dy_src, dx_src=0, pct=85):
    roi = a[y0:y1, x0:x1].mean(2); bg = cv2.medianBlur(roi.astype(np.uint8), 21).astype(np.float32)
    g = ((roi - bg) > thr).astype(np.uint8); m = cv2.dilate(g, np.ones((5, 5), np.uint8))
    full = np.zeros(a.shape[:2], np.uint8); full[y0:y1, x0:x1] = m * 255
    b = cv2.cvtColor(cv2.inpaint(cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_RGB2BGR), full, 6, cv2.INPAINT_TELEA), cv2.COLOR_BGR2RGB).astype(np.float32)
    pat = a[y0 + dy_src:y1 + dy_src, x0 + dx_src:x1 + dx_src]; det = pat - cv2.GaussianBlur(pat, (0, 0), 2)
    low = cv2.GaussianBlur(b, (0, 0), 2)[y0:y1, x0:x1]; mm = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1)[..., None]
    b[y0:y1, x0:x1] = b[y0:y1, x0:x1] * (1 - mm) + (low + det) * mm
    col = np.percentile(a[y0:y1, x0:x1][g > 0], pct, axis=0); ys, xs = np.nonzero(g)
    return b, col, (xs.min() + x0, ys.min() + y0, xs.max() + x0, ys.max() + y0)
def stamp(b, al, cx, cy, col, blur):
    al = cv2.GaussianBlur(np.pad(al, 4), (0, 0), blur); H, W = al.shape
    px, py = int(round(cx - W / 2)), int(round(cy - H / 2)); reg = b[py:py + H, px:px + W]
    c = col + rng.normal(0, 2.0, reg.shape[:2])[..., None]
    b[py:py + H, px:px + W] = reg * (1 - al[..., None]) + c * al[..., None]
    return b
def fit(maskimg, w, h):
    return np.asarray(maskimg.resize((max(1, int(w * 8)), max(1, int(h * 8))), Image.LANCZOS).resize((int(round(w)), int(round(h))), Image.LANCZOS)).astype(np.float32) / 255
# логотип
b, col, (lx0, ly0, lx1, ly1) = erase(a, 970, 1090, 1125, 1125, 16, -30)
L = Image.open(S + 'logo_mask.png').convert('L'); w = (lx1 - lx0 + 1) * 1.04; h = w * L.height / L.width
b = stamp(b, fit(L, w, h), (lx0 + lx1) / 2, (ly0 + ly1) / 2, col * .96, .5)
# подсказки: печать с реального фото
r = np.array(Image.open('/home/user/Ataria/brand/product/sm23/refs/08_speed_guide_display.jpg').convert('L')).astype(np.float32)
R0 = r[365:935, 330:855]; rb = cv2.medianBlur(R0.astype(np.uint8), 31).astype(np.float32)
P = Image.fromarray((np.clip((R0 - rb - 18) / 70, 0, 1) * 255).astype(np.uint8)); P = P.crop(P.getbbox())
b, col2, (hx0, hy0, hx1, hy1) = erase(b, 1240, 1080, 1345, 1195, 12, 0, -120, 98)
hw = hx1 - hx0 + 1; hh = hw * P.height / P.width
b = stamp(b, fit(P, hw, hh), (hx0 + hx1) / 2, (hy0 + hy1) / 2, col2 * .98, .42)
Image.fromarray(np.clip(b, 0, 255).astype(np.uint8)).save('fixed/2.png')
print('logo', lx0, ly0, lx1, ly1, 'hints', hx0, hy0, hx1, hy1, round(hh), 'col', col.round(), col2.round())
