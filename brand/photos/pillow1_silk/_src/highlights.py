"""Серия сторис для актуального «Шёлковая «Бабочка»» — без генерации, из одобренных кадров.
python3 highlights.py FONT_DIR OUT_DIR"""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FD, OUT = sys.argv[1:3]
G = '/home/user/Ataria/brand/photos/pillow1_silk/gen/'
ET = Image.open(G + 'silk_39_pillow_etalon_4k_natural.png').convert('RGB')
HER_EYES = Image.open(G + 'silk_45_bed_eyecontact_4k_labels_v3.png').convert('RGB')
HER_SLEEP = Image.open(G + 'silk_41_santa_bed_4k_labels.png').convert('RGB')
W, H = 2160, 3840
CREAM = (248, 232, 228); GOLD = (214, 176, 120); ROSE = (233, 196, 200); INK = (112, 50, 64)
def serif(sz, w=600, it=False):
    f = ImageFont.truetype(f"{FD}/CormorantGaramond{'-Italic' if it else ''}[wght].ttf", sz); f.set_variation_by_axes([w]); return f
def inter(sz, b=False): return ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-%s.otf" % ("Medium" if b else "Light"), sz)
def background():
    y = np.linspace(0, 1, H)[:, None]; x = np.linspace(0, 1, W)[None, :]
    top = np.array([122, 63, 74]); bot = np.array([66, 32, 42])
    g = top[None, None] * (1 - y[..., None]) + bot[None, None] * y[..., None]
    r = np.sqrt((x - 0.5) ** 2 + (y - 0.45) ** 2)[..., None]; g = g * (1.08 - 0.3 * np.clip(r, 0, 1))
    bg = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8))
    sh = Image.new("L", (W, H), 0); sd = ImageDraw.Draw(sh)
    for x0, w0, a in [(-500, 300, 36), (600, 200, 24), (1700, 360, 30)]:
        sd.polygon([(x0, H), (x0 + w0, H), (x0 + w0 + 1800, 0), (x0 + 1800, 0)], fill=a)
    return Image.composite(Image.new("RGB", (W, H), (230, 190, 196)), bg, sh.filter(ImageFilter.GaussianBlur(160)))
def center(d, t, f, y, col):
    d.text(((W - d.textlength(t, font=f)) / 2, y), t, font=f, fill=col)
def header(d, n, total):
    f = serif(44, 600); t = "A T A R I A"; center(d, t, f, 330, ROSE)
    pass  # счётчик слайдов убран по просьбе владельца
def titles(d, t1, t2, y=440):
    center(d, t1, serif(150, 600), y, CREAM)
    if t2: center(d, t2, serif(112, 500, True), y + 175, GOLD)
