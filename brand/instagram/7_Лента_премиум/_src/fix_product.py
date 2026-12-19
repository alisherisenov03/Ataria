# Ручная правка деталей комбайна на кадре Тест_премиум/04.jpg (без генерации).
import sys, os, math, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
SRC, DST, FONTS = sys.argv[1], sys.argv[2], sys.argv[3]
im = Image.open(SRC).convert('RGB')
F = lambda w, s: ImageFont.truetype(os.path.join(FONTS, f'Montserrat-{w}.ttf'), s)

# 1) ручка: убрать «мусорные» отметки инпейнтом (только в местах старых меток), нарисовать 0–6 и P
arr = cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)
mask = np.zeros((im.height, im.width), np.uint8)
for a, r, rr in [(0, 86, 7), (35, 87, 7), (60, 87, 6), (68, 87, 6), (76, 87, 6), (84, 87, 6), (92, 87, 6), (146, 89, 6), (180, 89, 6), (215, 89, 6)]:
    x, y = 1250 + r * math.sin(math.radians(a)), 1535 - r * math.cos(math.radians(a))
    cv2.circle(mask, (int(x), int(y)), rr, 255, -1)
# 2) подсказки: стереть старый текст в плашках
for cy in (900, 947, 993):
    cv2.rectangle(mask, (1222, cy - 6), (1268, cy + 6), 255, -1)
arr = cv2.inpaint(arr, mask, 4, cv2.INPAINT_TELEA)
im = Image.fromarray(cv2.cvtColor(arr, cv2.COLOR_BGR2RGB))
d = ImageDraw.Draw(im)
f = F('Bold', 11)
CX, CY, RX, RY = 1247, 1536, 89, 92
for t, a in [('0', 0), ('1', 40), ('2', 80), ('3', 120), ('4', 160), ('5', 200), ('6', 240), ('P', 326)]:
    x, y = CX + RX * math.sin(math.radians(a)), CY - RY * math.cos(math.radians(a))
    lum = sum(im.getpixel((int(x), int(y)))) / 3
    c = (30, 30, 34) if lum > 95 else (215, 215, 220)   # на светлом хроме — тёмные, на тёмном — светлые
    d.ellipse((x - 8, y - 8, x + 8, y + 8), outline=c, width=1)
    w = d.textlength(t, font=f); d.text((x - w / 2, y - 7), t, font=f, fill=c)
for cy, t in [(900, '1-2'), (947, '1-max.'), (993, '1-max.')]:
    w = d.textlength(t, font=f); d.text((1245 - w / 2, cy - 7), t, font=f, fill=(225, 225, 220))

# 3) дисплей «10:00» (7-сегментный) и кнопки TIME + −
SEG = {'1': 'bc', '0': 'abcdef'}
def digit(dr, x, y, ch, w=13, h=26, t=3, col=(190, 220, 255)):
    s = SEG[ch]; P = {
        'a': (x + t, y, x + w - t, y + t), 'b': (x + w - t, y + t, x + w, y + h // 2 - 1),
        'c': (x + w - t, y + h // 2 + 1, x + w, y + h - t), 'd': (x + t, y + h - t, x + w - t, y + h),
        'e': (x, y + h // 2 + 1, x + t, y + h - t), 'f': (x, y + t, x + t, y + h // 2 - 1)}
    for k in s: dr.rectangle(P[k], fill=col)
glow = Image.new('RGBA', im.size, (0, 0, 0, 0)); g = ImageDraw.Draw(glow)
x0, y0 = 1213, 1085
for i, ch in enumerate('10'): digit(g, x0 + i * 18, y0, ch)
g.rectangle((x0 + 37, y0 + 7, x0 + 39, y0 + 9), fill=(190, 220, 255)); g.rectangle((x0 + 37, y0 + 17, x0 + 39, y0 + 19), fill=(190, 220, 255))
for i, ch in enumerate('00'): digit(g, x0 + 44 + i * 18, y0, ch)
blur = glow.filter(ImageFilter.GaussianBlur(4)); im.paste(blur, (0, 0), blur); im.paste(glow, (0, 0), glow)
d = ImageDraw.Draw(im)
for cx, t in [(1213, 'TIME'), (1246, '+'), (1279, '−')]:
    cy = 1142
    d.ellipse((cx - 10, cy - 10, cx + 10, cy + 10), fill=(8, 12, 24))
    d.ellipse((cx - 11, cy - 11, cx + 11, cy + 11), outline=(150, 152, 158), width=1)
    fb = F('Bold', 7 if t == 'TIME' else 14); w = d.textlength(t, font=fb)
    d.text((cx - w / 2, cy - (5 if t == 'TIME' else 10)), t, font=fb, fill=(235, 235, 240))
im.save(DST, quality=95, subsampling=0)
