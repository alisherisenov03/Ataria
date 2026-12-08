"""Новогодний пост «Тайный Санта»: ручной дизайн поверх готового кадра (без перегенерации).
python3 santa_post.py in.png out.png FONT_DIR"""
import sys, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
src, out, FD = sys.argv[1:4]
TEXT_Y = float(sys.argv[4]) if len(sys.argv) > 4 else 0.052   # верх текста, доля высоты
GAR_Y = float(sys.argv[5]) if len(sys.argv) > 5 else 0.0      # сдвиг гирлянды вниз, доля высоты
K = float(sys.argv[6]) if len(sys.argv) > 6 else 1.0          # масштаб текстового блока
random.seed(7)
im = Image.open(src).convert("RGB")
W, H = im.size; S = W / 1080
# 1) лёгкая тёплая тонировка (вечерний уют)
r, g, b = im.split()
r = r.point(lambda v: min(255, int(v * 1.03 + 2))); b = b.point(lambda v: int(v * 0.96))
im = Image.merge("RGB", (r, g, b))
def F(name, size, w):
    f = ImageFont.truetype(f"{FD}/{name}", int(size * S)); f.set_variation_by_axes([w]); return f
serif = lambda s, w=600: F("CormorantGaramond[wght].ttf", s, w)
ital = lambda s, w=500: F("CormorantGaramond-Italic[wght].ttf", s, w)
INK = (112, 50, 64); GOLD = (184, 138, 76)
# 2) гирлянда: провисающая нить с тёплыми огоньками по верху + боке по углам
glow = Image.new("RGB", (W, H), (0, 0, 0)); gd = ImageDraw.Draw(glow)
line = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(line)
bulbs = []
for (x0, x1, y0, sag) in [(-40*S, W*0.52, 14*S+GAR_Y*H, 46*S), (W*0.48, W+40*S, 14*S+GAR_Y*H, 46*S)]:
    pts = []
    for i in range(61):
        t = i / 60; x = x0 + (x1 - x0) * t; y = y0 + sag * 4 * t * (1 - t)
        pts.append((x, y))
    ld.line(pts, fill=(150, 120, 100, 150), width=max(1, int(2 * S)))
    for i in range(3, 61, 5): bulbs.append(pts[i])
for x, y in bulbs:
    gd.ellipse((x-26*S, y-26*S, x+26*S, y+26*S), fill=(255, 190, 110))
for _ in range(12):  # мягкое боке в верхних углах
    side = random.choice([0, 1]); x = random.uniform(0, W*0.16) if side == 0 else random.uniform(W*0.84, W)
    y = random.uniform(80*S+GAR_Y*H, H*(0.30 if GAR_Y==0 else 0.42)); rr = random.uniform(10, 26) * S
    gd.ellipse((x-rr, y-rr, x+rr, y+rr), fill=(255, 205, 140))
glow = glow.filter(ImageFilter.GaussianBlur(14 * S))
im = Image.composite(im, im, Image.new("L", (W, H), 255))
from PIL import ImageChops
im = ImageChops.screen(im, ImageEnhance.Brightness(glow).enhance(0.55))
im.paste(line, (0, 0), line)
d = ImageDraw.Draw(im)
for x, y in bulbs:
    d.ellipse((x-5*S, y-5*S, x+5*S, y+5*S), fill=(255, 244, 214))
# 3) текст поверх фото
S = S * K
def centered(text, f, y, col, sp=0):
    if sp:
        tw = sum(d.textlength(c, font=f) for c in text) + sp*S*(len(text)-1); x = (W - tw)/2
        for c in text: d.text((x, y), c, font=f, fill=col); x += d.textlength(c, font=f) + sp*S
    else:
        tw = d.textlength(text, font=f); d.text(((W - tw)/2, y), text, font=f, fill=col)
    bb = f.getbbox(text); return tw, bb
y = H * TEXT_Y
tw, bb = centered("ATARIA", serif(30, 600), y, INK, 16); y += 52*S
tw, bb = centered("скоро", ital(70, 500), y, GOLD); y += 62*S
tw, bb = centered("Тайный Санта", serif(124, 600), y, INK); title_bb = (y, tw); y += 140*S
# тонкие золотые линии с искрой
cx = W/2; lw = 150*S
d.line((cx-lw-22*S, y, cx-22*S, y), fill=GOLD, width=max(1, int(2*S)))
d.line((cx+22*S, y, cx+lw+22*S, y), fill=GOLD, width=max(1, int(2*S)))
def star(x, y, r, col):
    p = []
    for k in range(8):
        a = math.pi/4*k; rad = r if k % 2 == 0 else r*0.28
        p.append((x + rad*math.cos(a - math.pi/2), y + rad*math.sin(a - math.pi/2)))
    d.polygon(p, fill=col)
star(cx, y, 13*S, GOLD); y += 18*S
centered("новогодний розыгрыш для тех, кто ценит уют", ital(38, 500), y, INK)
# искры у заголовка
ty, ttw = title_bb
star(W/2 + ttw/2 + 26*S, ty + 34*S, 16*S, GOLD); star(W/2 + ttw/2 + 52*S, ty + 4*S, 8*S, GOLD)
star(W/2 - ttw/2 - 30*S, ty + 110*S, 10*S, GOLD)
# 4) пометку «создано ИИ» на картинку НЕ ставить (решение владельца 07.12.2026) — только в подписи к посту
im.save(out)
