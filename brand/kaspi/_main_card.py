# Главная карточка Kaspi: исходная картинка НЕ меняется, только добавляются слои поверх.
# Добавляем: коробку ATARIA (из макетов граней), плашку «подарочная упаковка», лёгкие новогодние огни.
import sys, math, cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, '/home/user/Ataria/brand/kaspi'); from _box import render_box
SRC, OUT = sys.argv[1], sys.argv[2]
S = 1800                                   # итог 1800x1800 (исходник 900 → x2, оверлеи чёткие)
base = Image.open(SRC).convert('RGB').resize((S, S), Image.LANCZOS)
k = S / 900
GOLD = (226, 203, 146)
I = lambda w, s: ImageFont.truetype(f'/usr/share/fonts/opentype/inter/Inter-{w}.otf', s)

# --- 1. новогодние огни (боке) только на тёмной стене, мягко
fx = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(fx)
rng = np.random.default_rng(7)
spots = [(60, 330, 34), (130, 395, 18), (40, 445, 22), (820, 330, 30), (865, 400, 20), (780, 420, 14),
         (35, 60, 16), (880, 70, 22), (700, 380, 10), (210, 350, 12)]
for x, y, r in spots:
    x, y, r = x * k, y * k, r * k
    for rr, a in [(r, 26), (r * 0.7, 22), (r * 0.4, 20)]:
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=GOLD + (a,))
fx = fx.filter(ImageFilter.GaussianBlur(3 * k))
# искорки-звёздочки
sp = Image.new('RGBA', (S, S), (0, 0, 0, 0)); ds = ImageDraw.Draw(sp)
for x, y, r in [(95, 300, 9), (815, 290, 11), (165, 430, 6), (745, 455, 7), (860, 470, 5), (30, 390, 6)]:
    x, y, r = x * k, y * k, r * k
    ds.polygon([(x, y - r * 2.2), (x + r * .28, y - r * .28), (x + r * 2.2, y), (x + r * .28, y + r * .28),
                (x, y + r * 2.2), (x - r * .28, y + r * .28), (x - r * 2.2, y), (x - r * .28, y - r * .28)], fill=GOLD + (230,))
sp = sp.filter(ImageFilter.GaussianBlur(0.6 * k))
# снежинки-точки по верху
for _ in range(140):
    x, y = rng.uniform(0, 900), rng.uniform(0, 470)
    if 120 < x < 790 and 40 < y < 290: continue        # не трогаем заголовок
    r = rng.uniform(0.8, 2.2) * k
    ds.ellipse([x * k - r, y * k - r, x * k + r, y * k + r], fill=(255, 250, 240, int(rng.uniform(70, 160))))
img = Image.alpha_composite(base.convert('RGBA'), fx)
img = Image.alpha_composite(img, sp)

# --- 2. коробка спереди слева, лежит на кровати
L, a, ddx, ddy = int(480 * k), int(160 * k), int(68 * k), int(76 * k)
W, H = L + ddx + 4, a + ddy + 4
box, alpha = render_box(L, a, ddx, ddy, ddx, (W, H))
bx, by = int(-30 * k), int(652 * k)                      # чуть уходит за левый край — естественно
# тень на простыне
sh = Image.new('L', (S, S), 0); sd = ImageDraw.Draw(sh)
sd.polygon([(bx + 20 * k, by + ddy + a - 6 * k), (bx + L + ddx * .9, by + ddy + a - 30 * k),
            (bx + L + ddx + 60 * k, by + ddy + a + 18 * k), (bx + 30 * k, by + ddy + a + 40 * k)], fill=170)
sh = sh.filter(ImageFilter.GaussianBlur(22 * k))
img.paste((40, 34, 30, 255), (0, 0), sh)
bimg = Image.fromarray(cv2.cvtColor(box, cv2.COLOR_BGR2RGB))
bal = Image.fromarray((np.clip(alpha, 0, 1) * 255).astype(np.uint8))
img.paste(bimg, (bx, by), bal)

# --- 3. плашка
d = ImageDraw.Draw(img)
txt = 'В ПРЕМИАЛЬНОЙ ПОДАРОЧНОЙ КОРОБКЕ'
f = I('SemiBold', int(27 * k))
tw = d.textlength(txt, font=f)
cx, cy = S / 2, 330 * k
pad_x, ph = 34 * k, 62 * k
pl = Image.new('RGBA', (S, S), (0, 0, 0, 0)); pd = ImageDraw.Draw(pl)
pd.rounded_rectangle([cx - tw / 2 - pad_x, cy - ph / 2, cx + tw / 2 + pad_x, cy + ph / 2], radius=ph / 2,
                     fill=(18, 14, 12, 170), outline=GOLD + (255,), width=int(2 * k))
img = Image.alpha_composite(img, pl); d = ImageDraw.Draw(img)
d.text((cx, cy + 1 * k), txt, font=f, fill=GOLD, anchor='mm')
img.convert('RGB').save(OUT, quality=96)
