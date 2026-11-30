# «Чёрная пятница» ATARIA: инфографика-карусель (Instagram 4:5, Facebook 1:1) + сторис 9:16.
# Цены/условия — от владельца (30.11.2026). Текст — Montserrat поверх одного фото.
import sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
B, FONTS, ROOT = sys.argv[1], sys.argv[2], sys.argv[3]     # папка с b*.png, шрифты, корень репо
OUT = os.path.join(ROOT, 'brand/marketing/black_friday'); V3 = os.path.join(ROOT, 'brand/product/sm23/kaspi_cards/v3')
F = lambda w, s: ImageFont.truetype(os.path.join(FONTS, f'Montserrat-{w}.ttf'), s)
RED, GOLD, WA, WHITE, GREY = (227, 38, 47), (232, 192, 104), (37, 211, 102), (255, 255, 255), (150, 150, 150)
PRICE, OLD, PHONE, TILL = '116 990 ₸', '129 990 ₸', '+7 700 110 49 70', 'до 2 декабря'
znak = Image.open(os.path.join(ROOT, 'brand/logo/ataria_znak_white.png')).convert('RGBA')

def fit(im, W, H):
    r = max(W / im.width, H / im.height); im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    l, t = (im.width - W) // 2, (im.height - H) // 2; return im.crop((l, t, l + W, t + H))

def shade(im, top, h, a, from_top=True):
    W = im.width; g = Image.new('L', (1, h))
    for y in range(h): g.putpixel((0, y), int(255 * a * ((1 - y / h) if from_top else (y / h)) ** 1.3))
    im.paste(Image.new('RGB', (W, h), (8, 6, 6)), (0, top), g.resize((W, h)))

def txt(d, xy, t, f, fill, anchor='la'): d.text(xy, t, font=f, fill=fill, anchor=anchor)

def strike(d, x, y, t, f, fill=GREY, anchor='ls'):
    d.text((x, y), t, font=f, fill=fill, anchor=anchor); bb = d.textbbox((x, y), t, font=f, anchor=anchor)
    d.line((bb[0] - 4, (bb[1] + bb[3]) / 2, bb[2] + 4, (bb[1] + bb[3]) / 2), fill=RED, width=4)

