# Текстура дисплея «00:30» (как на фото refs/24_display_on_0030.jpg) поверх display3.png из модели v3:
# окно подсветки то же, цифры перерисованы семисегментными, кнопки TIME + − остаются с оригинальной текстуры.
import os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "../../../guide/tools/3d/v3/display3.png")
OUT = os.path.join(HERE, "tex/display_0030.png")

im = Image.open(SRC).convert("RGB")
S = 4  # рисуем в 4x и уменьшаем: гладкие края сегментов
big = im.resize((im.width * S, im.height * S), Image.LANCZOS)
d = ImageDraw.Draw(big)
X0, X1, Y0, Y1 = 90, 1310, 130, 560
BG, FG = (88, 76, 226), (214, 208, 255)
d.rectangle([X0 * S, Y0 * S, X1 * S, Y1 * S], fill=BG)

H = 330; W = 165; T = 30; G = 7; SL = 0.10  # высота цифры, ширина, толщина сегмента, зазор, наклон
SEG = {"0": "abcdef", "3": "abcdg"}

def seg_poly(x, y, name):
    # координаты сегмента в системе цифры (0,0 — левый верх), с наклоном вправо
    h2 = H / 2
    horiz = {"a": (0, 0), "g": (0, h2), "d": (0, H)}
    vert = {"f": (0, 0), "b": (W, 0), "e": (0, h2), "c": (W, h2)}
    if name in horiz:
        sx, sy = horiz[name]
        pts = [(sx + G, sy), (sx + G + T / 2, sy - T / 2), (sx + W - G - T / 2, sy - T / 2), (sx + W - G, sy),
               (sx + W - G - T / 2, sy + T / 2), (sx + G + T / 2, sy + T / 2)]
    else:
        sx, sy = vert[name]
        pts = [(sx, sy + G), (sx + T / 2, sy + G + T / 2), (sx + T / 2, sy + h2 - G - T / 2), (sx, sy + h2 - G),
               (sx - T / 2, sy + h2 - G - T / 2), (sx - T / 2, sy + G + T / 2)]
    return [((x + px + SL * (H - py)) * S, (y + py) * S) for px, py in pts]

def digit(x, y, ch):
    for s in SEG[ch]:
        poly = seg_poly(x, y, s)
        d.polygon(poly, outline=FG, width=int(5 * S))  # контурные сегменты, как на настоящем дисплее

y = (Y0 + Y1) / 2 - H / 2
xs = [205, 425, 735, 955]
for x, ch in zip(xs, "0030"):
    digit(x, y, ch)
for cy in (y + H * 0.32, y + H * 0.68):  # двоеточие
    cx = 655 + SL * (H - (cy - y))
    d.ellipse([(cx - 13) * S, (cy - 13) * S, (cx + 13) * S, (cy + 13) * S], fill=FG)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
big.resize(im.size, Image.LANCZOS).save(OUT)
print("saved", OUT)
