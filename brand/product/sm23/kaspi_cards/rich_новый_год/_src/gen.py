"""Kaspi рич-контент «Новый год»: 4 плитки 1600×1600, идут подряд вниз.
Фото — карточки по центру на белом поле (как на Kaspi), с тенью; лента, Аяз Ата и бант «выходят» за край фото → эффект 3D.
Шрифты — те же, что у карточек v4 (Manrope / Oswald / Tenor Sans / Cormorant)."""
import os
D = os.path.dirname(os.path.abspath(__file__))
V4 = os.path.join(D, '../../v4_новый_год/_src/fonts')
F = lambda n: f'file://{V4}/{n}'
U = lambda p: f'file://{D}/{p}'
TILE, N, M = 1600, 4, 130
CSS = f'''<style>
@font-face{{font-family:Man;font-weight:300;src:url({F("Manrope-Light.ttf")})}}
@font-face{{font-family:Man;font-weight:500;src:url({F("Manrope-Medium.ttf")})}}
@font-face{{font-family:Man;font-weight:700;src:url({F("Manrope-Bold.ttf")})}}
@font-face{{font-family:Man;font-weight:800;src:url({F("Manrope-ExtraBold.ttf")})}}
@font-face{{font-family:Osw;font-weight:600;src:url({F("Oswald-SemiBold.ttf")})}}
@font-face{{font-family:Ten;src:url({F("TenorSans.ttf")})}}
@font-face{{font-family:Cor;font-style:italic;src:url({F("CormorantG-MediumItalic.ttf")})}}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:{TILE}px;height:{TILE*N}px;background:#fff;position:relative;overflow:hidden;font-family:Man;color:#fff}}
.a{{position:absolute}}
.card{{position:absolute;left:{M}px;width:{TILE-2*M}px;border-radius:44px;overflow:hidden;
  box-shadow:0 50px 90px -30px rgba(20,16,12,.55),0 18px 36px -12px rgba(20,16,12,.35);background-size:cover;background-position:center}}
.sil{{background:linear-gradient(180deg,#fff 0%,#e4e6e9 45%,#a9adb3 100%);-webkit-background-clip:text;background-clip:text;color:transparent}}
.gold{{background:linear-gradient(180deg,#f6e4b8 0%,#d8b574 50%,#a77d3c 100%);-webkit-background-clip:text;background-clip:text;color:transparent}}
.h1{{font-family:Man;font-weight:800;letter-spacing:-1.2px;line-height:.98}}
.cn{{font-family:Osw;font-weight:600;text-transform:uppercase;line-height:1}}
.wd{{font-family:Ten;text-transform:uppercase;letter-spacing:.32em}}
.it{{font-family:Cor;font-style:italic;font-weight:500}}
.lt{{font-family:Man;font-weight:300;color:#d8d8d8;letter-spacing:.03em;line-height:1.35}}
.sm{{font-family:Man;font-weight:800;text-transform:uppercase;letter-spacing:.12em}}
.sh{{text-shadow:0 4px 30px rgba(0,0,0,.6)}}
.snow{{position:absolute;border-radius:50%;background:radial-gradient(circle,#dfe6ef 0%,rgba(223,230,239,0) 70%)}}
</style>'''
G = '#d8b574'
def card(k, top, h, img, pos='center', inner=''):
    y = k * TILE + top
    return f'<div class="card" style="top:{y}px;height:{h}px;background-image:url({U(img)});background-position:{pos}">{inner}</div>'
html = []
# снег на белом поле (мягкий, серебристый)
import random
random.seed(3)
for i in range(110):
    x = random.choice([random.uniform(8, M - 10), random.uniform(TILE - M + 10, TILE - 8)]); y = random.uniform(0, TILE * N); s = random.uniform(6, 18)
    html.append(f'<div class="snow" style="left:{x:.0f}px;top:{y:.0f}px;width:{s:.0f}px;height:{s:.0f}px;opacity:{random.uniform(.35,.8):.2f}"></div>')

# ── 1. «6 в 1» ──────────────────────────────────────────────
rows = [('mixer', 'Миксер', 'венчик, лопатка, крюк'), ('blender', 'Блендер', 'стеклянный, 1,5 л'), ('grinder', 'Мясорубка', 'металлический корпус'),
        ('slicer', 'Овощерезка', '3 барабана'), ('roller', 'Тестораскатка', '8 толщин — на бешбармак'), ('noodle', 'Лапшерезка', 'широкая домашняя лапша')]
