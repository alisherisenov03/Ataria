# Чёрная пятница v2 — сетка макетов. Поля M=64, единая иерархия: метка → заголовок → подзаголовок; низ: цена + WhatsApp.
import sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
SRC, FONTS, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
F = lambda w, s: ImageFont.truetype(os.path.join(FONTS, f'Montserrat-{w}.ttf'), int(s))
RED, GOLD, WA, WHITE = (230, 35, 45), (240, 196, 105), (37, 211, 102), (255, 255, 255)
PRICE, OLD, PHONE = '116 990 ₸', '129 990 ₸', '+7 700 110 49 70'

def fit(p, W, H, ay=.5):
    im = Image.open(p).convert('RGB'); r = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    l = (im.width - W) // 2; t = int((im.height - H) * ay); return im.crop((l, t, l + W, t + H))

def contain(p, W, H):   # квадрат: вписать 4:5 по высоте, бока — продолжение фона (размытие) с мягкой склейкой
    src = Image.open(p).convert('RGB'); r = H / src.height; fg = src.resize((round(src.width * r), H), Image.LANCZOS)
    bg = fit(p, W, H).filter(ImageFilter.GaussianBlur(40)); bg = Image.blend(bg, Image.new('RGB', (W, H), (4, 3, 3)), .35)
    x = (W - fg.width) // 2; m = Image.new('L', fg.size, 255); d = ImageDraw.Draw(m); fw = 60
    for i in range(fw): v = int(255 * i / fw); d.line((i, 0, i, H), fill=v); d.line((fg.width - 1 - i, 0, fg.width - 1 - i, H), fill=v)
    bg.paste(fg, (x, 0), m); return bg

def fade(im, y0, y1, a, top=True):   # плавное затемнение полосы y0..y1
    W = im.width; h = y1 - y0; g = Image.new('L', (1, h))
    for y in range(h):
        k = (1 - y / h) if top else (y / h); g.putpixel((0, y), int(255 * a * (k ** 1.4)))
    im.paste(Image.new('RGB', (W, h), (6, 4, 4)), (0, y0), g.resize((W, h)))

def spaced(d, xy, t, f, fill, sp=.12, anchor='ls'):
    x, y = xy; tr = f.size * sp
    if anchor[0] == 'r': x -= sum(d.textlength(c, font=f) for c in t) + tr * (len(t) - 1)
    for c in t: d.text((x, y), c, font=f, fill=fill, anchor='l' + anchor[1]); x += d.textlength(c, font=f) + tr

def tag(d, x, y, t, s):   # красная метка
    f = F('ExtraBold', 24 * s); w = sum(d.textlength(c, font=f) for c in t) + f.size * .14 * (len(t) - 1)
    h = 46 * s; d.rounded_rectangle((x, y, x + w + 36 * s, y + h), radius=6 * s, fill=RED); spaced(d, (x + 18 * s, y + h / 2), t, f, WHITE, .14, 'lm')
    return y + h

def bottom(im, s, M, mb=None):   # нижний блок одинаковый на всех слайдах
    W, H = im.size; mb = mb or M; fade(im, H - int(330 * s) - (mb - M), H, .92, False); d = ImageDraw.Draw(im)
    y = H - mb
    f1 = F('Black', 84 * s); d.text((M, y - 70 * s), PRICE, font=f1, fill=WHITE, anchor='ls')
    pw = d.textlength(PRICE, font=f1); fo = F('SemiBold', 32 * s)
    d.text((M + pw + 22 * s, y - 76 * s), OLD, font=fo, fill=(170, 170, 170), anchor='ls')
    bb = d.textbbox((M + pw + 22 * s, y - 76 * s), OLD, font=fo, anchor='ls'); d.line((bb[0] - 2, (bb[1] + bb[3]) / 2 + 2 * s, bb[2] + 2, (bb[1] + bb[3]) / 2 + 2 * s), fill=RED, width=int(4 * s))
    h = 64 * s; fp = F('ExtraBold', 28 * s); t = '−10% в WhatsApp · до 2 декабря'
    d.rounded_rectangle((M, y - h + 4 * s, W - M, y + 4 * s), radius=h / 2, fill=WA); d.text((W / 2, y - h / 2 + 4 * s), t, font=fp, fill=WHITE, anchor='mm')

def head(im, s, M, label, title, sub=None, size=110, top=None):
    d = ImageDraw.Draw(im); y = tag(d, M, top or M, label, s) + 22 * s
    ft = F('Black', size * s)
    for ln in title.split('\n'): d.text((M - 4 * s, y), ln, font=ft, fill=WHITE, anchor='lt'); y += size * s * .98
    if sub: d.text((M, y + 14 * s), sub, font=F('SemiBold', 34 * s), fill=(236, 236, 236), anchor='lt')

def slide(src, W, H, label, title, sub=None, size=110, ay=.5, fade_top=.75, fade_h=.42):
    s = W / 1080; M = int(64 * s)
    im = fit(src, W, H, ay) if H > W else contain(src, W, H)
    fade(im, 0, int(H * fade_h), fade_top); head(im, s, M, label, title, sub, size); bottom(im, s, M); return im

