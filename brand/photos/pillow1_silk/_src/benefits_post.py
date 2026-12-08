"""Пост «4 пункта» (по референсу владельца) поверх готового кадра — без генерации.
python3 benefits_post.py photo.png out.png FONT_DIR"""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
src, out, FD = sys.argv[1:4]
P = Image.open(src).convert("RGB"); W, H = P.size
shift = int(H * 0.10)
# нарастить стену сверху на shift, низ (пустая простыня) обрезать
a = np.asarray(P).astype(np.float32); top = a[:150].mean(0)
ext = np.repeat(top[None], shift, 0) * np.linspace(1.01, 1.0, shift)[:, None, None]
ext = np.asarray(Image.fromarray(np.clip(ext, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(20))).astype(np.float32)
ext += np.random.default_rng(4).normal(0, 1.5, ext.shape)
im = Image.fromarray(np.clip(np.concatenate([ext, a], 0)[:H], 0, 255).astype(np.uint8))
d = ImageDraw.Draw(im); S = W / 1080
def serif(sz, w=600):
    f = ImageFont.truetype(f"{FD}/CormorantGaramond[wght].ttf", int(sz * S)); f.set_variation_by_axes([w]); return f
def inter(sz, bold=False):
    return ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-%s.otf" % ("Medium" if bold else "Regular"), int(sz * S))
INK = (112, 50, 64); GOLD = (176, 132, 74); SOFT = (128, 78, 88)
def center(t, f, y, col, sp=0):
    if sp:
        tw = sum(d.textlength(c, font=f) for c in t) + sp * S * (len(t) - 1); x = (W - tw) / 2
        for c in t: d.text((x, y), c, font=f, fill=col); x += d.textlength(c, font=f) + sp * S
    else:
        d.text(((W - d.textlength(t, font=f)) / 2, y), t, font=f, fill=col)
y = 46 * S
center("ATARIA", serif(26, 600), y, INK, 14); y += 44 * S
center("Почему «Бабочка» в шёлке?", serif(70, 600), y, INK); y += 96 * S
d.line((W * 0.12, y, W * 0.88, y), fill=GOLD, width=max(1, int(2 * S))); y += 24 * S
items = [("01", ["Эффект", "памяти"], "memory foam"),
         ("02", ["Два валика"], "13 и 11 см"),
         ("03", ["Шёлковая", "наволочка"], "гладкая ткань"),
         ("04", ["Съёмный", "чехол"], "можно стирать")]
cw = W * 0.84 / 4; x0 = W * 0.08; r = 26 * S
for i, (num, lines, sub) in enumerate(items):
    cx = x0 + cw * (i + 0.5)
    d.ellipse((cx - r, y, cx + r, y + 2 * r), fill=(255, 255, 255), outline=GOLD, width=max(1, int(2 * S)))
    f = inter(24, True); d.text((cx - d.textlength(num, font=f) / 2, y + r - 15 * S), num, font=f, fill=INK)
    yy = y + 2 * r + 12 * S
    for ln in lines:
        f = inter(25, True); d.text((cx - d.textlength(ln, font=f) / 2, yy), ln, font=f, fill=INK); yy += 31 * S
    f = inter(22); d.text((cx - d.textlength(sub, font=f) / 2, yy + 4 * S), sub, font=f, fill=SOFT)
    if i: d.line((x0 + cw * i, y + 4 * S, x0 + cw * i, y + 2 * r + 105 * S), fill=(200, 170, 160), width=max(1, int(1.5 * S)))
im.save(out)
