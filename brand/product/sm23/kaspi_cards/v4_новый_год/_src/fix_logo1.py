"""Главная: логотип ATARIA на корпусе — точная форма букв (векторный логотип), в цвет, резкость и зерно печати кадра."""
import numpy as np, cv2
from PIL import Image
S = '/tmp/claude-0/-home-user-Ataria/35acc8e7-3670-50d9-bc8d-f2f812161a25/scratchpad/'
src = S + 'new1_backup.png'
a = np.array(Image.open(src).convert('RGB')).astype(np.float32)
x0, y0, x1, y1 = 1380, 878, 1545, 915
roi = a[y0:y1, x0:x1].mean(2); bg = cv2.medianBlur(roi.astype(np.uint8), 21).astype(np.float32)
g = ((roi - bg) > 18).astype(np.uint8)
col = np.percentile(a[y0:y1, x0:x1][g > 0], 90, axis=0)
ys, xs = np.nonzero(g); cy = (ys.min() + ys.max()) / 2 + y0; H0 = ys.max() - ys.min() + 1
m = np.zeros(a.shape[:2], np.uint8); m[y0:y1, x0:x1] = cv2.dilate(((roi - bg) > 12).astype(np.uint8), np.ones((5, 5), np.uint8)) * 255
b = cv2.cvtColor(cv2.inpaint(cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_RGB2BGR), m, 6, cv2.INPAINT_TELEA), cv2.COLOR_BGR2RGB).astype(np.float32)
# лёгкое зерно в стёртой зоне, как у корпуса
rng = np.random.default_rng(2); hp = a - cv2.GaussianBlur(a, (0, 0), 1.5); sd = hp[y0:y1, x0:x1][g == 0].std()
# фактура корпуса: копия соседнего участка выше логотипа (высокие частоты) поверх гладкой заливки
pat = a[y0 - 42:y1 - 42, x0:x1]; det = pat - cv2.GaussianBlur(pat, (0, 0), 2)
low = cv2.GaussianBlur(b, (0, 0), 2)[y0:y1, x0:x1]
mm = cv2.GaussianBlur((m[y0:y1, x0:x1] > 0).astype(np.float32), (0, 0), 1)[..., None]
b[y0:y1, x0:x1] = b[y0:y1, x0:x1] * (1 - mm) + (low + det) * mm
L = Image.open(S + 'logo_mask.png').convert('L'); w = (xs.max() - xs.min() + 1) * 1.12; h = w * L.height / L.width
ss = 8; big = L.resize((int(w * ss), int(h * ss)), Image.LANCZOS)
al = np.asarray(big.resize((int(round(w)), int(round(h))), Image.LANCZOS)).astype(np.float32) / 255
al = cv2.GaussianBlur(np.pad(al, 4), (0, 0), .5)
Hh, Ww = al.shape; cx = (xs.min() + xs.max()) / 2 + x0
px, py = int(round(cx - Ww / 2)), int(round(cy - Hh / 2))
reg = b[py:py + Hh, px:px + Ww]; c = col * .97 + det[py - y0:py - y0 + Hh, px - x0:px - x0 + Ww] * .6 if False else col * .97 + rng.normal(0, sd * .4, reg.shape[:2])[..., None]
b[py:py + Hh, px:px + Ww] = reg * (1 - al[..., None]) + c * al[..., None]
# подписи кнопок: TIME + − (кольца остаются родными)
import sys, os
sys.path.insert(0, '/home/user/Ataria/brand/marketing/black_friday/_src'); os.environ.setdefault('FONTS', S + 'fonts')
import panel_fix as P; P.FONT_DIR = os.environ['FONTS']
from PIL import ImageDraw
for (cx2, cy2), t in zip([(1685, 1095.6), (1712, 1095.2), (1738, 1094.6)], ['TIME', '+', '−']):
    R = 11; X0, Y0 = int(cx2 - R), int(cy2 - R); reg = b[Y0:Y0 + 2 * R, X0:X0 + 2 * R]
    yy, xx = np.mgrid[0:2 * R, 0:2 * R].astype(np.float32); d = np.hypot(xx - (cx2 - X0), yy - (cy2 - Y0))
    glass = np.median(reg[(d > 3) & (d < 7.4) & (reg.mean(2) < np.percentile(reg.mean(2), 40))], axis=0)
    inner = np.clip((7.6 - d) / 1.0, 0, 1)[..., None]; reg = reg * (1 - inner) + glass * inner
    ss = 8; f = P._font(int((7.2 * (.62 if t == 'TIME' else 1.1)) * ss / .72), 'Bold')
    mk = Image.new('L', (2 * R * ss, 2 * R * ss), 0); dd = ImageDraw.Draw(mk); bb = dd.textbbox((0, 0), t, font=f)
    tmp = Image.new('L', (bb[2] - bb[0] + 4, bb[3] - bb[1] + 4), 0); ImageDraw.Draw(tmp).text((2 - bb[0], 2 - bb[1]), t, font=f, fill=255)
    if t == 'TIME': tmp = tmp.resize((int(tmp.width * .82), tmp.height), Image.LANCZOS)
    mk.paste(tmp, (int((cx2 - X0) * ss - tmp.width / 2), int((cy2 - Y0) * ss - tmp.height / 2 + (ss * .7 if t == '−' else 0))))
    al2 = cv2.GaussianBlur(np.asarray(mk.resize((2 * R, 2 * R), Image.LANCZOS)).astype(np.float32) / 255, (0, 0), .45)[..., None]
    b[Y0:Y0 + 2 * R, X0:X0 + 2 * R] = reg * (1 - al2 * .9) + np.array([200, 200, 205]) * al2 * .9
Image.fromarray(np.clip(b, 0, 255).astype(np.uint8)).save('fixed/1.png')
print('H0', H0, 'w', round(w), 'col', col.round())
