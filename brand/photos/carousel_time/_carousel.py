# Карусель «Пора-а-а» (по мотивам приёма бесшовной карусели). 0 кредитов: всё рисуется вручную,
# подушки — утверждённые эталонные кадры.
import math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
O = '/home/user/Ataria/brand/photos/carousel_time/'
SERIF = '/home/user/Ataria/brand/photos/pillow1_silk/_src/fonts/CormorantGaramond[wght].ttf'
I = lambda w, s: ImageFont.truetype(f'/usr/share/fonts/opentype/inter/Inter-{w}.otf', s)
def serif(s, wt=550):
    f = ImageFont.truetype(SERIF, s); f.set_variation_by_axes([wt]); return f
SS = 2                                   # суперсэмплинг
SW, SH, N = 1080 * SS, 1350 * SS, 4
BG = (241, 239, 235); NAVY = (31, 42, 68); ROSE = (199, 143, 152); GOLD = (201, 166, 107)
W = SW * N
canvas = Image.new('RGB', (W, SH), BG)

# ---- фон: бледные шары-призраки
ghost = Image.new('RGBA', (W, SH), (0, 0, 0, 0)); g = ImageDraw.Draw(ghost)
for cx, cy, r in [(200, 1000, 80), (820, 1000, 70), (1500, 980, 80), (1950, 420, 60), (2500, 1050, 85), (3050, 460, 70)]:
    cx, cy, r = cx * SS, cy * SS, r * SS
    g.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(0, 0, 0, 10))
    g.rounded_rectangle([cx - r * .22, cy - r * 1.18, cx + r * .22, cy - r * .95], radius=6, fill=(0, 0, 0, 10))
    g.line([(cx, cy - r * 1.18), (cx, cy - r * 1.6)], fill=(0, 0, 0, 10), width=3)
canvas.paste(ghost, (0, 0), ghost)

# ---- шар с объёмом
def bauble(img, cx, cy, r, base, thread_top=0):
    d = ImageDraw.Draw(img)
    d.line([(cx, thread_top), (cx, cy - r * 1.12)], fill=(150, 140, 125), width=max(2, SS))
    # тень
    sh = Image.new('L', img.size, 0); ImageDraw.Draw(sh).ellipse([cx - r + 10, cy - r + 18, cx + r + 10, cy + r + 18], fill=60)
    sh = sh.filter(ImageFilter.GaussianBlur(14 * SS)); img.paste((120, 110, 100), (0, 0), sh)
    yy, xx = np.mgrid[-r:r, -r:r].astype(np.float32)
    dist = np.sqrt(xx ** 2 + yy ** 2) / r
    a = (dist <= 1).astype(np.float32)
    # освещение сверху-слева
    hx, hy = -0.38, -0.42
    light = np.clip(1 - np.sqrt((xx / r - hx) ** 2 + (yy / r - hy) ** 2) / 1.35, 0, 1)
    shade = 0.55 + 0.6 * light ** 1.4
    spec = np.clip(1 - np.sqrt((xx / r - hx * 0.9) ** 2 + (yy / r - hy * 0.9) ** 2) / 0.22, 0, 1) ** 2
    rim = np.clip((dist - 0.86) / 0.14, 0, 1) * 0.25
    col = np.array(base, np.float32)[None, None] * shade[..., None]
    col = col * (1 - rim[..., None]) + np.array([60, 50, 55])[None, None] * rim[..., None]
    col = col + spec[..., None] * 160
    sph = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8))
    mask = Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1))
    img.paste(sph, (int(cx - r), int(cy - r)), mask)
    # колпачок
    cw, chh = r * 0.42, r * 0.26
    d.rounded_rectangle([cx - cw / 2, cy - r - chh + 6, cx + cw / 2, cy - r + 8], radius=6, fill=GOLD)
    d.rectangle([cx - cw / 2, cy - r - chh + 6, cx + cw / 2, cy - r - chh + 14], fill=(226, 200, 150))
    d.ellipse([cx - 9 * SS, cy - r - chh - 10 * SS, cx + 9 * SS, cy - r - chh + 8], outline=GOLD, width=2 * SS)