def arch(bg, img, box, crop):
    x0, y0, x1, y1 = box; aw, ah = x1 - x0, y1 - y0
    cx0, cy0, cx1, cy1 = crop; cw = cx1 - cx0; ch = int(cw * ah / aw); cy0 = cy0; cy1 = cy0 + ch
    E = img.crop((cx0, cy0, cx1, cy1)).resize((aw, ah), Image.LANCZOS)
    m = Image.new("L", (aw, ah), 0); md = ImageDraw.Draw(m); md.rectangle((0, aw // 2, aw, ah), fill=255); md.ellipse((0, 0, aw, aw), fill=255)
    sh = Image.new("L", (W, H), 0); sh.paste(m, (x0 + 24, y0 + 44)); sh = sh.filter(ImageFilter.GaussianBlur(44))
    bg = Image.composite(Image.new("RGB", (W, H), (36, 16, 22)), bg, sh.point(lambda v: v * 0.55)); bg.paste(E, (x0, y0), m)
    d = ImageDraw.Draw(bg); o = 24
    d.arc((x0 - o, y0 - o, x1 + o, y0 + aw + o), 180, 360, fill=GOLD, width=5)
    d.line((x0 - o, y0 + aw // 2, x0 - o, y1 + o), fill=GOLD, width=5); d.line((x1 + o, y0 + aw // 2, x1 + o, y1 + o), fill=GOLD, width=5)
    d.line((x0 - o, y1 + o, x1 + o, y1 + o), fill=GOLD, width=5); return bg
def circle(bg, img, c, R, src, sr, label=None):
    cx, cy = c; sx, sy = src
    f = img.crop((sx - sr, sy - sr, sx + sr, sy + sr)).resize((2 * R, 2 * R), Image.LANCZOS)
    cm = Image.new("L", (2 * R, 2 * R), 0); ImageDraw.Draw(cm).ellipse((0, 0, 2 * R - 1, 2 * R - 1), fill=255)
    bg.paste(f, (cx - R, cy - R), cm); d = ImageDraw.Draw(bg)
    d.ellipse((cx - R, cy - R, cx + R, cy + R), outline=CREAM, width=12)
    d.ellipse((cx - R - 16, cy - R - 16, cx + R + 16, cy + R + 16), outline=GOLD, width=4)
    if label:
        fl = inter(50, True); d.text((cx - d.textlength(label, font=fl) / 2, cy + R + 50), label, font=fl, fill=CREAM)
    return bg
def bullets(d, items, y, x=200, size=70, gap=48):
    for t in items:
        d.ellipse((x, y + size * 0.4, x + 26, y + size * 0.4 + 26), fill=GOLD)
        lines = wrap(d, t, inter(size), W - x - 240)
        for ln in lines:
            d.text((x + 60, y), ln, font=inter(size), fill=CREAM); y += int(size * 1.3)
        y += gap
    return y
def wrap(d, t, f, maxw):
    out, cur = [], ""
    for w in t.split():
        test = (cur + " " + w).strip()
        if d.textlength(test, font=f) <= maxw: cur = test
        else: out.append(cur); cur = w
    out.append(cur); return out
slides = []
TOTAL = 7
# 1 обложка
bg = background(); d = ImageDraw.Draw(bg); header(d, 1, TOTAL)
titles(d, "Шёлковая", "«Бабочка»", 470)
bg = arch(bg, HER_EYES, (330, 900, 1830, 2900), (300, 459, 3412, 0)); d = ImageDraw.Draw(bg)
center(d, "всё о подушке и шёлковой наволочке", serif(76, 500, True), 3020, ROSE)
center(d, "нажимайте, чтобы листать  →", inter(46), 3180, (210, 170, 176)); slides.append(bg)
# 2 форма
bg = background(); d = ImageDraw.Draw(bg); header(d, 2, TOTAL); titles(d, "Форма", "«Бабочка»")
bg = arch(bg, ET, (330, 900, 1830, 2400), (150, 820, 3560, 0)); d = ImageDraw.Draw(bg)
bullets(d, ["Ортопедическая подушка", "Размер 61 × 40 см", "Крылья по углам и плавные изгибы по бокам"], 2560); slides.append(bg)
def fullbleed(img):
    P = img.resize((W, H), Image.LANCZOS)
    a = np.zeros((H, W), np.float32); y = np.arange(H)[:, None] / H
    a = np.clip((0.30 - y) / 0.30, 0, 1) ** 1.3 * 0.78 + np.clip((y - 0.62) / 0.38, 0, 1) ** 1.2 * 0.85
    a = np.repeat(a, W, 1)
    dark = Image.new("RGB", (W, H), (50, 22, 30))
    return Image.composite(dark, P, Image.fromarray((a * 255).astype(np.uint8)))
def dim(d, x, y0, y1, label, side):
    d.line((x, y0, x, y1), fill=GOLD, width=5)
    for yy in (y0, y1): d.line((x - 26, yy, x + 26, yy), fill=GOLD, width=5)
    f = inter(78, True); tw = d.textlength(label, font=f)
    tx = min(max(x - tw / 2, 60), W - 60 - tw)
    d.text((tx, y0 - 120), label, font=f, fill=CREAM)
DET = {k: Image.open(G + f) .convert('RGB') for k, f in [('rol', 'det_rollers_lab.png'), ('mem', 'det_memory_v2.png'), ('zip', 'det_zipper_v2.png'), ('btn', 'det_button.png')]}
k = W / 3072
# 3 валики
bg = fullbleed(DET['rol']); d = ImageDraw.Draw(bg); header(d, 3, TOTAL); titles(d, "Два валика", "разной высоты")
dim(d, int(230 * k), int(2285 * k), int(3470 * k), "13 см", "r")
dim(d, int(2890 * k), int(2375 * k), int(3470 * k), "11 см", "l")
bullets(d, ["Высокий и низкий валик в одной подушке"], 2800); slides.append(bg)
# 4 эффект памяти
bg = fullbleed(DET['mem']); d = ImageDraw.Draw(bg); header(d, 4, TOTAL); titles(d, "Эффект памяти", "memory foam")
bullets(d, ["Упругая пена с эффектом памяти", "Мягко поддаётся под рукой", "Четыре мягкие круглые выемки"], 2880, size=64, gap=34); slides.append(bg)
# 5 наволочка
bg = fullbleed(DET['zip']); d = ImageDraw.Draw(bg); header(d, 5, TOTAL); titles(d, "Шёлковая", "наволочка")
bullets(d, ["Гладкий шёлк, сидит плотно по форме", "Снимается полностью: молния по центру", "Можно стирать"], 3110, size=60, gap=26); slides.append(bg)
# 6 детали
bg = fullbleed(DET['btn']); d = ImageDraw.Draw(bg); header(d, 6, TOTAL); titles(d, "Детали", None)
bullets(d, ["Белая кнопка в центре", "Ровные аккуратные швы", "Фирменная бирка ATARIA"], 2700); slides.append(bg)
# 7 заказ: подушка в круге + свободное место под стикер-ссылку
bg = background(); d = ImageDraw.Draw(bg); header(d, 7, TOTAL); titles(d, "Как заказать", None)
bg = circle(bg, ET, (W // 2, 1400), 560, (1860, 2380), 1830); d = ImageDraw.Draw(bg)
center(d, "Нажмите на ссылку ниже", inter(68, True), 2190, CREAM)
center(d, "ответим и поможем оформить заказ", serif(70, 500, True), 2300, ROSE)
# стрелка вниз к месту стикера
ax, ay = W // 2, 2470
d.line((ax, ay, ax, ay + 130), fill=GOLD, width=5); d.line((ax - 34, ay + 96, ax, ay + 132), fill=GOLD, width=5); d.line((ax + 34, ay + 96, ax, ay + 132), fill=GOLD, width=5)
# зона ~2650–2950 оставлена пустой — сюда ставится стикер «Ссылка» в Instagram
slides.append(bg)
for i, s in enumerate(slides, 1):
    s.save(f"{OUT}/story_{i:02d}.png"); s.convert('RGB').resize((1080, 1920), Image.LANCZOS).save(f"{OUT}/story_{i:02d}_1080x1920.jpg", quality=95)
# обложка актуального: подушка в круге, золотое кольцо, без текста
C = 1080; cv = background().resize((C, int(C * H / W))).crop((0, 300, C, 300 + C))
R = 430; side = 3300; cx0, cy0 = 1856 - side // 2, 2250 - side // 2
p = ET.crop((cx0, cy0, cx0 + side, cy0 + side)).resize((2 * R, 2 * R), Image.LANCZOS)
pm = Image.new("L", (2 * R, 2 * R), 0); ImageDraw.Draw(pm).ellipse((0, 0, 2 * R - 1, 2 * R - 1), fill=255)
cv.paste(p, (C // 2 - R, C // 2 - R), pm); dd = ImageDraw.Draw(cv)
dd.ellipse((C // 2 - R, C // 2 - R, C // 2 + R, C // 2 + R), outline=CREAM, width=8)
dd.ellipse((C // 2 - R - 14, C // 2 - R - 14, C // 2 + R + 14, C // 2 + R + 14), outline=GOLD, width=4)
cv.save(f"{OUT}/highlight_cover_1080.png")
