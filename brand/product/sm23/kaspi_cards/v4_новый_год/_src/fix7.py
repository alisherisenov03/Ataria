# Кадр 7 (панель под углом): «1-5» → «1-2» с поворотом, дисплей 00:30 в перспективе, кнопки TIME + −.
import sys, os, numpy as np, cv2
sys.path.insert(0, '/home/user/Ataria/brand/marketing/black_friday/_src')
os.environ.setdefault('FONTS', '/tmp/claude-0/-home-user-Ataria/35acc8e7-3670-50d9-bc8d-f2f812161a25/scratchpad/fonts')
import panel_fix as P; P.FONT_DIR = os.environ['FONTS']
from PIL import Image, ImageDraw
im = Image.open('raw/7.png').convert('RGB'); a = np.array(im)
x0, y0, x1, y1 = 1186, 1591, 1222, 1621
roi = a[y0:y1, x0:x1].mean(axis=2); bg = cv2.medianBlur(roi.astype(np.uint8), 9)
g = ((roi - bg) > 14).astype(np.uint8); m = np.zeros(a.shape[:2], np.uint8); m[y0:y1, x0:x1] = cv2.dilate(g, np.ones((5, 5), np.uint8)) * 255
a = cv2.cvtColor(cv2.inpaint(cv2.cvtColor(a, cv2.COLOR_RGB2BGR), m, 3, cv2.INPAINT_TELEA), cv2.COLOR_BGR2RGB).astype(np.float32)
ss = 8; f = P._font(int(12.5 * ss / .72), 'SemiBold'); t = '1-2'; tr = f.size * .1
L = Image.new('L', (60 * ss, 40 * ss), 0); d = ImageDraw.Draw(L); x = 6 * ss
for ch in t: d.text((x, 20 * ss), ch, font=f, fill=255, anchor='lm'); x += d.textlength(ch, font=f) + tr
L = L.crop(L.getbbox()); L = L.rotate(-21, resample=Image.BICUBIC, expand=True)
L = L.resize((max(1, round(L.width / ss)), max(1, round(L.height / ss))), Image.LANCZOS)
al = cv2.GaussianBlur(np.asarray(L).astype(np.float32) / 255, (0, 0), .45)[..., None]; H, W = al.shape[:2]
cx, cy = 1204, 1607; px, py = cx - W // 2, cy - H // 2
a[py:py + H, px:px + W] = a[py:py + H, px:px + W] * (1 - al) + np.array([212, 212, 215]) * al
im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
im = P.display_real2(im, [(1122, 1855), (1265, 1916), (1264, 1972), (1122, 1915)], '00:30')
im = P.buttons_real2(im, [(1148, 1956), (1188, 1980), (1231, 2005)], 20.5, 14.5)
A = np.array(im).astype(np.float32); yy, xx = np.mgrid[0:A.shape[0], 0:A.shape[1]]
for dx, dy in [(1225, 1697), (1224, 1769)]:
    w = np.clip(1.9 - np.hypot(xx[dy-4:dy+5, dx-4:dx+5] - dx, yy[dy-4:dy+5, dx-4:dx+5] - dy), 0, 1)[..., None]
    A[dy-4:dy+5, dx-4:dx+5] = A[dy-4:dy+5, dx-4:dx+5] * (1 - w) + np.array([212, 212, 215]) * w
im = Image.fromarray(A.astype(np.uint8))
im.save('fixed/7.png')
