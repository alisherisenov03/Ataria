"""Инфографика подушки (F-паттерн) — ручная вёрстка поверх одобренного эталона, без генерации.
python3 infographic.py etalon.png out.png FONT_DIR"""
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
src, out, FD = sys.argv[1:4]
E = Image.open(src).convert("RGB")
W, H = 2160, 2700
INK = (112, 50, 64); GOLD = (176, 132, 74); SOFT = (150, 98, 106)
# фон: гладкий градиент из цветов эталона
canvas = None
# подушка: кроп эталона, уменьшить, вклеить с мягкой маской
cx0, cy0, cx1, cy1 = 150, 900, 3600, 3800
s = 1500 / (cx1 - cx0); ox, oy = 600, 1000
P = E.crop((cx0, cy0, cx1, cy1)).resize((1500, int((cy1 - cy0) * s)), Image.LANCZOS)
import numpy as np
a = np.asarray(P).astype(float); edge = np.concatenate([a[:40].reshape(-1,3), a[-40:].reshape(-1,3), a[:, :40].reshape(-1,3), a[:, -40:].reshape(-1,3)])
base = tuple(int(v) for v in np.median(edge, 0))
canvas = Image.new("RGB", (W, H), base)
# лёгкий вертикальный градиент для глубины
g = Image.linear_gradient("L").resize((W, H)); canvas = Image.composite(Image.new("RGB", (W, H), tuple(min(255, c + 10) for c in base)), canvas, g.point(lambda v: 255 - v))
m = Image.new("L", P.size, 0); ImageDraw.Draw(m).rounded_rectangle((120, 120, P.width - 120, P.height - 120), 300, fill=255)
m = m.filter(ImageFilter.GaussianBlur(110)); canvas.paste(P, (ox, oy), m)
def mp(x, y): return ((x - cx0) * s + ox, (y - cy0) * s + oy)
d = ImageDraw.Draw(canvas)
def F(name, size, w=None):
    f = ImageFont.truetype(name, size)
    if w:
        try: f.set_variation_by_axes([w])
        except Exception: pass
    return f
serif = lambda sz, w=600: F(f"{FD}/CormorantGaramond[wght].ttf", sz, w)
def inter(sz, bold=False):
    return ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-%s.otf" % ("SemiBold" if bold else "Regular"), sz)
# 1) верхняя полоса F: заголовок
x0 = 130
d.text((x0, 120), "Подушка «Бабочка»", font=serif(150, 600), fill=INK)
d.text((x0 + 4, 300), "ОРТОПЕДИЧЕСКАЯ ПОДУШКА ATARIA", font=inter(38, True), fill=GOLD)
# 2) вторая полоса F: две цифры слева направо
def stat(x, y, big, small):
    d.text((x, y), big, font=inter(104, True), fill=INK)
    d.text((x + 4, y + 140), small, font=inter(40), fill=SOFT)
stat(x0, 430, "61 × 40 см", "размер подушки")
stat(1250, 430, "13 и 11 см", "высота двух валиков")
def leader(p0, p1):
    d.line([p0, p1], fill=GOLD, width=5)
    for (x, y), r in ((p1, 14),):
        d.ellipse((x - r, y - r, x + r, y + r), fill=GOLD, outline=(255, 255, 255), width=4)
def tag(text, target, pos):
    f = inter(46, True); tw = d.textlength(text, font=f); x, y = pos
    d.rounded_rectangle((x, y, x + tw + 48, y + 76), 38, fill=(255, 255, 255), outline=GOLD, width=3)
    d.text((x + 24, y + 12), text, font=f, fill=INK)
    leader((x + (tw + 48) / 2, y + 76 if target[1] > y else y), target)
tag("13 см", mp(2300, 1150), (1560, 820))   # дальний валик — выше
tag("11 см", mp(2220, 2970), (1760, 2240))  # ближний валик — ниже
# 3) левая колонка F: кружки с деталью + подпись
def inset(cx, cy, r, crop_c, crop_r, title, sub, target):
    c = E.crop((crop_c[0] - crop_r, crop_c[1] - crop_r, crop_c[0] + crop_r, crop_c[1] + crop_r)).resize((2 * r, 2 * r), Image.LANCZOS)
    mk = Image.new("L", (2 * r, 2 * r), 0); ImageDraw.Draw(mk).ellipse((0, 0, 2 * r - 1, 2 * r - 1), fill=255)
    canvas.paste(c, (cx - r, cy - r), mk)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(255, 255, 255), width=10)
    d.ellipse((cx - r - 7, cy - r - 7, cx + r + 7, cy + r + 7), outline=GOLD, width=4)
    leader((cx + r + 8, cy), target)
    d.text((cx - r, cy + r + 34), title, font=inter(50, True), fill=INK)
    yy = cy + r + 100
    for line in sub:
        d.text((cx - r, yy), line, font=inter(38), fill=SOFT); yy += 50
inset(290, 1180, 160, (1160, 1880), 330, "Эффект памяти", ["memory foam"], mp(1160, 1880))
inset(290, 1930, 160, (1010, 3420), 260, "Съёмная наволочка", ["снимается полностью,", "можно стирать"], mp(1010, 3450))
# 4) низ: бренд
f = serif(54, 600); t = "A T A R I A"
d.text(((W - d.textlength(t, font=f)) / 2, H - 150), t, font=f, fill=INK)
canvas.save(out)