lst = ''.join(f'''<div style="display:flex;align-items:center;gap:18px;height:118px;padding:0 18px;border-radius:20px;background:rgba(20,18,16,.62);border:1px solid rgba(216,181,116,.28);margin-bottom:12px">
<div style="width:96px;height:86px;border-radius:12px;background:#1b1a19 url({U("th/"+k+".jpg")}) center/contain no-repeat"></div>
<div><div style="font-family:Man;font-weight:700;font-size:27px">{t}</div><div class="lt" style="font-size:19px;margin-top:3px">{d}</div></div></div>''' for k, t, d in rows)
T1 = 400; H1 = TILE - T1 - 70
html.append(card(0, T1, H1, 'fixed/1.png', '50% 40%', f'''
<div class="a" style="inset:0;background:radial-gradient(ellipse 60% 55% at 12% 22%,rgba(8,7,6,.82) 0%,rgba(8,7,6,.55) 45%,rgba(8,7,6,0) 100%)"></div>
<div class="a" style="left:60px;top:56px"><div class="wd" style="font-size:20px;color:{G}">Новогодняя коллекция</div>
<div class="h1 sil sh" style="font-size:72px;margin-top:14px">Кухонный<br>комбайн</div></div>
<div class="a cn gold sh" style="left:60px;top:250px;font-size:150px">6 в 1</div>
<div class="a" style="right:150px;top:56px;width:440px">{lst}</div>'''))
html.append(f'<img class="a" src="{U("el/ayaz_peek.png")}" style="left:150px;top:{T1-300}px;width:370px;filter:drop-shadow(0 18px 24px rgba(0,0,0,.25))">')
html.append(f'''<div class="a" style="left:560px;top:150px;width:900px"><div class="it" style="font-size:64px;color:#2a2622;line-height:1">Аяз Ата советует:</div>
<div style="font-family:Man;font-weight:500;font-size:30px;color:#5d554c;margin-top:12px">один комбайн вместо шести — к праздничному столу</div></div>''')

# ── 2. Мотор и шестерни ─────────────────────────────────────
html.append(card(1, M, TILE - 2 * M, 'fixed/2.png', 'center', f'''
<div class="a" style="inset:0;background:linear-gradient(180deg,rgba(8,7,6,.75) 0%,rgba(8,7,6,0) 30%)"></div>
<div class="a" style="left:64px;top:56px"><div class="wd" style="font-size:20px;color:{G}">Сердце комбайна</div>
<div class="h1 sil sh" style="font-size:66px;margin-top:14px">Металлические шестерни</div>
<div class="lt" style="font-size:26px;margin-top:14px">медный мотор и защита от перегрева — замес без перерывов</div></div>
<div class="a" style="inset:auto 0 0 0;height:360px;background:linear-gradient(0deg,rgba(8,7,6,.75),rgba(8,7,6,0))"></div><div class="a" style="left:64px;bottom:70px"><div class="cn gold sh" style="font-size:130px">2000 Вт</div><div class="wd" style="font-size:18px;color:#ddd;margin-top:8px">мощность мотора</div></div>'''))

# ── 3. Скорости ─────────────────────────────────────────────
html.append(card(2, M, TILE - 2 * M, 'fixed/3.png', 'center', f'''
<div class="a" style="inset:0;background:linear-gradient(270deg,rgba(8,7,6,.92) 0%,rgba(8,7,6,.85) 30%,rgba(8,7,6,0) 52%)"></div>
<div class="a" style="right:170px;top:120px;width:400px">
<div class="cn gold sh" style="font-size:300px;line-height:.85">6</div>
<div class="h1 sil" style="font-size:52px;margin-top:10px">скоростей<br>+ импульс P</div>
<div style="height:1px;width:200px;margin:34px 0;background:linear-gradient(90deg,{G},rgba(216,181,116,0))"></div>
<div class="lt" style="font-size:25px">Плавная и точная регулировка — от нежного крема до тугого теста</div>
<div class="lt" style="font-size:25px;margin-top:22px">Синяя подсветка шкалы при включении</div></div>'''))

# ── 4. Всё в комплекте ──────────────────────────────────────
T4 = 390
html.append(f'''<div class="a" style="left:{M+430}px;top:{3*TILE+80}px"><div class="wd" style="font-size:20px;color:#a77d3c">Всё в комплекте</div>
<div class="h1" style="font-size:60px;color:#1f1c19;margin-top:12px;line-height:1.02">Подарок,<br>который <span class="it" style="font-weight:500;font-size:72px;color:#a77d3c">готовит сам</span></div></div>''')
html.append(card(3, T4, TILE - T4 - M, 'fixed/4.png', '50% 55%'))
html.append(f'<img class="a" src="{U("el/ayaz_sit.png")}" style="left:170px;top:{3*TILE+T4-372}px;width:290px;filter:drop-shadow(0 22px 22px rgba(0,0,0,.35))">')
html.append(f'<img class="a" src="{U("el/bow.png")}" style="left:{TILE-M-330}px;top:{4*TILE-M-300}px;width:470px;filter:drop-shadow(0 24px 26px rgba(0,0,0,.35));transform:rotate(8deg)">')

# лента: сквозь все плитки по правому краю, поверх карточек
seg = 640
for i in range(int(TILE * N / seg) + 1):
    fl = 'scaleX(-1)' if i % 2 else 'none'
    html.append(f'<img class="a" src="{U("el/ribbon.png")}" style="left:{TILE-M-95}px;top:{i*seg-20}px;width:210px;height:{seg+40}px;transform:{fl};filter:drop-shadow(-10px 16px 16px rgba(0,0,0,.28))">')

open(f'{D}/page.html', 'w').write(f'<!doctype html><meta charset="utf-8">{CSS}<body>{"".join(html)}</body>')
print('ok')
