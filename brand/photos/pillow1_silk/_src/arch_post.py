"""Креативный пост «Почему «Бабочка» в шёлке?»: тёмный фон пыльной розы, эталон в арке, героиня в медальоне, 4 пункта.
Без генерации — только одобренные кадры. python3 arch_post.py etalon.png heroine.png out.png FONT_DIR"""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
et, her, out, FD = sys.argv[1:5]
W, H = 2160, 2700
# фон: градиент + мягкие «атласные» блики
y = np.linspace(0, 1, H)[:, None]; x = np.linspace(0, 1, W)[None, :]
top = np.array([122, 63, 74]); bot = np.array([70, 34, 44])
g = top[None, None] * (1 - y[..., None]) + bot[None, None] * y[..., None]
r = np.sqrt((x - 0.5) ** 2 + (y - 0.42) ** 2)[..., None]
g = g * (1.08 - 0.35 * np.clip(r, 0, 1))
bg = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8))
sheen = Image.new("L", (W, H), 0); sd = ImageDraw.Draw(sheen)
for k, (x0, w0, a) in enumerate([(-300, 260, 38), (500, 180, 26), (1500, 320, 30)]):
    sd.polygon([(x0, H), (x0 + w0, H), (x0 + w0 + 1400, 0), (x0 + 1400, 0)], fill=a)
sheen = sheen.filter(ImageFilter.GaussianBlur(140))
bg = Image.composite(Image.new("RGB", (W, H), (230, 190, 196)), bg, sheen)
d = ImageDraw.Draw(bg)
def serif(sz, w=600, it=False):
    f = ImageFont.truetype(f"{FD}/CormorantGaramond{'-Italic' if it else ''}[wght].ttf", sz); f.set_variation_by_axes([w]); return f
def inter(sz, b=False): return ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-%s.otf" % ("Medium" if b else "Light"), sz)
CREAM = (248, 232, 228); GOLD = (214, 176, 120); ROSE = (233, 196, 200)
def center(t, f, yy, col, sp=0):
    if sp:
        tw = sum(d.textlength(c, font=f) for c in t) + sp * (len(t) - 1); xx = (W - tw) / 2
        for c in t: d.text((xx, yy), c, font=f, fill=col); xx += d.textlength(c, font=f) + sp
    else: d.text(((W - d.textlength(t, font=f)) / 2, yy), t, font=f, fill=col)
center("A T A R I A", serif(46, 600), 110, ROSE)
center("Почему «Бабочка»", serif(150, 600), 190, CREAM)
center("в шёлке?", serif(150, 500, True), 350, GOLD)
# арка с эталоном
ax0, ay0, ax1, ay1 = 250, 600, 1910, 2230
E = Image.open(et).convert("RGB"); aw, ah = ax1 - ax0, ay1 - ay0
cy0, cy1 = 820, 4400; cw = int((cy1 - cy0) * aw / ah); cx0 = (E.width - cw) // 2
E = E.crop((cx0, cy0, cx0 + cw, cy1)).resize((aw, ah), Image.LANCZOS)
m = Image.new("L", (aw, ah), 0); md = ImageDraw.Draw(m)
md.rectangle((0, aw // 2, aw, ah), fill=255); md.ellipse((0, 0, aw, aw), fill=255)
sh = Image.new("L", (W, H), 0); sh.paste(m, (ax0 + 20, ay0 + 40)); sh = sh.filter(ImageFilter.GaussianBlur(40))
bg = Image.composite(Image.new("RGB", (W, H), (40, 18, 24)), bg, sh.point(lambda v: v * 0.55))
bg.paste(E, (ax0, ay0), m); d = ImageDraw.Draw(bg)
o = 22
d.arc((ax0 - o, ay0 - o, ax1 + o, ay0 + aw + o), 180, 360, fill=GOLD, width=4)
d.line((ax0 - o, ay0 + aw // 2, ax0 - o, ay1 + o), fill=GOLD, width=4); d.line((ax1 + o, ay0 + aw // 2, ax1 + o, ay1 + o), fill=GOLD, width=4)
d.line((ax0 - o, ay1 + o, ax1 + o, ay1 + o), fill=GOLD, width=4)
# медальон с героиней
Hh = Image.open(her).convert("RGB"); R = 230; mcx, mcy = 1830, 820
fx, fy, fr = 1800, 2235, 330
face = Hh.crop((fx - fr, fy - fr, fx + fr, fy + fr)).resize((2 * R, 2 * R), Image.LANCZOS)
cm = Image.new("L", (2 * R, 2 * R), 0); ImageDraw.Draw(cm).ellipse((0, 0, 2 * R - 1, 2 * R - 1), fill=255)
bg.paste(face, (mcx - R, mcy - R), cm); d = ImageDraw.Draw(bg)
d.ellipse((mcx - R, mcy - R, mcx + R, mcy + R), outline=CREAM, width=12)
d.ellipse((mcx - R - 14, mcy - R - 14, mcx + R + 14, mcy + R + 14), outline=GOLD, width=4)
# 4 пункта
items = [("01", "Эффект памяти", "memory foam"), ("02", "Два валика", "13 и 11 см"),
         ("03", "Шёлковая наволочка", "гладкая ткань"), ("04", "Съёмный чехол", "можно стирать")]
y0 = 2330; cw4 = (W - 160) / 4; rr = 46
for i, (n, t, s) in enumerate(items):
    cx = 80 + cw4 * (i + 0.5)
    d.ellipse((cx - rr, y0, cx + rr, y0 + 2 * rr), fill=CREAM)
    f = inter(40, True); d.text((cx - d.textlength(n, font=f) / 2, y0 + rr - 24), n, font=f, fill=(112, 50, 64))
    words = t.split(" "); lines = [t] if d.textlength(t, font=inter(44, True)) < cw4 - 40 else [" ".join(words[:1]), " ".join(words[1:])]
    yy = y0 + 2 * rr + 26
    for ln in lines:
        f = inter(44, True); d.text((cx - d.textlength(ln, font=f) / 2, yy), ln, font=f, fill=CREAM); yy += 54
    f = inter(36); d.text((cx - d.textlength(s, font=f) / 2, yy + 6), s, font=f, fill=ROSE)
    if i: d.line((80 + cw4 * i, y0 + 10, 80 + cw4 * i, y0 + 290), fill=(160, 110, 118), width=2)
bg.save(out)
