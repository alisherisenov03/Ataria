"""Накладывает текст поста «Тайный Санта» поверх одного фото (правило владельца: текст поверх фото)."""
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FD = sys.argv[3]
src, out = sys.argv[1], sys.argv[2]
im = Image.open(src).convert("RGB")
W, H = im.size
S = W / 1080
def font(name, size, wght=None):
    f = ImageFont.truetype(f"{FD}/{name}", int(size * S))
    if wght:
        try: f.set_variation_by_axes([wght])
        except Exception: pass
    return f
serif = lambda s, w=500: font("CormorantGaramond[wght].ttf", s, w)
ital = lambda s, w=500: font("CormorantGaramond-Italic[wght].ttf", s, w)
INK = (110, 52, 64)       # глубокая пыльная роза — читается на светлом фоне
GOLD = (176, 132, 74)     # шампань-золото для акцента
lines = [
    ("ATARIA", serif(34, 600), INK, 14),
    ("скоро", ital(64, 500), GOLD, 0),
    ("Тайный Санта", serif(118, 600), INK, 0),
    ("новогодний розыгрыш для тех, кто ценит уют", ital(40, 500), INK, 0),
]
y = int(H * float(sys.argv[4]) if len(sys.argv) > 4 else H * 0.07)
# мягкая светлая подложка-свечение под текстом для читаемости
glow = Image.new("L", (W, H), 0); gd = ImageDraw.Draw(glow)
d = ImageDraw.Draw(im)
pos = []
for text, f, col, sp in lines:
    if sp:
        widths = [d.textlength(c, font=f) for c in text]
        tw = sum(widths) + sp * S * (len(text) - 1)
    else:
        tw = d.textlength(text, font=f)
    x = (W - tw) / 2
    bb = f.getbbox(text)
    pos.append((text, f, col, sp, x, y))
    gd.rounded_rectangle((x - 30 * S, y + bb[1] - 10 * S, x + tw + 30 * S, y + bb[3] + 10 * S), 40 * S, fill=110)
    y += (bb[3] - bb[1]) + int(22 * S)
glow = glow.filter(ImageFilter.GaussianBlur(45 * S))
im = Image.composite(Image.new("RGB", (W, H), (246, 232, 233)), im, glow)
d = ImageDraw.Draw(im)
for text, f, col, sp, x, yy in pos:
    if sp:
        for c in text:
            d.text((x, yy), c, font=f, fill=col); x += d.textlength(c, font=f) + sp * S
    else:
        d.text((x, yy), text, font=f, fill=col)
# тонкая золотая линия-разделитель под «скоро»
# пометка ИИ (правило: ИИ-персонаж помечается)
fs = serif(20, 500)
note = "изображение создано с помощью ИИ"
d.text((W - d.textlength(note, font=fs) - 24 * S, H - 40 * S), note, font=fs, fill=(250, 240, 240))
im.save(out)
