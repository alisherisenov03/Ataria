"""Печать на корпусе: подсказки скоростей — с реального фото панели; логотип — векторный ATARIA.
Под стёртым — фактура корпуса (клон соседнего участка)."""
import numpy as np, cv2
from PIL import Image
S = '/tmp/claude-0/-home-user-Ataria/35acc8e7-3670-50d9-bc8d-f2f812161a25/scratchpad/'
r = np.array(Image.open('/home/user/Ataria/brand/product/sm23/refs/08_speed_guide_display.jpg').convert('L')).astype(np.float32)
R0 = r[365:935, 330:855]; rb = cv2.medianBlur(R0.astype(np.uint8), 31).astype(np.float32)
HP = np.clip((R0 - rb - 18) / 70, 0, 1); ys, xs = np.nonzero(HP > .1); HP = HP[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
LG = np.asarray(Image.open(S + 'logo_mask.png').convert('L')).astype(np.float32) / 255
def erase(a, box, dx, thr=10, rect=False, dy=0, noclone=False):
    x0, y0, x1, y1 = box; roi = a[y0:y1, x0:x1].mean(2); bg = cv2.medianBlur(roi.astype(np.uint8), 21).astype(np.float32)
    g = ((roi - bg) > thr).astype(np.uint8); m = np.ones_like(g) if rect else cv2.dilate(g, np.ones((5, 5), np.uint8))
    col = np.percentile(a[y0:y1, x0:x1][g > 0], 97, axis=0)
    full = np.zeros(a.shape[:2], np.uint8); full[y0:y1, x0:x1] = m * 255
    b = cv2.cvtColor(cv2.inpaint(cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_RGB2BGR), full, 6, cv2.INPAINT_TELEA), cv2.COLOR_BGR2RGB).astype(np.float32)
    pat = a[y0 + dy:y1 + dy, x0 + dx:x1 + dx]; det = pat - cv2.GaussianBlur(pat, (0, 0), 2)
    low = cv2.GaussianBlur(b, (0, 0), 2)[y0:y1, x0:x1]; mm = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1)[..., None]
    if rect: b[y0:y1, x0:x1] = cv2.GaussianBlur(b, (0, 0), 6)[y0:y1, x0:x1]; low = cv2.GaussianBlur(b, (0, 0), 2)[y0:y1, x0:x1]
    if noclone:
        sd = 2.2
        det = np.random.default_rng(7).normal(0, sd, det.shape[:2])[..., None] * np.ones(3)
        det = cv2.GaussianBlur(det.astype(np.float32), (0, 0), .6) * 1.4
        mm = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 3)[..., None]
    b[y0:y1, x0:x1] = b[y0:y1, x0:x1] * (1 - mm) + (low + det) * mm
    return b, col
def stamp(b, P, TL, W, H, col, blur, sl=0.0, seed=0):
    h0, w0 = P.shape; M = np.float32([[W / w0, 0, TL[0]], [sl * W / w0, H / h0, TL[1]]])
    al = cv2.warpAffine(cv2.GaussianBlur(P, (0, 0), max(.5, w0 / W * .45)), M, (b.shape[1], b.shape[0]), flags=cv2.INTER_AREA)
    al = cv2.GaussianBlur(al, (0, 0), blur)[..., None]
    c = col + np.random.default_rng(seed).normal(0, 2.0, b.shape[:2])[..., None]
    return b * (1 - al) + c * al
# кадр 1: подсказки
a = np.array(Image.open('raw/1.png').convert('RGB')).astype(np.float32)
b, col = erase(a, (998, 970, 1092, 1088), -110)
b = stamp(b, HP, (1006, 978), 79, 103, col * .95, .5, seed=1)
Image.fromarray(np.clip(b, 0, 255).astype(np.uint8)).save('fixed/1.png')
# кадр 2: логотип + подсказки
a = np.array(Image.open('raw/2b.png').convert('RGB')).astype(np.float32)
b, col = erase(a, (504, 646, 694, 694), 0, thr=18, rect=True, dy=-60)
lw = 168.0; lh = lw * LG.shape[0] / LG.shape[1]
b = stamp(b, LG, (515, 669 - lh / 2), lw, lh, col * .96, .5, seed=2)
b, col2 = erase(b, (1380, 622, 1538, 797), 0, thr=10, rect=True, noclone=True)
b = stamp(b, HP, (1386, 629), 146, 162, col2 * .95, .5, seed=3)
# подписи кнопок TIME + −
import sys, os
sys.path.insert(0, '/home/user/Ataria/brand/marketing/black_friday/_src'); os.environ.setdefault('FONTS', S + 'fonts')
import panel_fix as PF; PF.FONT_DIR = os.environ['FONTS']
from PIL import ImageDraw
for (cx, cy), t in zip([(1415, 964), (1459, 964), (1502, 964)], ['TIME', '+', '−']):
    R = 20; X0, Y0 = cx - R, cy - R; reg = b[Y0:Y0 + 2 * R, X0:X0 + 2 * R]
    yy, xx = np.mgrid[0:2 * R, 0:2 * R].astype(np.float32); d = np.hypot(xx - R, yy - R)
    glass = np.median(reg[(d < 11) & (reg.mean(2) < np.percentile(reg[d < 11].mean(1), 50))], axis=0)
    inner = np.clip((12.5 - d) / 1.2, 0, 1)[..., None]; reg = reg * (1 - inner) + glass * inner
    ss = 8; f = PF._font(int((11 * (.62 if t == 'TIME' else 1.1)) * ss / .72), 'Bold')
    mk = Image.new('L', (2 * R * ss, 2 * R * ss), 0); bb = ImageDraw.Draw(mk).textbbox((0, 0), t, font=f)
    tmp = Image.new('L', (bb[2] - bb[0] + 4, bb[3] - bb[1] + 4), 0); ImageDraw.Draw(tmp).text((2 - bb[0], 2 - bb[1]), t, font=f, fill=255)
    if t == 'TIME': tmp = tmp.resize((int(tmp.width * .82), tmp.height), Image.LANCZOS)
    mk.paste(tmp, (int(R * ss - tmp.width / 2), int(R * ss - tmp.height / 2 + (ss * .8 if t == '−' else 0))))
    al = cv2.GaussianBlur(np.asarray(mk.resize((2 * R, 2 * R), Image.LANCZOS)).astype(np.float32) / 255, (0, 0), .45)[..., None]
    b[Y0:Y0 + 2 * R, X0:X0 + 2 * R] = reg * (1 - al * .9) + np.array([205, 205, 212]) * al * .9
Image.fromarray(np.clip(b, 0, 255).astype(np.uint8)).save('fixed/2.png')
print('ok')
