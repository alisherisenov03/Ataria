# Кадр 3: шкала ручки — «5» на 40° → «1», «0» слева сверху → «P» (реальная шкала 0–6, P на 326°).
import sys, os, numpy as np, cv2
sys.path.insert(0, '/home/user/Ataria/brand/marketing/black_friday/_src')
os.environ.setdefault('FONTS', '/tmp/claude-0/-home-user-Ataria/35acc8e7-3670-50d9-bc8d-f2f812161a25/scratchpad/fonts')
import panel_fix as P; P.FONT_DIR = os.environ['FONTS']
from PIL import Image, ImageDraw
im = Image.open('raw/3.png').convert('RGB'); a = np.array(im)
pts = [((1562.5, 1640.5), '1'), ((1367.5, 1625), 'P')]
m = np.zeros(a.shape[:2], np.uint8)
for (x, y), _ in pts: cv2.circle(m, (int(x), int(y)), 8, 255, -1)
a = cv2.cvtColor(cv2.inpaint(cv2.cvtColor(a, cv2.COLOR_RGB2BGR), m, 4, cv2.INPAINT_TELEA), cv2.COLOR_BGR2RGB).astype(np.float32)
ss = 8; f = P._font(int(13.5 * ss / .72), 'SemiBold')
for (x, y), t in pts:
    L = Image.new('L', (40 * ss, 40 * ss), 0); ImageDraw.Draw(L).text((20 * ss, 20 * ss), t, font=f, fill=255, anchor='mm')
    al = cv2.GaussianBlur(np.asarray(L.resize((40, 40), Image.LANCZOS)).astype(np.float32) / 255, (0, 0), .45)[..., None]
    x0, y0 = int(round(x - 20)), int(round(y - 20)); reg = a[y0:y0 + 40, x0:x0 + 40]
    a[y0:y0 + 40, x0:x0 + 40] = reg * (1 - al * .92) + np.array([22, 22, 26]) * al * .92
Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save('fixed/3.png')