def star(img, cx, cy, R, thread_top=0):
    d = ImageDraw.Draw(img)
    d.line([(cx, thread_top), (cx, cy - R)], fill=(150, 140, 125), width=max(2, SS))
    pts = []
    for k in range(16):
        ang = math.pi / 2 + k * math.pi / 8
        rr = R if k % 4 == 0 else (R * 0.55 if k % 2 == 0 else R * 0.16)
        pts.append((cx + rr * math.cos(ang), cy - rr * math.sin(ang)))
    d.polygon(pts, fill=GOLD)
    # грани
    for k in range(0, 16, 2):
        d.line([(cx, cy), pts[k]], fill=(176, 140, 85), width=SS)

def deco(img, x0):
    # гирлянда шаров у верхнего края (одинаковая на каждом слайде)
    for dx, dy, r, c in [(150, 250, 62, NAVY), (330, 150, 40, ROSE), (520, 300, 70, ROSE), (700, 170, 46, GOLD), (900, 260, 54, NAVY)]:
        bauble(img, (x0 + dx) * SS, dy * SS, r * SS, c)
    star(img, (x0 + 610) * SS, 395 * SS, 46 * SS)
for k in range(N):
    deco(canvas, k * 1080)

# ---- бегущая строка из «а»
def path_points():
    P = []
    y0 = 720
    # слайд 1: прямо от конца слова до края
    for x in np.linspace(588, 1080, 200): P.append((x, y0))
    # слайд 2: волна — высокий валик, ложбинка, низкий валик (профиль «Волны»)
    for x in np.linspace(1080, 2160, 600)[1:]:
        t = (x - 1080) / 1080
        y = y0 - 170 * math.exp(-((t - 0.27) / 0.15) ** 2) - 125 * math.exp(-((t - 0.73) / 0.15) ** 2)
        P.append((x, y))
    # слайд 3: петля-бант (продлённая циклоида)
    cx, r, d = 2470, 40, 140
    for x in np.linspace(2160, cx - r * math.pi, 120)[1:]: P.append((x, y0))
    for th in np.linspace(-math.pi, math.pi, 500):
        P.append((cx + r * th - d * math.sin(th), y0 - (d + d * math.cos(th))))
    for x in np.linspace(cx + r * math.pi, 3240, 120)[1:]: P.append((x, y0))
    # слайд 4: хвостик плавно уходит вниз к заголовку
    for t in np.linspace(0, 1, 200)[1:]:
        P.append((3240 + 70 * math.sin(t * math.pi / 2), y0 + 150 * t ** 1.6))
    return np.array(P)

P = path_points()
seg = np.hypot(*np.diff(P, axis=0).T); s = np.concatenate([[0], np.cumsum(seg)])
def at(dist):
    i = np.searchsorted(s, dist); i = min(max(i, 1), len(P) - 1)
    t = (dist - s[i - 1]) / max(seg[i - 1], 1e-6); p = P[i - 1] + (P[i] - P[i - 1]) * t
    v = P[i] - P[i - 1]; return p, math.degrees(math.atan2(-v[1], v[0]))

# слово «Пора» на слайде 1
d = ImageDraw.Draw(canvas)
fw = I('SemiBold', 150 * SS)
word = 'Пора'
tw = d.textlength(word, font=fw)
wx = 560 * SS - tw - 4 * SS
d.text((wx, 720 * SS), word, font=fw, fill=NAVY, anchor='ls')

