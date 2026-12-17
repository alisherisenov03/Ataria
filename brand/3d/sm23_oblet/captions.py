# Подписи и логотип поверх кадров Blender → готовые кадры для ffmpeg.
#   python captions.py IN_DIR OUT_DIR
# Шрифт: Tenor Sans (как в изумрудной серии), заглавные с разрядкой; логотип — официальный SVG, растеризованный в tex/logo_white.png.
import os, sys, math
from PIL import Image, ImageDraw, ImageFont
from timeline import CAPTIONS, LOGO, FRAMES

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "../../product/sm23/kaspi_cards/v4_новый_год/_src/fonts")
TENOR = os.path.join(FONTS, "TenorSans.ttf")
BEIGE = (244, 241, 236)
FADE = 8

def alpha_at(f, a, b):
    if f < a or f > b: return 0.0
    k = min((f - a) / FADE, (b - f) / FADE, 1.0)
    return 0.5 - 0.5 * math.cos(math.pi * max(0.0, k))

def tracked(draw, text, font, track):
    # ширина строки с разрядкой
    w = 0
    for ch in text: w += draw.textlength(ch, font=font) + track
    return w - track

def draw_text(layer, text, cy, size, track_em, alpha, rise):
    d = ImageDraw.Draw(layer)
    font = ImageFont.truetype(TENOR, size)
    track = size * track_em
    w = tracked(d, text, font, track)
    x = (layer.width - w) / 2; y = cy - size / 2 + rise
    col = (*BEIGE, int(255 * alpha))
    for ch in text:
        d.text((x, y), ch, font=font, fill=col); x += d.textlength(ch, font=font) + track
    # тонкая линия под подписью
    lw = layer.width * 0.06; ly = y + size * 1.55
    d.line([(layer.width / 2 - lw / 2, ly), (layer.width / 2 + lw / 2, ly)], fill=(*BEIGE, int(180 * alpha)), width=max(1, layer.width // 900))

def main(src, dst):
    os.makedirs(dst, exist_ok=True)
    logo = Image.open(os.path.join(HERE, "tex/logo_white.png")).convert("RGBA")
    logo = logo.crop(logo.getbbox())
    for f in range(1, FRAMES + 1):
        p = os.path.join(src, f"f{f:04d}.png")
        if not os.path.exists(p): continue
        im = Image.open(p).convert("RGBA"); W, H = im.size
        layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
        final = f >= LOGO[0]
        for a, b, text in CAPTIONS:
            al = alpha_at(f, a, b)
            if al <= 0: continue
            rise = (1 - al) * H * 0.006
            cy = H * (0.165 if final else (0.90 if text.startswith("Крюк") else 0.115))
            draw_text(layer, text.upper(), cy, int(W * 0.034), 0.22, al, rise)
        al = alpha_at(f, LOGO[0], LOGO[1] + FADE)
        if al > 0:
            lw = int(W * 0.32); lg = logo.resize((lw, int(logo.height * lw / logo.width)), Image.LANCZOS)
            a = lg.split()[3].point(lambda v: int(v * al)); lg.putalpha(a)
            layer.alpha_composite(lg, (int((W - lw) / 2), int(H * 0.085)))
        im.alpha_composite(layer)
        im.convert("RGB").save(os.path.join(dst, f"f{f:04d}.png"))
    print("captions done", dst)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
