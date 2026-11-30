# Сборка постов ленты «премиум»: фото 4:5 -> 1080x1350, текст Montserrat поверх одного фото, знак ATARIA.
import sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
GEN, FONTS, ROOT = sys.argv[1], sys.argv[2], sys.argv[3]   # папка с исходниками, папка шрифтов, корень репо
OUT = os.path.join(ROOT, 'brand/instagram/7_Лента_премиум')
TEST = os.path.join(ROOT, 'brand/instagram/6_Лента_v2/Тест_премиум')
W, H = 1080, 1350
GOLD = (232, 192, 104)
F = lambda w, s: ImageFont.truetype(os.path.join(FONTS, f'Montserrat-{w}.ttf'), s)
znak = Image.open(os.path.join(ROOT, 'brand/logo/ataria_znak_white.png')).convert('RGBA')

def fit(p, raw=False):
    im = Image.open(p).convert('RGB'); r = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    l, t = (im.width - W) // 2, (im.height - H) // 2
    im = im.crop((l, t, l + W, t + H))
    return im if raw or os.path.basename(p).startswith('h') else grade(im)   # кадры Soul (h*) уже в нужном стиле

def grade(im, k=1.0):
    """Мягкая цветокоррекция под кадр №3: чуть приглушить цвет, приподнять тени, тёплый оттенок, лёгкое зерно."""
    import numpy as np
    a = np.asarray(im).astype(np.float32) / 255
    g = a.mean(axis=2, keepdims=True); a = g + (a - g) * (1 - .18 * k)          # насыщенность −18%
    a = .5 + (a - .5) * (1 - .12 * k)                                              # мягче контраст
    a = a * (1 - .04 * k) + .03 * k                                                # приподнятые тени
    a = a * np.array([1 + .02 * k, 1.0, 1 - .03 * k])                              # чуть теплее
    rng = np.random.default_rng(7); a = a + rng.normal(0, .012 * k, a.shape[:2])[..., None]
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype('uint8'))

def grad(im, top=True, h=650, a=0.72):
    g = Image.new('L', (1, h))
    for y in range(h):
        k = (1 - y / h) ** 1.6 if top else (y / h) ** 1.6
        g.putpixel((0, y), int(255 * a * k))
    g = g.resize((W, h)); dark = Image.new('RGB', (W, h), (18, 15, 12))
    im.paste(dark, (0, 0 if top else H - h), g)

def mark(im):
    z = znak.copy(); z.thumbnail((92, 92)); a = z.split()[3].point(lambda v: int(v * .85)); z.putalpha(a)
    im.paste(z, (W - 56 - z.width, H - 52 - z.height), z)

def wrap(d, text, font, maxw):
    out = []
    for para in text.split('\n'):
        line = ''
        for w in para.split(' '):
            t = (line + ' ' + w).strip()
            if d.textlength(t, font=font) <= maxw: line = t
            else: out.append(line); line = w
        out.append(line)
    return out

def shadow_text(im, xy, text, font, fill=(255, 255, 255), lh=1.1):
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
    d = ImageDraw.Draw(im); x, y = xy; step = int(font.size * lh)
    for i, ln in enumerate(text): ds.text((x, y + i * step + 3), ln, font=font, fill=(0, 0, 0, 120))
    sh = sh.filter(ImageFilter.GaussianBlur(10)); im.paste(sh, (0, 0), sh)
    for i, ln in enumerate(text): d.text((x, y + i * step), ln, font=font, fill=fill)
    return y + len(text) * step

def block(im, label, title, body, where='top'):
    d = ImageDraw.Draw(im); X, MW = 72, W - 144
    fl, ft, fb = F('ExtraBold', 26), F('Black', 78), F('Bold', 34)
    tl = wrap(d, title.upper(), ft, MW); bl = wrap(d, body, fb, MW) if body else []
    hgt = 26 + 22 + len(tl) * int(78 * 1.04) + (24 + len(bl) * int(34 * 1.38) if bl else 0)
    y = 104 if where == 'top' else H - 120 - hgt
    if label: d.text((X, y), label, font=fl, fill=GOLD, spacing=0); y += 26 + 22
    y = shadow_text(im, (X, y), tl, ft, lh=1.04)
    if bl: shadow_text(im, (X, y + 24), bl, fb, fill=(245, 240, 232), lh=1.38)

def save(im, name):
    mark(im); im.save(os.path.join(OUT, name), quality=92, subsampling=0)

