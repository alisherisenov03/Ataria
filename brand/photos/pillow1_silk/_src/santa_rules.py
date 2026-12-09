"""Пост «Тайный Санта — условия» в стиле анонса. Без генерации. python3 santa_rules.py etalon.png out.png FONT_DIR"""
import sys, math, random, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops, ImageEnhance
et, out, FD = sys.argv[1:4]; random.seed(3)
W, H = 2160, 2700; S = W / 1080
y = np.linspace(0, 1, H)[:, None]
top = np.array([240, 220, 222]); bot = np.array([226, 196, 200])
g = top[None, None] * (1 - y[..., None]) + bot[None, None] * y[..., None]
im = Image.fromarray(np.repeat(g, W, 1).astype(np.uint8))
def serif(sz, w=600, it=False):
    f = ImageFont.truetype(f"{FD}/CormorantGaramond{'-Italic' if it else ''}[wght].ttf", int(sz * S)); f.set_variation_by_axes([w]); return f
def inter(sz, b=False): return ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-%s.otf" % ("SemiBold" if b else "Regular"), int(sz * S))
INK = (112, 50, 64); GOLD = (176, 132, 74); SOFT = (140, 92, 100)
# гирлянда
glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow); line = Image.new("RGBA", (W, H)); ld = ImageDraw.Draw(line); bulbs = []
for (a, b) in [(-40 * S, W * 0.52), (W * 0.48, W + 40 * S)]:
    pts = [(a + (b - a) * t / 60, 14 * S + 46 * S * 4 * (t / 60) * (1 - t / 60)) for t in range(61)]
    ld.line(pts, fill=(150, 120, 100, 150), width=int(2 * S)); bulbs += pts[3::5]
for x, yy in bulbs: gd.ellipse((x - 26 * S, yy - 26 * S, x + 26 * S, yy + 26 * S), fill=(255, 190, 110))
im = ImageChops.screen(im, ImageEnhance.Brightness(glow.filter(ImageFilter.GaussianBlur(14 * S))).enhance(0.55)); im.paste(line, (0, 0), line)
d = ImageDraw.Draw(im)
for x, yy in bulbs: d.ellipse((x - 5 * S, yy - 5 * S, x + 5 * S, yy + 5 * S), fill=(255, 244, 214))
def center(t, f, yy, col, sp=0):
    if sp:
        tw = sum(d.textlength(c, font=f) for c in t) + sp * S * (len(t) - 1); x = (W - tw) / 2
        for c in t: d.text((x, yy), c, font=f, fill=col); x += d.textlength(c, font=f) + sp * S
    else: d.text(((W - d.textlength(t, font=f)) / 2, yy), t, font=f, fill=col)
def star(x, yy, r):
    p = [(x + (r if k % 2 == 0 else r * .28) * math.cos(math.pi / 4 * k - math.pi / 2), yy + (r if k % 2 == 0 else r * .28) * math.sin(math.pi / 4 * k - math.pi / 2)) for k in range(8)]
    d.polygon(p, fill=GOLD)
center("ATARIA", serif(28, 600), 92 * S, INK, 14)
center("Тайный Санта", serif(104, 600), 130 * S, INK)
center("условия розыгрыша", serif(46, 500, True), 262 * S, GOLD)
tw = d.textlength("Тайный Санта", font=serif(104, 600)); star(W / 2 + tw / 2 + 30 * S, 170 * S, 14 * S); star(W / 2 - tw / 2 - 34 * S, 250 * S, 9 * S)
# приз: эталон в арке
E = Image.open(et).convert("RGB"); ax0, ay0, aw, ah = int(300 * S), int(345 * S), int(480 * S), int(380 * S)
cw = 3500; ch = int(cw * ah / aw); E = E.crop((106, 2380 - ch // 2, 106 + cw, 2380 + ch // 2)).resize((aw, ah), Image.LANCZOS)
m = Image.new("L", (aw, ah)); md = ImageDraw.Draw(m); md.rectangle((0, aw // 2 if ah > aw // 2 else 0, aw, ah), fill=255); md.rounded_rectangle((0, 0, aw, ah), int(60 * S), fill=255)
im.paste(E, (ax0, ay0), m); d = ImageDraw.Draw(im)
d.rounded_rectangle((ax0 - 10 * S, ay0 - 10 * S, ax0 + aw + 10 * S, ay0 + ah + 10 * S), int(68 * S), outline=GOLD, width=int(2 * S))
center("Приз — ортопедическая подушка «Бабочка»", inter(25, True), 752 * S, INK)
center("в шёлковой наволочке", inter(25), 786 * S, SOFT)
# условия
items = [("Подпишитесь", "на наш аккаунт"), ("Поставьте лайк", "и сохраните этот пост"),
         ("Отметьте в комментарии", "того, кому тайно подарили бы уютный сон, и напишите почему"), ("Бонус-шанс:", "поделитесь постом в сторис")]
yy = 838 * S; x0 = 150 * S
for i, (b, t) in enumerate(items, 1):
    r = 24 * S; d.ellipse((x0, yy, x0 + 2 * r, yy + 2 * r), fill=(255, 255, 255), outline=GOLD, width=int(2 * S))
    f = inter(24, True); n = str(i); d.text((x0 + r - d.textlength(n, font=f) / 2, yy + r - 15 * S), n, font=f, fill=INK)
    tx = x0 + 2 * r + 24 * S; d.text((tx, yy + 2 * S), b, font=inter(29, True), fill=INK)
    words, line_, lines = t.split(), "", []
    for w_ in words:
        tt = (line_ + " " + w_).strip()
        if d.textlength(tt, font=inter(26)) < W - tx - 140 * S: line_ = tt
        else: lines.append(line_); line_ = w_
    lines.append(line_); ly = yy + 40 * S
    for ln in lines: d.text((tx, ly), ln, font=inter(26), fill=SOFT); ly += 32 * S
    yy = ly + 12 * S
d.line((W * 0.14, yy + 6 * S, W * 0.86, yy + 6 * S), fill=GOLD, width=int(2 * S)); star(W / 2, yy + 6 * S, 10 * S)
center("Каждую неделю до конца года — новые победители", inter(25, True), yy + 26 * S, INK)
center("Розыгрыш не связан с Instagram и не спонсируется им", inter(18), H - 40 * S, SOFT)
im.save(out)
