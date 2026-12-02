"""Kaspi рич-контент «Новый год» v2: 4 плитки 1600×1600 одной лентой.
Фон — бордовый бархат через все плитки; каждое фото — «картина» в тонкой золотой раме;
на стыках — пышная гирлянда (хвоя, красные и золотые шары), наполовину в одной плитке, наполовину в другой → 3D-переход."""
import os
D = os.path.dirname(os.path.abspath(__file__))
V4 = os.path.join(D, '../../v4_новый_год/_src/fonts')
F = lambda n: f'file://{V4}/{n}'
U = lambda p: f'file://{D}/{p}'
T, N, P = 1600, 4, 66          # плитка, количество, поле до рамки
S = T - 2 * P                   # сторона фото
G = '#d8b574'
CSS = f'''<style>
@font-face{{font-family:Man;font-weight:300;src:url({F("Manrope-Light.ttf")})}}
@font-face{{font-family:Man;font-weight:500;src:url({F("Manrope-Medium.ttf")})}}
@font-face{{font-family:Man;font-weight:700;src:url({F("Manrope-Bold.ttf")})}}
@font-face{{font-family:Man;font-weight:800;src:url({F("Manrope-ExtraBold.ttf")})}}
@font-face{{font-family:Osw;font-weight:600;src:url({F("Oswald-SemiBold.ttf")})}}
@font-face{{font-family:Ten;src:url({F("TenorSans.ttf")})}}
@font-face{{font-family:Cor;font-style:italic;src:url({F("CormorantG-MediumItalic.ttf")})}}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:{T}px;height:{T*N}px;position:relative;overflow:hidden;font-family:Man;color:#fff;background:#3a0a10}}
.a{{position:absolute}}
.vel{{position:absolute;left:0;width:{T}px;height:{T*N//3+40}px;background:url({U("raw/velvet.png")}) center/cover;filter:brightness(.82) saturate(1.05)}}
.pic{{position:absolute;left:{P}px;width:{S}px;height:{S}px;background-size:cover;background-position:center;
  box-shadow:0 0 0 2px #c9a464,0 0 0 12px rgba(30,6,9,.0),0 0 0 13px rgba(216,181,116,.55),0 40px 80px -20px rgba(0,0,0,.75),0 10px 30px rgba(0,0,0,.5)}}
.pic::after{{content:"";position:absolute;inset:0;box-shadow:inset 0 0 60px rgba(0,0,0,.45)}}
.sil{{background:linear-gradient(180deg,#fff 0%,#e4e6e9 45%,#a9adb3 100%);-webkit-background-clip:text;background-clip:text;color:transparent}}
.gold{{background:linear-gradient(180deg,#f6e4b8 0%,#d8b574 50%,#a77d3c 100%);-webkit-background-clip:text;background-clip:text;color:transparent}}
.h1{{font-family:Man;font-weight:800;letter-spacing:-1.2px;line-height:.98}}
.cn{{font-family:Osw;font-weight:600;text-transform:uppercase;line-height:1}}
.wd{{font-family:Ten;text-transform:uppercase;letter-spacing:.32em}}
.it{{font-family:Cor;font-style:italic;font-weight:500}}
.lt{{font-family:Man;font-weight:300;color:#d8d8d8;letter-spacing:.03em;line-height:1.35}}
.sh{{text-shadow:0 4px 30px rgba(0,0,0,.6)}}
.el{{position:absolute;filter:drop-shadow(0 30px 30px rgba(0,0,0,.55))}}
</style>'''
h = []
for i in range(3):   # бархат — 3 полосы, каждая вторая отражена (без шва)
    h.append(f'<div class="vel" style="top:{i*(T*N//3)}px;transform:{"scaleY(-1)" if i%2 else "none"}"></div>')
def pic(k, img, inner='', pos='center', bg=None):
    style = f'top:{k*T+P}px;' + (f'background-image:url({U(img)});background-position:{pos}' if img else f'background:{bg}')
    return f'<div class="pic" style="{style}">{inner}</div>'
dark = lambda css: f'<div class="a" style="inset:0;background:{css}"></div>'

# 1 — 6 в 1
rows = [('tools', 'Миксер', 'венчик, лопатка, крюк'), ('blender', 'Блендер', 'стеклянный, 1,5 л'), ('grinder', 'Мясорубка', 'металлический корпус'),
        ('slicer', 'Овощерезка', '3 барабана'), ('pasta', 'Тестораскатка', '8 толщин — на бешбармак'), ('pasta', 'Лапшерезка', 'широкая домашняя лапша')]
