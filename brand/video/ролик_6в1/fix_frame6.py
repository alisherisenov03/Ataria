# Кадр 6: подсказки «1-2 / 1-max. / 1-max.» и шкала ручки 0–6, P (0 сверху, по часовой, P на 326°).
import sys, os, math, numpy as np, cv2
sys.path.insert(0, '/home/user/Ataria/brand/marketing/black_friday/_src')
from panel_fix import hint_text, _font
from PIL import Image, ImageDraw, ImageFilter
SRC, DST = sys.argv[1], sys.argv[2]
im = Image.open(SRC).convert('RGB')
for r, t in [((1090, 1281, 1135, 1298), '1-2'), ((1088, 1331, 1137, 1348), '1-max.'), ((1088, 1381, 1137, 1398), '1-max.')]:
    im = hint_text(im, r, t, cap=8.5, weight='Medium', track=.1)
# ручка: стереть старые метки
CX, CY, R = 1118, 1974, 93
a = cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR); m = np.zeros(a.shape[:2], np.uint8)
for x, y in [(1120, 1879), (1172, 1899), (1206, 1949), (1026, 1965), (1061, 2050), (1121, 2069)]:
    cv2.circle(m, (x, y), 7, 255, -1)
im = Image.fromarray(cv2.cvtColor(cv2.inpaint(a, m, 3, cv2.INPAINT_NS), cv2.COLOR_BGR2RGB))
# новые метки: тёмная печать на хроме, в круге, как на реальной ручке
ss = 6; lay = Image.new('L', (im.width * 0 + 260 * ss, 260 * ss), 0); d = ImageDraw.Draw(lay); ox, oy = CX - 130, CY - 130
f = _font(int(7.6 * ss / .72), 'SemiBold')
for t, ang in [('0', 0), ('1', 40), ('2', 80), ('3', 120), ('4', 160), ('5', 200), ('6', 240), ('P', 326)]:
    x = (CX - ox + R * math.sin(math.radians(ang))) * ss; y = (CY - oy - R * math.cos(math.radians(ang))) * ss
    rr = 6.4 * ss; d.ellipse((x - rr, y - rr, x + rr, y + rr), outline=255, width=int(1.1 * ss))
    d.text((x, y), t, font=f, fill=255, anchor='mm')
al = np.asarray(lay.resize((260, 260), Image.LANCZOS)).astype(np.float32)[..., None] / 255
al = cv2.GaussianBlur(al, (0, 0), .4)[..., None]
A = np.array(im).astype(np.float32); reg = A[oy:oy + 260, ox:ox + 260]
A[oy:oy + 260, ox:ox + 260] = reg * (1 - al * .85) + np.array([38, 38, 42]) * al * .85
Image.fromarray(np.clip(A, 0, 255).astype(np.uint8)).save(DST)
