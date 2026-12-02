"""Картинка 2: шкала ручки скоростей — 0 сверху, 1…6 по часовой (шаг 40°), P на 326°, как на реальной ручке."""
import math, numpy as np, cv2, os
from PIL import Image, ImageDraw, ImageFont
S = '/tmp/claude-0/-home-user-Ataria/35acc8e7-3670-50d9-bc8d-f2f812161a25/scratchpad/'
im = Image.open('fixed/2x.png').convert('RGB'); a = np.array(im).astype(np.float32)
CX, CY, R = 1527.5, 1585.0, 128.0
H, W = a.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]; d = np.hypot(xx - CX, yy - CY)
band = (d > R - 13) & (d < R + 15)
lum = a.mean(2); bg = cv2.medianBlur(lum.astype(np.uint8), 15).astype(np.float32)
blue = (a[..., 2] - a[..., 0]) > 30
glyph = band & (np.abs(lum - bg) > 14) & ~blue
m = (cv2.dilate(glyph.astype(np.uint8), np.ones((5, 5), np.uint8)) & ~blue).astype(np.uint8) * 255
b = cv2.cvtColor(cv2.inpaint(cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_RGB2BGR), m, 3, cv2.INPAINT_TELEA), cv2.COLOR_BGR2RGB).astype(np.float32)
ss = 6; L = Image.new('L', (W, H), 0)
box = (int(CX - R - 40), int(CY - R - 40), int(CX + R + 40), int(CY + R + 40))
lay = Image.new('L', ((box[2] - box[0]) * ss, (box[3] - box[1]) * ss), 0); dr = ImageDraw.Draw(lay)
f = ImageFont.truetype(S + 'fonts/Montserrat-SemiBold.ttf', int(15 * ss))
for t, ang in [('0', 0), ('1', 40), ('2', 80), ('3', 120), ('4', 160), ('5', 200), ('6', 240), ('P', 326)]:
    x = (CX - box[0] + R * math.sin(math.radians(ang))) * ss; y = (CY - box[1] - R * math.cos(math.radians(ang))) * ss
    rr = 11 * ss; dr.ellipse((x - rr, y - rr, x + rr, y + rr), outline=255, width=int(1.4 * ss))
    dr.text((x, y), t, font=f, fill=255, anchor='mm')
al = np.asarray(lay.resize((box[2] - box[0], box[3] - box[1]), Image.LANCZOS)).astype(np.float32) / 255
al = cv2.GaussianBlur(al, (0, 0), .5)[..., None]
reg = b[box[1]:box[3], box[0]:box[2]]
b[box[1]:box[3], box[0]:box[2]] = reg * (1 - al * .85) + np.array([200, 202, 210]) * al * .85
Image.fromarray(np.clip(b, 0, 255).astype(np.uint8)).save('fixed/2x.png')
Image.fromarray(np.clip(b, 0, 255).astype(np.uint8)).crop((1300, 1380, 1760, 1840)).resize((690, 690)).save(S + 'k2x.png')
