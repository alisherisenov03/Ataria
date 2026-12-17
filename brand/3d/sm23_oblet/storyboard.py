# Раскадровка-лист: ключевые кадры с таймкодом и описанием.
#   python storyboard.py COMP_DIR OUT.jpg
import os, sys
from PIL import Image, ImageDraw, ImageFont
from timeline import FPS

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "../../product/sm23/kaspi_cards/v4_новый_год/_src/fonts")
PANELS = [
    (1, "Hero: общий план, 3/4 со стороны чаши"),
    (80, "Медленный наезд"),
    (130, "Облёт: панель управления"),
    (190, "Облёт: сзади"),
    (290, "Разбор: голова уходит вверх"),
    (324, "Разбор целиком"),
    (360, "Мотор крупно"),
    (408, "Торец мотора"),
    (456, "Редуктор"),
    (504, "Чаша 7 л"),
    (552, "Насадки"),
    (596, "Сборка"),
    (690, "Финал: логотип + гарантия"),
]

def main(src, out):
    tw = 270; th = 480; cols = 7; pad = 18; lab = 64
    rows = (len(PANELS) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + lab + pad) + pad + 70), (16, 20, 18))
    d = ImageDraw.Draw(sheet)
    ft = ImageFont.truetype(os.path.join(FONTS, "TenorSans.ttf"), 30)
    fs = ImageFont.truetype(os.path.join(FONTS, "Manrope-Medium.ttf"), 15)
    d.text((pad, 20), "ATARIA AT-SM23 · облёт и разбор · раскадровка (черновик)", font=ft, fill=(244, 241, 236))
    for i, (f, txt) in enumerate(PANELS):
        p = os.path.join(src, f"f{f:04d}.png")
        if not os.path.exists(p): continue
        x = pad + (i % cols) * (tw + pad); y = 70 + pad + (i // cols) * (th + lab + pad)
        sheet.paste(Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS), (x, y))
        s = (f - 1) / FPS
        d.text((x, y + th + 8), f"{s:4.1f} с · кадр {f}", font=fs, fill=(168, 133, 79))
        d.text((x, y + th + 30), txt, font=fs, fill=(230, 226, 220))
    sheet.save(out, quality=90); print("saved", out)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
