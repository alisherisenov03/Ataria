"""Kaspi рич-контент «Новый год» v3: 4 плитки 1600×1600 одной лентой.
Бордовый бархат через все плитки, каждое фото — картина в золотой раме.
Переходы: скульптурный атласный бант с золотыми искрами / заснеженная ветвь с шарами и золотой лентой — на стыках, поверх обеих рам.
Низ ленты — сугроб со снегом и огоньками."""
import os
from PIL import Image
D = os.path.dirname(os.path.abspath(__file__))
V4 = os.path.join(D, '../../v4_новый_год/_src/fonts')
F = lambda n: f'file://{V4}/{n}'
U = lambda p: f'file://{D}/{p}'
T, N, P = 1600, 4, 66
S = T - 2 * P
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
.vel{{position:absolute;left:0;width:{T}px;height:{T*N//3+40}px;background:url({U("raw/velvet.png")}) center/cover;filter:brightness(.8) saturate(1.05)}}
.pic{{position:absolute;left:{P}px;width:{S}px;height:{S}px;background-size:cover;background-position:center;overflow:hidden;
  box-shadow:0 0 0 2px #c9a464,0 0 0 13px rgba(216,181,116,0),0 0 0 14px rgba(216,181,116,.55),0 40px 80px -20px rgba(0,0,0,.75),0 10px 30px rgba(0,0,0,.5)}}
.sil{{background:linear-gradient(180deg,#fff 0%,#e4e6e9 45%,#a9adb3 100%);-webkit-background-clip:text;background-clip:text;color:transparent}}
.gold{{background:linear-gradient(180deg,#fbeccb 0%,#e6c486 50%,#b98d49 100%);-webkit-background-clip:text;background-clip:text;color:transparent;text-shadow:none!important;filter:drop-shadow(0 4px 20px rgba(0,0,0,.55))}}
.h1{{font-family:Man;font-weight:800;letter-spacing:-1.2px;line-height:.98}}
.cn{{font-family:Osw;font-weight:600;text-transform:uppercase;line-height:1}}
.wd{{font-family:Ten;text-transform:uppercase;letter-spacing:.32em}}
.it{{font-family:Cor;font-style:italic;font-weight:500}}
.lt{{font-family:Man;font-weight:300;color:#d8d8d8;letter-spacing:.03em;line-height:1.35}}
.sh{{text-shadow:0 4px 30px rgba(0,0,0,.65)}}
.el{{position:absolute;filter:drop-shadow(0 26px 26px rgba(0,0,0,.55))}}
</style>'''
h = []
for i in range(3):
    h.append(f'<div class="vel" style="top:{i*(T*N//3)}px;transform:{"scaleY(-1)" if i%2 else "none"}"></div>')
dark = lambda css: f'<div class="a" style="inset:0;background:{css}"></div>'
def pic(k, inner, img=None, pos='center', size='cover'):
    bg = f'background-image:url({U(img)});background-position:{pos};background-size:{size};' if img else 'background:#100e0d;'
    return f'<div class="pic" style="top:{k*T+P}px;{bg}">{inner}</div>'

# 1 — 6 в 1: кухня на всё фото, справа — колонка насадок (крупные студийные фото)
att = [('a_tools', 'Миксер', 'венчик · лопатка · крюк'), ('a_blender', 'Блендер', 'стекло, 1,5 л'), ('a_grinder', 'Мясорубка', 'металлический корпус'),
       ('a_slicer', 'Овощерезка', '3 барабана'), ('a_roller', 'Тестораскатка', '8 толщин — на бешбармак'), ('a_noodle', 'Лапшерезка', 'широкая домашняя лапша')]
rows = ''.join(f'''<div style="display:flex;align-items:center;gap:22px;height:180px;padding:12px;border-radius:20px;background:rgba(16,13,11,.72);border:1px solid rgba(216,181,116,.32);margin-bottom:14px;box-shadow:0 14px 30px rgba(0,0,0,.45)">
<div style="width:156px;height:156px;flex:none;border-radius:13px;background:url({U("raw/"+f+".png")}) center/cover;box-shadow:0 0 0 1px rgba(216,181,116,.4)"></div>
<div><div style="font-family:Man;font-weight:700;font-size:31px">{t}</div><div class="lt" style="font-size:21px;margin-top:6px">{d}</div></div></div>''' for f, t, d in att)
h.append(pic(0, dark('radial-gradient(ellipse 55% 55% at 12% 20%,rgba(8,7,6,.85),rgba(8,7,6,.45) 50%,rgba(8,7,6,0))') + dark('linear-gradient(270deg,rgba(8,7,6,.55) 0%,rgba(8,7,6,0) 40%)') + f'''
<div class="a" style="left:72px;top:80px"><div class="wd" style="font-size:20px;color:{G}">Новогодняя коллекция</div>
<div class="h1 sh" style="font-size:84px;margin-top:16px;color:#fff;text-shadow:0 4px 30px rgba(0,0,0,.7),0 0 2px rgba(0,0,0,.4)">Кухонный<br>комбайн</div>
<div class="cn" style="font-size:176px;margin-top:10px;background:linear-gradient(180deg,#fff6dc 0%,#f2d28e 45%,#d9ad5f 100%);-webkit-background-clip:text;background-clip:text;color:transparent;filter:drop-shadow(0 4px 22px rgba(0,0,0,.6))">6 в 1</div></div>
<div class="a" style="right:44px;top:60px;width:560px">{rows}</div>''', 'fixed/1.png', '30% 45%'))

# 2 — шестерни (рентген корпуса, логотип по центру)
h.append(pic(1, dark('linear-gradient(0deg,rgba(8,7,6,.9) 0%,rgba(8,7,6,.6) 20%,rgba(8,7,6,0) 36%)') + f'''
<div class="a" style="left:0;width:{S}px;bottom:175px;text-align:center"><div class="wd" style="font-size:20px;color:{G}">Сердце комбайна</div>
<div class="h1 sil sh" style="font-size:70px;margin-top:14px">Металлические шестерни · <span class="cn gold" style="font-size:84px">2000 Вт</span></div>
<div class="lt" style="font-size:26px;margin-top:12px">медный мотор и защита от перегрева</div></div>''', 'fixed/2x.png', '50% 35%'))

# 3 — скорости
h.append(pic(2, dark('linear-gradient(270deg,rgba(8,7,6,.92) 0%,rgba(8,7,6,.85) 30%,rgba(8,7,6,0) 52%)') + f'''
<div class="a" style="right:90px;top:280px;width:420px">
<div class="cn gold sh" style="font-size:320px;line-height:.85">6</div>
<div class="h1 sil" style="font-size:56px;margin-top:10px">скоростей<br>+ импульс P</div>
<div style="height:1px;width:200px;margin:34px 0;background:linear-gradient(90deg,{G},rgba(216,181,116,0))"></div>
<div class="lt" style="font-size:26px">Плавная регулировка — от нежного крема до тугого теста</div>
<div class="lt" style="font-size:26px;margin-top:22px">Синяя подсветка шкалы</div></div>
<div class="a" style="right:90px;bottom:170px;display:flex;align-items:center;gap:26px;flex-direction:row-reverse">
<div style="width:300px;height:300px;flex:none;border-radius:50%;background:url({U("fixed/foot.jpg")}) center/cover;box-shadow:0 0 0 3px #c9a464,0 0 0 13px rgba(216,181,116,.5),0 24px 40px rgba(0,0,0,.6)"></div>
<div style="text-align:right;width:300px"><div style="font-family:Man;font-weight:700;font-size:30px">Силиконовые присоски</div>
<div class="lt" style="font-size:22px;margin-top:8px">комбайн не скользит даже при тугом тесте</div></div></div>''', 'fixed/3.png'))

# 4 — подарок (живое фото)
h.append(pic(3, dark('radial-gradient(ellipse 55% 50% at 16% 18%,rgba(8,7,6,.82),rgba(8,7,6,.4) 55%,rgba(8,7,6,0))') + f'''
<div class="a" style="left:72px;top:250px"><div class="wd" style="font-size:20px;color:{G}">Подарок, который готовит сам</div>
<div class="it sil sh" style="font-size:118px;line-height:.95;margin-top:14px">Лучший<br>подарок</div>
<div class="cn gold sh" style="font-size:66px;letter-spacing:.08em;margin-top:16px">на Новый год</div>
<div class="lt sh" style="font-size:26px;margin-top:16px">маме, жене, на новоселье</div></div>''', 'raw/5.png', '50% 50%'))

# переходы
seams = [('seam_bow', 1500, 'none'), ('seam_branch', 1250, 'none'), ('seam_bow', 1500, 'scaleX(-1)')]
for k, (f, w, tr) in enumerate(seams, 1):
    ratio = {'seam_bow': 820 / 3168, 'seam_branch': 1087 / 2854}[f]; hh = int(w * ratio)
    h.append(f'<img class="el" src="{U("el/"+f+".png")}" style="left:{(T-w)//2}px;top:{k*T-hh//2 - (10 if f=="seam_bow" else 0)}px;width:{w}px;transform:{tr}">')
# сугроб внизу
sw = T + 80; sh_ = int(sw * Image.open(os.path.join(D,"el/snow.png")).height / 3168)
h.append(f'<img class="a" src="{U("el/snow.png")}" style="left:-40px;top:{N*T-sh_+30}px;width:{sw}px;filter:drop-shadow(0 -10px 20px rgba(0,0,0,.35))">')

open(f'{D}/page.html', 'w').write(f'<!doctype html><meta charset="utf-8">{CSS}<body>{"".join(h)}</body>')
print('ok')
