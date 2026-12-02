"""Кадр 9: коробка — новая, гладкая, с ровными гранями (без заломов, потёртостей и сужений).
Грани строятся заново по трём плоскостям; свет берётся из сильно размытого оригинала; лента, бант,
мандарины и плед остаются оригинальными; печать ATARIA (из векторного логотипа) и «6 в 1 кухонный комбайн»
наносятся заново в перспективе передней грани."""
import os, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
S = '/tmp/claude-0/-home-user-Ataria/35acc8e7-3670-50d9-bc8d-f2f812161a25/scratchpad/'
src = Image.open('raw9.png' if os.path.exists('raw9.png') else 'fixed/9_src.png').convert('RGB')
a = np.array(src).astype(np.float32); H, W = a.shape[:2]
F = [(500, 857), (1684, 890), (1684, 1640), (508, 1585)]
T = [(500, 857), (771, 781), (1864, 830), (1684, 890)]
R = [(1684, 890), (1864, 830), (1864, 1525), (1684, 1640)]
def poly(P, ss=4):
    m = Image.new('L', (W * ss, H * ss), 0); ImageDraw.Draw(m).polygon([(x * ss, y * ss) for x, y in P], fill=255)
    return np.asarray(m.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
mF, mT, mR = poly(F), poly(T), poly(R); box = np.clip(mF + mT + mR, 0, 1)
r, g, b = a[..., 0], a[..., 1], a[..., 2]; mx = a.max(2); mn = a.min(2); sat = (mx - mn) / (mx + 1)
yy, xx = np.mgrid[0:H, 0:W]
hsv = cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_RGB2HSV); hh, hs, hv = hsv[..., 0], hsv[..., 1], hsv[..., 2]
red = ((hh <= 7) | (hh >= 160)) & (hs > 95) & (hv > 18)
raw_red = red.copy()
cl = cv2.morphologyEx(red.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
nl, lab, st, _ = cv2.connectedComponentsWithStats(cl, 8)
big = np.isin(lab, [i for i in range(1, nl) if st[i, cv2.CC_STAT_AREA] > 4000])
red = big & (((hh <= 9) | (hh >= 155)) & (((hs > 110) & (hv > 45)) | ((hs > 170) & (hv > 25))))
red = cv2.morphologyEx(red.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
orange = (hh >= 4) & (hh <= 26) & (hs > 165) & (hv > 90) & (xx < 760) & (yy > 1380)
bowl = (xx < 692) & (yy > 1515)
throw = (sat < .24) & (yy > 1380) & (xx > 1050) & (yy > 1700 - (xx - 1050) * .35)
occ = (red | orange | bowl | throw).astype(np.uint8)
occ = cv2.morphologyEx(occ, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
occf = cv2.GaussianBlur(occ.astype(np.float32), (0, 0), 1.1)
# свет каждой грани: убрать печать/ленту, сильно размыть внутри грани (нормированная свёртка)
ink = ((mx < 110) & (box > .5) & (yy < 1400)).astype(np.uint8)
clean_src = cv2.inpaint(cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_RGB2BGR), cv2.dilate(((occ | ink) > 0).astype(np.uint8) * 255, np.ones((9, 9), np.uint8)), 7, cv2.INPAINT_TELEA)
clean_src = cv2.cvtColor(clean_src, cv2.COLOR_BGR2RGB).astype(np.float32)
out = a.copy(); surf = np.zeros_like(a)
for m, sig in [(mF, 60), (mT, 30), (mR, 40)]:
    k = (m > .5).astype(np.float32); valid = k * (1 - np.clip(occ, 0, 1))
    num = cv2.GaussianBlur(clean_src * valid[..., None], (0, 0), sig); den = cv2.GaussianBlur(valid, (0, 0), sig)[..., None] + 1e-4
    lit = num / den
    surf = surf * (1 - m[..., None]) + lit * m[..., None]
# мелкая фактура крафта (без заломов): тонкий шум + едва заметные волокна
rng = np.random.default_rng(5); n = rng.normal(0, 1, (H, W)).astype(np.float32)
fib = cv2.GaussianBlur(n, (0, 0), sigmaX=2.5, sigmaY=.6) * 2.2 + n * 1.6
surf = surf + fib[..., None] * np.array([1, .92, .8])
# грани: лёгкое затемнение по рёбрам и светлая кромка верхних рёбер
def edge(P1, P2, w, val):
    m = Image.new('L', (W * 4, H * 4), 0); ImageDraw.Draw(m).line([(P1[0] * 4, P1[1] * 4), (P2[0] * 4, P2[1] * 4)], fill=255, width=int(w * 4))
    return np.asarray(m.resize((W, H), Image.LANCZOS)).astype(np.float32)[..., None] / 255 * val
hl = edge(F[0], F[1], 2.2, 28) + edge(F[1], R[1], 2.0, 22)
sh = edge(F[1], F[2], 2.5, 30) + edge(F[0], F[3], 2.0, 18)
surf = surf + hl - sh
# тень от ленты на картоне
rib = (red & (box > .5)).astype(np.float32)
surf = surf * (1 - np.clip(cv2.GaussianBlur(np.roll(np.roll(rib, 7, axis=1), 5, axis=0), (0, 0), 7) * .55, 0, .45))[..., None]
# печать на передней грани: плоский макет → перспектива
FW, FH = 1184, 728; ss = 3
lay = Image.new('L', (FW * ss, FH * ss), 0)
logo = Image.open(S + 'logo_mask.png').convert('L'); lw = int(0.49 * FW * ss); logo = logo.resize((lw, int(lw * logo.height / logo.width)), Image.LANCZOS)
lay.paste(logo, (int(0.228 * FW * ss), int(0.425 * FH * ss)), logo)
f = ImageFont.truetype(S + 'fonts/Montserrat-Bold.ttf', int(30 * ss)); d = ImageDraw.Draw(lay)
txt = '6 В 1 КУХОННЫЙ КОМБАЙН'; tw = d.textlength(txt, font=f); cx = (0.228 + 0.245) * FW * ss
d.text((cx - tw / 2, int(0.62 * FH * ss)), txt, font=f, fill=255)
lay = np.asarray(lay.resize((FW, FH), Image.LANCZOS)).astype(np.float32) / 255
M = cv2.getPerspectiveTransform(np.float32([[0, 0], [FW, 0], [FW, FH], [0, FH]]), np.float32(F))
pr = cv2.warpPerspective(lay, M, (W, H), flags=cv2.INTER_LINEAR)
pr = cv2.GaussianBlur(pr, (0, 0), .5)[..., None] * .9
surf = surf * (1 - pr) + np.array([34, 31, 29]) * pr
# лента, уходящая вниз по правой грани (в тени)
yb = lambda x: 1640 - 115 * (x - 1684) / 180; yt = lambda x: 890 - 60 * (x - 1684) / 180
band = poly([(1748, yt(1748)), (1786, yt(1786)), (1786, yb(1786)), (1748, yb(1748))])
lum = surf.mean(2, keepdims=True) / 150
sheen = (0.75 + 0.5 * np.clip(1 - np.abs(xx - 1760) / 14, 0, 1))[..., None]
surf = surf * (1 - band[..., None]) + np.array([120, 14, 28]) * lum * sheen * band[..., None]
# сборка: новая коробка, поверх — лента/бант/мандарины/плед из оригинала
keep = np.clip(occf, 0, 1)[..., None]
bx = box[..., None]
out = a * (1 - bx) + (surf * (1 - keep) + a * keep) * bx
# вокруг силуэта: убрать «вылезающий» картон старой коробки
ring = ((cv2.dilate((box > .02).astype(np.uint8), np.ones((25, 25), np.uint8)) > 0) & (box < .02)).astype(np.uint8)
kraft = ((r > 120) & (r > b * 1.25) & (sat > .22) & ~red & ~orange & ~bowl).astype(np.uint8)
fix = (ring & kraft).astype(np.uint8) * 255
o8 = cv2.inpaint(cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_RGB2BGR), cv2.dilate(fix, np.ones((3, 3), np.uint8)), 6, cv2.INPAINT_TELEA)
Image.fromarray(cv2.cvtColor(o8, cv2.COLOR_BGR2RGB)).save('fixed/9.png')
print('ok')