os.makedirs(os.path.join(OUT, 'Посты'), exist_ok=True); os.makedirs(os.path.join(OUT, 'Карусель_Баурсаки'), exist_ok=True)
G = lambda n: os.path.join(GEN, n)
# --- лента (номер = позиция в сетке, слева направо, сверху вниз)
for n, src in [('01_мама_и_сын_тесто', G('h1.png')), ('03_чай', f'{TEST}/02.jpg'), ('05_комбайн', os.path.join(OUT, '_src/04_комбайн_исправлен.jpg')),
               ('08_лепёшка', f'{TEST}/01.jpg'), ('04_казы', G('f4.png')), ('07_ужин_Алматы', G('f6.png')),
               ('09_манты', G('f9.png'))]:
    save(fit(src), f'Посты/{n}.jpg')
im = fit(G('f8.png')); grad(im, True, 620, .55)
block(im, 'СОВЕТ', 'Муку — через сито', 'Тесто получится мягче и воздушнее.\nДве минуты — а разница на весь дастархан.')
save(im, 'Посты/06_совет_мука.jpg')
# --- карусель «Баурсаки»
C = 'Карусель_Баурсаки/'
im = fit(G('c1.png'), raw=True); grad(im, True, 700, .6)   # обложка — в прежнем стиле, без цветокоррекции (решение владельца)
block(im, 'РЕЦЕПТ', 'Баурсаки\nкак у апы', 'Пышные, на молоке.\nСохраните, чтобы не потерять →'); save(im, C + '01.jpg')
im = fit(G('c2.png')); grad(im, True, 640, .55)
block(im, 'ШАГ 1 · ПРОДУКТЫ', 'Что нужно', '500 г муки · 250 мл тёплого молока\n1 яйцо · 7 г сухих дрожжей\n1 ст. л. сахара · 1 ч. л. соли\n30 г сливочного масла'); save(im, C + '02.jpg')
im = fit(G('c3.png')); grad(im, True, 640, .65)
block(im, 'ШАГ 2', 'Тесто месит ATARIA', 'Крюк, скорость 1–2, 8–10 минут. Тесто мягкое и не липнет к рукам.'); save(im, C + '03.jpg')
im = fit(G('c4.png')); grad(im, True, 640, .65)
block(im, 'ШАГ 3', 'Подъём и нарезка', 'Час в тепле под полотенцем. Раскатать в 1 см, нарезать квадратами.'); save(im, C + '04.jpg')
im = fit(G('c5.png')); grad(im, True, 640, .6)
block(im, 'ШАГ 4', 'В горячий казан', 'Масло хорошо разогреть. 1–2 минуты до золотого цвета, переворачивая.'); save(im, C + '05.jpg')
# финальный слайд — фото c1 сильно затемнено, текст по центру (одно фото, без деления)
im = fit(G('c1.png')).filter(ImageFilter.GaussianBlur(14)); im = Image.blend(im, Image.new('RGB', (W, H), (18, 15, 12)), .62)
d = ImageDraw.Draw(im); z = znak.copy(); z.thumbnail((220, 220)); im.paste(z, ((W - z.width) // 2, 330), z)
for i, (t, f, c) in enumerate([('ПРИГОТОВИЛИ?', F('Black', 72), (255, 255, 255)),
                                ('Отметьте @ataria.kz —', F('Bold', 36), (240, 235, 226)),
                                ('покажем ваши баурсаки в сторис', F('Bold', 36), (240, 235, 226)),
                                ('ATARIA · ДОМ, ГДЕ ВКУСНО', F('ExtraBold', 26), GOLD)]):
    y = [620, 730, 780, 900][i]; d.text(((W - d.textlength(t, font=f)) / 2, y), t, font=f, fill=c)
im.save(os.path.join(OUT, C + '06.jpg'), quality=92, subsampling=0)
# --- превью сетки
order = ['01_мама_и_сын_тесто', None, '03_чай', '04_казы', '05_комбайн', '06_совет_мука', '07_ужин_Алматы', '08_лепёшка', '09_манты']
tw, th, gap = 360, 450, 6; sheet = Image.new('RGB', (tw * 3 + gap * 2, th * 3 + gap * 2), (255, 255, 255))
for i, n in enumerate(order):
    p = os.path.join(OUT, 'Карусель_Баурсаки/01.jpg' if n is None else f'Посты/{n}.jpg')
    sheet.paste(Image.open(p).resize((tw, th)), ((tw + gap) * (i % 3), (th + gap) * (i // 3)))
sheet.save(os.path.join(OUT, '_превью_ленты.jpg'), quality=88)
cs = Image.new('RGB', (tw * 3 + gap * 2, th * 2 + gap), (255, 255, 255))
for i in range(6): cs.paste(Image.open(os.path.join(OUT, f'{C}0{i+1}.jpg')).resize((tw, th)), ((tw + gap) * (i % 3), (th + gap) * (i // 3)))
cs.save(os.path.join(OUT, '_превью_карусели.jpg'), quality=88)