def glyph(size, color, ang):
    f = I('SemiBold', size)
    im = Image.new('RGBA', (int(size * 1.4), int(size * 1.4)), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((im.width / 2, im.height / 2), 'а', font=f, fill=color + (255,), anchor='mm')
    return im.rotate(ang, resample=Image.BICUBIC, expand=False)

def mix(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
dist = 0.0; total = s[-1]
while dist < total - 10:
    p, ang = at(dist)
    x = p[0]
    # размер: на 1-м слайде от 150 к 74, дальше 74; цвет: navy → rose
    t1 = min(1, max(0, (x - 560) / 520))
    size = int((150 - 76 * t1 ** 0.8) * SS)
    col = mix(NAVY, ROSE, min(1, t1 * 1.6))
    if x > 3240: col = mix(ROSE, NAVY, min(1, (x - 3240) / 80) * 0.25)
    gimg = glyph(size, col, ang)
    # для прямого участка на 1-м слайде — по базовой линии слова
    cy = p[1] * SS - size * 0.36
    canvas.paste(gimg, (int(p[0] * SS - gimg.width / 2), int(cy - gimg.height / 2)), gimg)
    dist += size / SS * 0.56

# ---- слайд 4: подушки в арках + текст
x4 = 3 * 1080
def arch(src, box, x, y, w, h):
    im = Image.open(src).convert('RGB').crop(box)
    sc = max(w * SS / im.width, h * SS / im.height)
    im = im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS)
    ox, oy = (im.width - w * SS) // 2, (im.height - h * SS) // 2
    im = im.crop((ox, oy, ox + w * SS, oy + h * SS))
    m = Image.new('L', im.size, 0); md = ImageDraw.Draw(m)
    md.rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius=int(w * SS / 2), fill=255)
    md.rectangle([0, im.height // 2, im.width - 1, im.height - 1], fill=255)
    sh = Image.new('L', canvas.size, 0); ImageDraw.Draw(sh).rounded_rectangle(
        [x * SS + 10 * SS, y * SS + 20 * SS, (x + w) * SS + 10 * SS, (y + h) * SS + 20 * SS], radius=int(w * SS / 2), fill=70)
    sh = sh.filter(ImageFilter.GaussianBlur(18 * SS)); canvas.paste((150, 140, 130), (0, 0), sh)
    canvas.paste(im, (x * SS, y * SS), m)
AW, AH, AY = 380, 470, 440
arch('/home/user/Ataria/brand/photos/pillow1_silk/gen/silk_39_pillow_etalon_4k_natural.png', (300, 900, 3500, 4300), x4 + 120, AY, AW, AH)
arch('/home/user/Ataria/brand/photos/pillow2_wave/gen/wave_ETALON_bed_2k.png', (120, 640, 1250, 2040), x4 + 580, AY, AW, AH)
d = ImageDraw.Draw(canvas)
for cx, name in [(x4 + 120 + AW / 2, 'шёлковая «Бабочка»'), (x4 + 580 + AW / 2, '«Волна»')]:
    d.text((cx * SS, (AY + AH + 48) * SS), name, font=serif(44 * SS), fill=NAVY, anchor='mm')
d.text(((x4 + 540) * SS, 1080 * SS), 'Пора составить список подарков', font=serif(66 * SS, 600), fill=NAVY, anchor='mm')
d.text(((x4 + 540) * SS, 1150 * SS), 'Какую ATARIA подаришь себе?', font=I('Regular', 36 * SS), fill=(90, 96, 112), anchor='mm')

# ---- подпись бренда внизу каждого слайда
for k in range(N):
    f = I('Medium', 30 * SS); txt = 'ATARIA'; sp = 16 * SS
    ws = [d.textlength(c, font=f) for c in txt]; tw = sum(ws) + sp * (len(txt) - 1)
    x = (k * 1080 + 540) * SS - tw / 2
    for c, w_ in zip(txt, ws):
        d.text((x, 1262 * SS), c, font=f, fill=NAVY); x += w_ + sp

for k in range(N):
    sl = canvas.crop((k * SW, 0, (k + 1) * SW, SH)).resize((1080, 1350), Image.LANCZOS)
    sl.save(O + f'slide_{k + 1}_1080x1350.jpg', quality=95)
canvas.resize((W // SS // 2, SH // SS // 2), Image.LANCZOS).save(O + '_preview_strip.jpg', quality=90)
