# Threads: ручная правка деталей комбайна на «телефонных» ИИ-кадрах (подсказки 1-2/1-max./1-max., дисплей 10:00, кнопки TIME + −).
import sys, os, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
SRC, FONTS, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
F = lambda s: ImageFont.truetype(os.path.join(FONTS, 'Montserrat-Bold.ttf'), s)
SEG = {'1': 'bc', '0': 'abcdef'}
def inpaint(im, rects):
    a = cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR); m = np.zeros(a.shape[:2], np.uint8)
    for r in rects: cv2.rectangle(m, r[:2], r[2:], 255, -1)
    return Image.fromarray(cv2.cvtColor(cv2.inpaint(a, m, 3, cv2.INPAINT_TELEA), cv2.COLOR_BGR2RGB))
def clock(im, x0, y0, h, col=(190, 220, 255)):
    w, t = int(h * .5), max(2, int(h * .12)); g = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    def dig(x, ch):
        P = {'a': (x + t, y0, x + w - t, y0 + t), 'b': (x + w - t, y0 + t, x + w, y0 + h // 2 - 1), 'c': (x + w - t, y0 + h // 2 + 1, x + w, y0 + h - t),
             'd': (x + t, y0 + h - t, x + w - t, y0 + h), 'e': (x, y0 + h // 2 + 1, x + t, y0 + h - t), 'f': (x, y0 + t, x + t, y0 + h // 2 - 1)}
        for k in SEG[ch]: d.rectangle(P[k], fill=col)
    st = w + 2 * t; dig(x0, '1'); dig(x0 + st, '0'); cx = x0 + 2 * st
    d.rectangle((cx, y0 + h // 3 - t // 2, cx + t, y0 + h // 3 + t // 2), fill=col); d.rectangle((cx, y0 + 2 * h // 3 - t // 2, cx + t, y0 + 2 * h // 3 + t // 2), fill=col)
    dig(cx + 3 * t, '0'); dig(cx + 3 * t + st, '0')
    b = g.filter(ImageFilter.GaussianBlur(2)); im.paste(b, (0, 0), b); im.paste(g, (0, 0), g)
def screen(im, poly): ImageDraw.Draw(im).polygon(poly, fill=(12, 15, 22))
def buttons(im, pts, r):
    d = ImageDraw.Draw(im)
    for (cx, cy), t in zip(pts, ['TIME', '+', '−']):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(10, 14, 24), outline=(140, 142, 148))
        f = F(max(4, int(r * (.6 if t == 'TIME' else 1.5)))); bb = d.textbbox((0, 0), t, font=f)
        d.text((cx - d.textlength(t, font=f) / 2, cy - (bb[1] + bb[3]) / 2), t, font=f, fill=(230, 230, 235))
def hints(im, pts, size):
    d = ImageDraw.Draw(im)
    for (x, y), t in zip(pts, ['1-2', '1-max.', '1-max.']):
        f = F(size); bb = d.textbbox((0, 0), t, font=f); d.text((x - d.textlength(t, font=f) / 2, y - (bb[1] + bb[3]) / 2), t, font=f, fill=(222, 222, 218))
def rect_hint(pts, dx, dy): return [(x - dx, y - dy, x + dx, y + dy) for x, y in pts]
def box(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]

S = {   # кадр: (точки подсказок, полуширина/полувысота стирания, кегль, полигон экрана, часы (x,y,h), кнопки, радиус)
 't1': ([(1268, 1040), (1267, 1081), (1267, 1127)], 24, 9, 13, [(1207, 1210), (1331, 1210), (1331, 1293), (1207, 1293)], (1219, 1219, 32), [(1235, 1277), (1265, 1277), (1297, 1277)], 11),
 't2': ([(1068, 1022), (1070, 1059), (1068, 1101)], 17, 7, 9, [(1036, 1168), (1091, 1162), (1091, 1210), (1036, 1214)], (1041, 1176, 16), [(1044, 1223), (1062, 1222), (1080, 1221)], 7),
 't4': ([(1674, 357), (1665, 420), (1658, 468)], 28, 11, 14, [(1557, 547), (1688, 563), (1678, 656), (1520, 643)], (1572, 567, 32), [(1568, 631), (1603, 634), (1638, 638)], 10),
 't5': ([(1207, 927), (1210, 955), (1210, 982)], 13, 6, 7, [(1165, 1030), (1234, 1028), (1232, 1052), (1164, 1058)], (1172, 1034, 16), [(1177, 1071), (1197, 1066), (1217, 1061)], 7),
}
names = {'t1': '01_вечер', 't2': '02_утро', 't3': '03_насадки', 't4': '04_тесто_спор', 't5': '05_распаковка', 't6': '06_мясорубка'}
for k, n in names.items():
    im = Image.open(os.path.join(SRC, k + '.png')).convert('RGB')
    if k in S:
        hp, dx, dy, fs, poly, (cx, cy, ch), bp, br = S[k]
        im = inpaint(im, rect_hint(hp, dx, dy)); hints(im, hp, fs); screen(im, poly); clock(im, cx, cy, ch); buttons(im, bp, br)
    im.save(os.path.join(OUT, n + '.jpg'), quality=90)