def pill(d, box, fill, t, f, col):
    d.rounded_rectangle(box, radius=(box[3] - box[1]) // 2, fill=fill)
    d.text(((box[0] + box[2]) / 2, (box[1] + box[3]) / 2), t, font=f, fill=col, anchor='mm')

def rpill(d, right, cy, h, fill, t, f, col, pad=28):   # плашка по ширине текста, выровнена вправо
    w = d.textlength(t, font=f) + 2 * pad; pill(d, (right - w, cy - h // 2, right, cy + h // 2), fill, t, f, col)

def fix_warranty(card):   # на главной карточке v3 было «до 2 лет» — по условиям акции 1 год
    d = ImageDraw.Draw(card); d.rounded_rectangle((36, 800, 330, 846), radius=23, fill=(233, 196, 110))
    d.text((183, 823), 'ГАРАНТИЯ 1 ГОД', font=F('Black', 21), fill=(20, 16, 10), anchor='mm'); return card

def card_slide(name, W, H):   # карточка v3 в рамке акции
    card = Image.open(os.path.join(V3, name)).convert('RGB')
    if name.startswith('01'): card = fix_warranty(card)
    im = Image.new('RGB', (W, H), (0, 0, 0)); d = ImageDraw.Draw(im)
    if H > W:   # 4:5 — полосы сверху и снизу
        top, bot = 150, 120; im.paste(card.resize((W, W), Image.LANCZOS), (0, top))
        d.rectangle((0, 0, W, top), fill=RED)
        txt(d, (48, top // 2), 'ЧЁРНАЯ ПЯТНИЦА', F('Black', 54), WHITE, 'lm'); pill(d, (W - 300, 38, W - 44, 112), WHITE, '−10%', F('Black', 52), RED)
        y = H - bot // 2; txt(d, (48, y), PRICE, F('Black', 56), GOLD, 'lm'); strike(d, 400, y + 13, OLD, F('Bold', 30))
        rpill(d, W - 40, y, 64, WA, 'WhatsApp · ' + TILL, F('ExtraBold', 26), WHITE)
    else:       # 1:1 — узкие полосы сверху/снизу, карточка 900x900 по центру (на чёрном фоне сливается)
        top = bot = 90; c = H - top - bot; im.paste(card.resize((c, c), Image.LANCZOS), ((W - c) // 2, top))
        d.rectangle((0, 0, W, top), fill=RED)
        txt(d, (40, top // 2), 'ЧЁРНАЯ ПЯТНИЦА', F('Black', 40), WHITE, 'lm'); pill(d, (W - 210, 16, W - 36, 74), WHITE, '−10%', F('Black', 40), RED)
        y = H - bot // 2; txt(d, (40, y), PRICE, F('Black', 44), GOLD, 'lm'); strike(d, 330, y + 11, OLD, F('Bold', 24))
        rpill(d, W - 36, y, 54, WA, 'WhatsApp · ' + TILL, F('ExtraBold', 22), WHITE)
    return im

def cover(W, H):
    im = fit(Image.open(os.path.join(B, 'b4.png')).convert('RGB'), W, H)
    shade(im, 0, int(H * .62), .85); shade(im, H - int(H * .34), int(H * .34), .9, False); d = ImageDraw.Draw(im)
    s = W / 1080; x = int(60 * s); y = int(70 * s)
    pill(d, (x, y, x + int(470 * s), y + int(70 * s)), RED, 'ЧЁРНАЯ ПЯТНИЦА', F('Black', int(36 * s)), WHITE)
    txt(d, (x - int(10 * s), y + int(70 * s)), '−10%', F('Black', int(250 * s)), WHITE)
    txt(d, (x, y + int(350 * s)), 'на комбайн ATARIA 6 в 1', F('ExtraBold', int(46 * s)), WHITE)
    txt(d, (x, y + int(412 * s)), 'только при заказе в WhatsApp', F('Bold', int(34 * s)), GOLD)
    yb = H - int(150 * s); txt(d, (x, yb), PRICE, F('Black', int(96 * s)), WHITE, 'ls'); strike(d, x + int(560 * s), yb - int(10 * s), OLD, F('Bold', int(40 * s)))
    txt(d, (x, yb + int(58 * s)), 'Акция ' + TILL + ' · рассрочка на 2 года', F('Bold', int(32 * s)), (230, 230, 230), 'ls')
    return im

def final(W, H):
    im = fit(Image.open(os.path.join(B, 'b3.png')).convert('RGB'), W, H)
    im = Image.blend(im, Image.new('RGB', (W, H), (8, 6, 6)), .45); shade(im, 0, H, .55); d = ImageDraw.Draw(im)
    s = W / 1080; x = int(64 * s); y = int(90 * s)
    txt(d, (x, y), 'УСЛОВИЯ АКЦИИ', F('Black', int(70 * s)), WHITE); y += int(130 * s)
    for t in ['−10% при заказе в WhatsApp', 'Рассрочка на 2 года', 'Бесплатная доставка', 'Гарантия 1 год', 'Акция ' + TILL]:
        r = int(26 * s); d.ellipse((x, y, x + 2 * r, y + 2 * r), fill=RED)
        d.line((x + r * .5, y + r * 1.05, x + r * .9, y + r * 1.45, x + r * 1.55, y + r * .6), fill=WHITE, width=max(3, int(6 * s)))
        txt(d, (x + int(78 * s), y + r), t, F('ExtraBold', int(44 * s)), WHITE, 'lm'); y += int(92 * s)
    y += int(40 * s); txt(d, (x, y), PRICE, F('Black', int(90 * s)), GOLD); strike(d, x + int(540 * s), y + int(80 * s), OLD, F('Bold', int(38 * s)))
    y += int(150 * s); pill(d, (x, y, W - x, y + int(110 * s)), WA, 'WhatsApp  ' + PHONE, F('Black', int(50 * s)), WHITE)
    txt(d, (W // 2, y + int(150 * s)), 'Напишите «Хочу комбайн» — закрепим скидку', F('Bold', int(30 * s)), (235, 235, 235), 'mm')
    return im

def story(W=1080, H=1920):
    im = fit(Image.open(os.path.join(B, 'b2.png')).convert('RGB'), W, H)
    shade(im, 0, 760, .9); shade(im, H - 720, 720, .95, False); d = ImageDraw.Draw(im); x = 70
    pill(d, (x, 150, x + 470, 222), RED, 'ЧЁРНАЯ ПЯТНИЦА', F('Black', 36), WHITE)
    txt(d, (x - 10, 230), '−10%', F('Black', 250), WHITE); txt(d, (x, 520), 'на комбайн ATARIA 6 в 1', F('ExtraBold', 46), WHITE)
    txt(d, (x, 584), 'только при заказе в WhatsApp', F('Bold', 36), GOLD)
    txt(d, (x, H - 470), PRICE, F('Black', 100), WHITE, 'ls'); strike(d, x + 590, H - 480, OLD, F('Bold', 42))
    txt(d, (x, H - 410), TILL.capitalize() + ' · рассрочка 2 года · доставка бесплатно', F('Bold', 30), (230, 230, 230), 'ls')
    pill(d, (x, H - 340, W - x, H - 230), WA, 'WhatsApp  ' + PHONE, F('Black', 50), WHITE)
    return im

CARDS = ['01_Главная.jpg', '04_Планетарное.jpg', '08_Мясорубка.jpg', '05_Овощерезка.jpg', '07_Блендер.jpg']
for folder, (W, H) in [('Instagram_4x5', (1080, 1350)), ('Facebook_1x1', (1080, 1080))]:
    p = os.path.join(OUT, folder); os.makedirs(p, exist_ok=True)
    slides = [cover(W, H)] + [card_slide(c, W, H) for c in CARDS] + [final(W, H)]
    for i, s in enumerate(slides): s.save(os.path.join(p, f'{i + 1:02d}.jpg'), quality=93, subsampling=0)
os.makedirs(os.path.join(OUT, 'Сторис_9x16'), exist_ok=True); story().save(os.path.join(OUT, 'Сторис_9x16/01.jpg'), quality=93, subsampling=0)
# превью
for folder, (w, h) in [('Instagram_4x5', (360, 450)), ('Facebook_1x1', (360, 360))]:
    sh = Image.new('RGB', (4 * w + 30, 2 * h + 10), 'white')
    for i in range(7): sh.paste(Image.open(os.path.join(OUT, folder, f'{i + 1:02d}.jpg')).resize((w, h)), ((i % 4) * (w + 10), (i // 4) * (h + 10)))
    sh.save(os.path.join(OUT, f'_превью_{folder}.jpg'), quality=86)