def final(src, W, H):
    s = W / 1080; M = int(64 * s); im = fit(src, W, H).filter(ImageFilter.GaussianBlur(18 * s))
    im = Image.blend(im, Image.new('RGB', (W, H), (6, 4, 4)), .55); d = ImageDraw.Draw(im)
    y = tag(d, M, M, 'ЧЁРНАЯ ПЯТНИЦА · ДО 2 ДЕКАБРЯ', s) + 30 * s
    d.text((M - 4 * s, y), 'Условия', font=F('Black', 96 * s), fill=WHITE, anchor='lt'); y += 140 * s
    sq = H <= W; step = 66 if sq else 78
    if sq: y -= 24 * s
    for t in ['−10% при заказе в WhatsApp', 'Рассрочка на 2 года', 'Бесплатная доставка по Казахстану', 'Гарантия 1 год']:
        r = 21 * s; d.ellipse((M, y, M + 2 * r, y + 2 * r), fill=RED)
        d.line((M + r * .55, y + r * 1.05, M + r * .9, y + r * 1.42, M + r * 1.5, y + r * .62), fill=WHITE, width=int(5 * s))
        d.text((M + 64 * s, y + r), t, font=F('Bold', 38 * s), fill=WHITE, anchor='lm'); y += step * s
    y += (16 if sq else 36) * s; d.line((M, y, W - M, y), fill=(70, 60, 60), width=max(1, int(2 * s))); y += (30 if sq else 44) * s
    f1 = F('Black', (100 if sq else 120) * s); d.text((M - 4 * s, y), PRICE, font=f1, fill=WHITE, anchor='lt')
    fo = F('SemiBold', 38 * s); yo = y + (122 if sq else 150) * s; d.text((M, yo), 'вместо ' + OLD, font=fo, fill=(175, 175, 175), anchor='lt')
    bb = d.textbbox((M + d.textlength('вместо ', font=fo), yo), OLD, font=fo, anchor='lt'); d.line((bb[0], (bb[1] + bb[3]) / 2, bb[2], (bb[1] + bb[3]) / 2), fill=RED, width=int(4 * s))
    h = 96 * s; y = H - M - h
    if not sq: d.text((M, y - 26 * s), 'Напишите нам — закрепим скидку', font=F('SemiBold', 32 * s), fill=(230, 230, 230), anchor='ls')
    d.rounded_rectangle((M, y, W - M, y + h), radius=h / 2, fill=WA)
    d.text((W / 2, y + h / 2), 'WhatsApp  ' + PHONE, font=F('Black', 44 * s), fill=WHITE, anchor='mm')
    return im

def story(src, label, title, sub):
    W, H = 1080, 1920; s = 1; M = 64; im = fit(src, W, H)
    fade(im, 0, 760, .8); head(im, s, M, label, title, sub, 130, top=200); bottom(im, s, M, mb=260)
    # зона под кнопки Instagram: нижние ~220 px оставляем «тихими» — подняли блок
    return im

os.makedirs(OUT, exist_ok=True)
for name, (W, H) in [('Instagram_4x5', (1080, 1350)), ('Facebook_1x1', (1080, 1080))]:
    p = os.path.join(OUT, name); os.makedirs(p, exist_ok=True); sz = 1 if H > W else .86
    S = [slide(os.path.join(SRC, 'f4.png'), W, H, 'ЧЁРНАЯ ПЯТНИЦА', '−10%', 'на кухонный комбайн ATARIA 6 в 1', int(190 if H > W else 140), .55 if H > W else .7),
         slide(os.path.join(SRC, 'f1.png'), W, H, 'ATARIA AT-SM23', '2000 Вт\nмощности', 'Тесто, фарш, смузи — без усилий', int(104 * sz), .6),
         slide(os.path.join(SRC, 'f3.png'), W, H, '12 НАСАДОК', '6 в 1', None, int(150 * sz), .35, .6, .3),
         slide(os.path.join(SRC, 'f2.png'), W, H, 'ЧАША 7 Л', 'Тесто\nна всю семью', None, int(104 * sz), .7, .8, .45),
         slide(os.path.join(SRC, 'f5.png'), W, H, 'ОДИН КОМБАЙН', 'Всё это —\nс ним', 'Баурсаки, лапша, фарш, смузи' if H > W else None, int(100 * sz), .25, .8, .38),
         final(os.path.join(SRC, 'f1.png'), W, H)]
    for i, im in enumerate(S): im.save(os.path.join(p, f'{i + 1:02d}.jpg'), quality=94, subsampling=0)
sp = os.path.join(OUT, 'Сторис_9x16'); os.makedirs(sp, exist_ok=True)
story(os.path.join(SRC, 'f6.png'), 'ЧЁРНАЯ ПЯТНИЦА', '−10%', 'на комбайн ATARIA 6 в 1').save(os.path.join(sp, '01.jpg'), quality=94, subsampling=0)
story(os.path.join(SRC, 'f7.png'), 'ДО 2 ДЕКАБРЯ', 'Успейте\nзабрать', None).save(os.path.join(sp, '02.jpg'), quality=94, subsampling=0)