lst = ''.join(f'''<div style="display:flex;align-items:center;gap:18px;height:122px;padding:0 20px;border-radius:18px;background:rgba(18,14,12,.66);border:1px solid rgba(216,181,116,.3);margin-bottom:12px;backdrop-filter:blur(6px)">
<div style="width:104px;height:92px;background:url({U("el/"+k+".png")}) center/contain no-repeat;filter:drop-shadow(0 6px 8px rgba(0,0,0,.6))"></div>
<div><div style="font-family:Man;font-weight:700;font-size:28px">{t}</div><div class="lt" style="font-size:19px;margin-top:3px">{d}</div></div></div>''' for k, t, d in rows)
h.append(pic(0, 'fixed/1.png', dark('radial-gradient(ellipse 60% 55% at 12% 20%,rgba(8,7,6,.85),rgba(8,7,6,.5) 45%,rgba(8,7,6,0))') + f'''
<div class="a" style="left:70px;top:80px"><div class="wd" style="font-size:20px;color:{G}">Новогодняя коллекция</div>
<div class="h1 sil sh" style="font-size:82px;margin-top:16px">Кухонный<br>комбайн</div>
<div class="cn gold sh" style="font-size:170px;margin-top:10px">6 в 1</div></div>
<div class="a" style="right:60px;top:80px;width:470px">{lst}</div>''', '50% 45%'))

# 2 — шестерни
h.append(pic(1, 'raw/2c.png', dark('linear-gradient(180deg,rgba(8,7,6,.8) 0%,rgba(8,7,6,0) 26%)') + dark('linear-gradient(0deg,rgba(8,7,6,.75) 0%,rgba(8,7,6,0) 24%)') + f'''
<div class="a" style="left:80px;top:170px"><div class="wd" style="font-size:20px;color:{G}">Сердце комбайна</div>
<div class="h1 sil sh" style="font-size:70px;margin-top:14px">Металлические шестерни</div>
<div class="lt" style="font-size:27px;margin-top:14px">медный мотор и защита от перегрева</div></div>
<div class="a" style="left:80px;bottom:170px"><div class="cn gold sh" style="font-size:140px">2000 Вт</div><div class="wd" style="font-size:18px;color:#ddd;margin-top:8px">мощность мотора</div></div>'''))

# 3 — скорости
h.append(pic(2, 'fixed/3.png', dark('linear-gradient(270deg,rgba(8,7,6,.92) 0%,rgba(8,7,6,.85) 30%,rgba(8,7,6,0) 52%)') + f'''
<div class="a" style="right:90px;top:260px;width:420px">
<div class="cn gold sh" style="font-size:320px;line-height:.85">6</div>
<div class="h1 sil" style="font-size:56px;margin-top:10px">скоростей<br>+ импульс P</div>
<div style="height:1px;width:200px;margin:34px 0;background:linear-gradient(90deg,{G},rgba(216,181,116,0))"></div>
<div class="lt" style="font-size:26px">Плавная регулировка — от нежного крема до тугого теста</div>
<div class="lt" style="font-size:26px;margin-top:22px">Синяя подсветка шкалы</div></div>'''))

# 4 — всё в комплекте: насадки по реальным фото на тёмной студийной подложке
el = lambda f, x, y, w, r=0: f'<img class="el" src="{U("el/"+f+".png")}" style="left:{x}px;top:{y}px;width:{w}px;transform:rotate({r}deg)">'
h.append(pic(3, None, f'''{dark("radial-gradient(ellipse 70% 60% at 50% 55%,#3a3633 0%,#1c1a18 55%,#0e0d0c 100%)")}
<div class="a" style="left:0;width:{S}px;text-align:center;top:190px"><div class="wd" style="font-size:20px;color:{G}">Всё в комплекте</div>
<div class="h1 sil" style="font-size:72px;margin-top:14px">Подарок, который <span class="it gold" style="font-size:88px;font-weight:500">готовит сам</span></div></div>
{el("tools", 50, 380, 680)}{el("grinder", 720, 370, 370)}{el("blender", 1110, 320, 310)}
{el("slicer", 70, 770, 560)}{el("pasta", 680, 790, 680)}''', bg='#1a1816'))

# гирлянды на стыках (и сверху, и снизу ленты — тонкие)
for k in range(1, N):
    gw = 1560; gh = gw * 864 // 3019
    fl = 'scaleX(-1)' if k % 2 == 0 else 'none'
    h.append(f'<img class="el" src="{U("el/garland_a.png")}" style="left:{(T-gw)//2}px;top:{k*T-gh//2}px;width:{gw}px;transform:{fl}">')

gw = 1560; gh = gw * 864 // 3019
h.append(f'<img class="el" src="{U("el/garland_b.png")}" style="left:40px;top:{N*T-210}px;width:{T-80}px">')
open(f'{D}/page.html', 'w').write(f'<!doctype html><meta charset="utf-8">{CSS}<body>{"".join(h)}</body>')
print('ok')
