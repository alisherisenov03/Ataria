# Карусель «Мама и сын» (без текста): ручная правка деталей комбайна, кадрирование 1080x1350, знак не ставим.
import sys, os, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
K, FONTS, OUT, V3 = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
F = lambda s: ImageFont.truetype(os.path.join(FONTS, 'Montserrat-Bold.ttf'), s)
SEG = {'1': 'bc', '0': 'abcdef'}

def inpaint(im, rects):
    a = cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR); m = np.zeros(a.shape[:2], np.uint8)
    for r in rects: cv2.rectangle(m, r[:2], r[2:], 255, -1)
    return Image.fromarray(cv2.cvtColor(cv2.inpaint(a, m, 3, cv2.INPAINT_TELEA), cv2.COLOR_BGR2RGB))

def clock(im, x0, y0, h):   # «10:00» 7-сегментами со свечением
    w, t = int(h * .5), max(2, int(h * .12)); col = (190, 220, 255)
    g = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    def dig(x, ch):
        P = {'a': (x + t, y0, x + w - t, y0 + t), 'b': (x + w - t, y0 + t, x + w, y0 + h // 2 - 1), 'c': (x + w - t, y0 + h // 2 + 1, x + w, y0 + h - t),
             'd': (x + t, y0 + h - t, x + w - t, y0 + h), 'e': (x, y0 + h // 2 + 1, x + t, y0 + h - t), 'f': (x, y0 + t, x + t, y0 + h // 2 - 1)}
        for k in SEG[ch]: d.rectangle(P[k], fill=col)
    step = w + t * 2; dig(x0, '1'); dig(x0 + step, '0')
    cx = x0 + 2 * step; d.rectangle((cx, y0 + h // 3 - t // 2, cx + t, y0 + h // 3 + t // 2), fill=col); d.rectangle((cx, y0 + 2 * h // 3 - t // 2, cx + t, y0 + 2 * h // 3 + t // 2), fill=col)
    dig(cx + t * 3, '0'); dig(cx + t * 3 + step, '0')
    b = g.filter(ImageFilter.GaussianBlur(3)); im.paste(b, (0, 0), b); im.paste(g, (0, 0), g)

def buttons(im, pts, r, fill=(10, 14, 24)):
    d = ImageDraw.Draw(im)
    for (cx, cy), t in zip(pts, ['TIME', '+', '−']):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=fill, outline=(150, 152, 158))
        f = F(max(5, int(r * (0.62 if t == 'TIME' else 1.5)))); w = d.textlength(t, font=f); bb = d.textbbox((0, 0), t, font=f)
        d.text((cx - w / 2, cy - (bb[1] + bb[3]) / 2), t, font=f, fill=(235, 235, 240))

def screen(im, box, r=6):   # ровный тёмный экран вместо пустого/кривого
    ImageDraw.Draw(im).rounded_rectangle(box, r, fill=(12, 15, 22))

def hints(im, x, ys, size, col=(225, 225, 220)):
    d = ImageDraw.Draw(im); f = F(size)
    for y, t in zip(ys, ['1-2', '1-max.', '1-max.']):
        bb = d.textbbox((0, 0), t, font=f); w = d.textlength(t, font=f); d.text((x - w / 2, y - (bb[1] + bb[3]) / 2), t, font=f, fill=col)

def fit(im):
    W, H = 1080, 1350; r = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS); l, t = (im.width - W) // 2, (im.height - H) // 2
    return im.crop((l, t, l + W, t + H))

# кадр 2: панель у правого края (часть обрезана рамкой)
im = Image.open(os.path.join(K, 'k2.png')).convert('RGB')
im = inpaint(im, [(1812, 1381, 1856, 1399), (1812, 1424, 1856, 1442), (1812, 1466, 1856, 1484), (1765, 1825, 1790, 1850), ])
screen(im, (1774, 1540, 1870, 1636), 8); hints(im, 1840, [1390, 1433, 1475], 12); clock(im, 1790, 1550, 30); buttons(im, [(1807, 1612), (1838, 1612), (1869, 1612)], 11)
fit(im).save(os.path.join(OUT, '02.jpg'), quality=93, subsampling=0)
# кадр 6: панель целиком
im = Image.open(os.path.join(K, 'k6.png')).convert('RGB')
im = inpaint(im, [(1220, 968, 1254, 984), (1220, 1003, 1254, 1019), (1220, 1037, 1254, 1053), ])
screen(im, (1190, 1094, 1281, 1162), 6); hints(im, 1237, [976, 1011, 1045], 9); clock(im, 1200, 1100, 24); buttons(im, [(1207, 1150), (1234, 1150), (1261, 1150)], 8)
fit(im).save(os.path.join(OUT, '06.jpg'), quality=93, subsampling=0)
# остальные — без правок (комбайн мелкий/вне фокуса)
for n, f in [('01', V3), ('03', os.path.join(K, 'k3.png')), ('04', os.path.join(K, 'k4.png')), ('05', os.path.join(K, 'k5.png'))]:
    fit(Image.open(f).convert('RGB')).save(os.path.join(OUT, f'{n}.jpg'), quality=93, subsampling=0)
