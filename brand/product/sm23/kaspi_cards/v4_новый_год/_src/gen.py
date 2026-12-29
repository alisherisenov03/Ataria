"""Kaspi v4 «Новый год»: 9 карточек 1500×1500 (вёрстка 750 px × 2).
Шрифтовая система (как на исходных карточках владельца — разные гарнитуры и жирности):
  Manrope ExtraBold — заголовки строчными, серебро (замена Intro)
  Oswald SemiBold   — узкие заглавные, шампань/золото (замена American Captain)
  Tenor Sans        — широкая разрядка, мелкие надписи и «О В О Щ Е Р Е З К А»
  Cormorant Italic  — новогодний акцент
  Manrope Light/Medium — пояснения
Иконки — только линейные, белые или золотые."""
import os
D = os.path.dirname(os.path.abspath(__file__))
F = lambda n: f'file://{D}/fonts/{n}'
LOGO = f'file://{D}/../../../../../logo/ataria_logo_white.svg'
import base64
LOGO64 = 'data:image/svg+xml;base64,' + base64.b64encode(open(f'{D}/../../../../../logo/ataria_logo_white.svg','rb').read()).decode()
CSS = f'''<style>
@font-face{{font-family:Man;font-weight:300;src:url({F("Manrope-Light.ttf")})}}
@font-face{{font-family:Man;font-weight:500;src:url({F("Manrope-Medium.ttf")})}}
@font-face{{font-family:Man;font-weight:700;src:url({F("Manrope-Bold.ttf")})}}
@font-face{{font-family:Man;font-weight:800;src:url({F("Manrope-ExtraBold.ttf")})}}
@font-face{{font-family:Osw;font-weight:400;src:url({F("Oswald-Regular.ttf")})}}
@font-face{{font-family:Osw;font-weight:600;src:url({F("Oswald-SemiBold.ttf")})}}
@font-face{{font-family:Ten;src:url({F("TenorSans.ttf")})}}
@font-face{{font-family:Cor;font-style:italic;src:url({F("CormorantG-MediumItalic.ttf")})}}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:750px;height:750px;overflow:hidden;background:#0b0a09;color:#fff;font-family:Man;position:relative}}
.bg{{position:absolute;inset:0;background-size:cover;background-position:center}}
.a{{position:absolute}}
.sil{{background:linear-gradient(180deg,#ffffff 0%,#e4e6e9 45%,#a9adb3 100%);-webkit-background-clip:text;background-clip:text;color:transparent}}
.gold{{background:linear-gradient(180deg,#f6e4b8 0%,#d8b574 50%,#a77d3c 100%);-webkit-background-clip:text;background-clip:text;color:transparent}}
.h1{{font-family:Man;font-weight:800;letter-spacing:-.6px;line-height:.98}}
.cn{{font-family:Osw;font-weight:600;text-transform:uppercase;line-height:1.02;letter-spacing:.3px}}
.wd{{font-family:Ten;text-transform:uppercase;letter-spacing:.32em}}
.it{{font-family:Cor;font-style:italic;font-weight:500}}
.lt{{font-family:Man;font-weight:300;color:#d6d6d6;letter-spacing:.04em;line-height:1.35}}
.sm{{font-family:Man;font-weight:800;text-transform:uppercase;letter-spacing:.12em}}
.logo{{position:absolute;right:26px;top:24px;width:74px;opacity:.85}}
.ln{{background:linear-gradient(90deg,#d8b574,rgba(216,181,116,0));height:1px}}
.sh{{text-shadow:0 2px 18px rgba(0,0,0,.6)}}
</style>'''
G = '#d8b574'
def ico(kind, c=G, s=26, w=1.4):
    p = {'check': '<path d="M5 13l4 4 10-10"/>', 'cross': '<path d="M6 6l12 12M18 6L6 18"/>',
         'glass': '<path d="M7 3h10l-1 18H8z"/><path d="M7.5 9h9"/>', 'scale': '<path d="M8 3v18h8V3"/><path d="M8 7h3M8 11h4M8 15h3"/>',
         'push': '<path d="M12 3v12"/><path d="M8 15h8v6H8z"/>', 'gift': '<path d="M4 10h16v11H4zM3 7h18v3H3zM12 7v14"/><path d="M12 7c-2-4-6-3-5 0M12 7c2-4 6-3 5 0"/>',
         'star': '<path d="M12 3l2.6 5.6 6 .7-4.5 4.1 1.2 6L12 16.5 6.7 19.4l1.2-6L3.4 9.3l6-.7z"/>'}[kind]
    return f'<svg width="{s}" height="{s}" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round">{p}</svg>'
def page(n, img, body, shade=''):
    html = f'''<!doctype html><meta charset="utf-8">{CSS}<body><div class="bg" style="background-image:url(file://{D}/fixed/{img}.png)"></div>
{shade}<img class="logo" src="{LOGO}">{body}</body>'''
    open(f'{D}/s{n}.html', 'w').write(html)
L = lambda d='90deg', a=.85, stop=55: f'<div class="a" style="inset:0;background:linear-gradient({d},rgba(8,7,6,{a}) 0%,rgba(8,7,6,0) {stop}%)"></div>'

# 1 — Главная
spec = lambda y, big, small: f'<div class="a" style="left:40px;top:{y}px"><div class="cn" style="font-size:46px;background:linear-gradient(180deg,#fff4d8 0%,#f1d293 50%,#d6aa60 100%);-webkit-background-clip:text;background-clip:text;color:transparent;filter:drop-shadow(0 2px 12px rgba(0,0,0,.5))">{big}</div><div class="lt" style="font-size:12px;text-transform:uppercase;letter-spacing:.16em;margin-top:2px;color:#f2f2f2;font-weight:500;text-shadow:0 1px 8px rgba(0,0,0,.6)">{small}</div></div>'
page(1, 1, f'''<div class="a wd" style="left:40px;top:40px;font-size:11px;color:#e6c88f">Новогодняя коллекция · 2027</div>
<div class="a h1" style="left:38px;top:76px;font-size:50px;background:linear-gradient(180deg,#ffffff 0%,#f3f4f6 50%,#cdd1d7 100%);-webkit-background-clip:text;background-clip:text;color:transparent;filter:drop-shadow(0 2px 12px rgba(0,0,0,.55))">Кухонный<br>комбайн</div>
<div class="a" style="left:40px;top:190px;display:flex;align-items:baseline;gap:12px"><span class="cn" style="font-size:40px;background:linear-gradient(180deg,#fff4d8 0%,#f1d293 50%,#d6aa60 100%);-webkit-background-clip:text;background-clip:text;color:transparent;filter:drop-shadow(0 2px 12px rgba(0,0,0,.5))">6 в 1</span></div>
<div class="a ln" style="left:40px;top:268px;width:170px"></div>
{spec(288,'2000 Вт','мощность мотора')}{spec(370,'7 л','чаша из стали')}{spec(452,'1,5 л','стеклянный блендер')}{spec(534,'12','насадок в комплекте')}
<div class="a sm" style="left:40px;top:650px;font-size:12px;color:#fff;border:1px solid {G};border-radius:30px;padding:10px 20px;background:rgba(10,8,6,.35)">Гарантия 1 год</div>''', L('90deg', .8, 48))

# 2 — Почему ATARIA
SUB = lambda t, c: f'<div style="font-weight:500;font-size:13px;line-height:1.2;margin-top:1px;color:{c}">{t}</div>'
rows = [('2000 Вт мощность', '1000–1500 Вт'), ('<div>Металлические насадки'+SUB('тестораскатка и лапшерезка', '#f1d293')+'</div>', '<div>Пластиковые насадки'+SUB('раскатка и лапшерезка', '#bdbdbd')+'</div>'), ('Защита от перегрева', 'Нет защиты мотора'), ('Тихая работа', 'Шумит, дребезжит'), ('Двойная коробка', 'Мнётся в дороге'), ('Честная цена', 'Переплата за бренд')]
TOP = (158, 189, 234, 265, 296, 327)
r = ''.join(f'''<div class="a" style="left:60px;top:{TOP[i]}px;display:flex;align-items:center;gap:12px;font-family:Man;font-weight:700;font-size:17px;color:#fff;text-shadow:0 1px 10px rgba(0,0,0,.7)"><span style="display:flex;filter:drop-shadow(0 0 6px rgba(60,230,120,.75))">{ico('check', '#4ef08a', 20, 2.2)}</span>{a}</div>
<div class="a" style="left:410px;top:{TOP[i]}px;display:flex;align-items:center;gap:12px;font-family:Man;font-weight:500;font-size:16px;color:#e4e4e4;text-shadow:0 1px 10px rgba(0,0,0,.7)"><span style="display:flex;filter:drop-shadow(0 0 6px rgba(255,70,70,.7))">{ico('cross', '#ff5a5a', 18, 2.2)}</span>{b}</div>''' for i, (a, b) in enumerate(rows))
page(2, 2, f'''<div class="a wd" style="left:0;width:750px;text-align:center;top:30px;font-size:11px;color:#f2f2f2;text-shadow:0 1px 8px rgba(0,0,0,.7)">Почему выбирают</div>
<div class="a" style="left:0;width:750px;text-align:center;top:46px"><span class="it" style="font-size:62px;line-height:1;background:linear-gradient(180deg,#fff4d8 0%,#f1d293 50%,#d6aa60 100%);-webkit-background-clip:text;background-clip:text;color:transparent;filter:drop-shadow(0 2px 12px rgba(0,0,0,.55))">ATARIA</span></div>
<div class="a" style="left:60px;top:131px;width:118px;height:16px;background:linear-gradient(180deg,#fff4d8 0%,#f1d293 50%,#d6aa60 100%);-webkit-mask:url({LOGO64}) left center/contain no-repeat;mask:url({LOGO64}) left center/contain no-repeat;filter:drop-shadow(0 1px 8px rgba(0,0,0,.6))"></div><div class="a cn" style="left:410px;top:130px;font-size:15px;letter-spacing:.2em;color:#d6d6d6;text-shadow:0 1px 10px rgba(0,0,0,.7)">Другие</div>
<div class="a" style="left:375px;top:130px;width:1px;height:220px;background:rgba(255,255,255,.3)"></div>{r}''', L('180deg', .7, 60))

# 3 — Дисплей и таймер
page(3, 3, f'''<div class="a h1 sil sh" style="left:40px;top:66px;font-size:56px">Дисплей<br>и таймер</div>
<div class="a lt" style="left:42px;top:196px;font-size:15px;width:250px">Видно время даже в полутьме праздничной кухни</div>
<div class="a ln" style="left:42px;top:262px;width:150px"></div>
<div class="a" style="left:40px;top:290px"><div class="wd" style="font-size:11px;color:#bbb">До</div><div class="cn gold" style="font-size:64px;line-height:1">15 минут</div>
<div class="lt" style="font-size:14px;margin-top:6px">отработает и выключится сам</div></div>
<div class="a" style="left:40px;top:500px;display:flex;gap:10px;align-items:center"><span class="sm" style="font-size:12px;border:1px solid rgba(255,255,255,.5);border-radius:20px;padding:6px 14px">TIME&nbsp;&nbsp;+&nbsp;&nbsp;−</span><span class="lt" style="font-size:12px">сенсорные кнопки</span></div>''', L('90deg', .55, 50))

# 4 — Планетарное вращение
page(4, 4, f'''<div class="a h1 sil sh" style="left:38px;top:44px;font-size:56px">Планетарное<br>вращение</div>
<div class="a lt" style="left:40px;top:176px;font-size:15px;width:300px;letter-spacing:.06em">Насадка вращается вокруг своей оси и&nbsp;обходит всю чашу — тесто без комков</div>
<div class="a" style="left:40px;top:278px;width:104px;height:104px;border:1px solid {G};border-radius:50%;display:flex;flex-direction:column;align-items:center;justify-content:center"><div class="cn gold" style="font-size:40px;line-height:1">7 л</div><div class="wd" style="font-size:9px;color:#ccc;letter-spacing:.25em;margin-left:.25em">чаша</div></div>
<div class="a it" style="left:40px;top:404px;font-size:22px;color:#e9dcc0">для новогодней выпечки</div>''', L('135deg', .55, 45))

# 5 — Овощерезка
k = lambda x, t, d: f'<div class="a" style="left:{x}px;top:178px;width:196px"><div class="sm" style="font-size:12px;color:{G}">{t}</div><div class="lt" style="font-size:12.5px;margin-top:5px">{d}</div></div>'
page(5, 5, f'''<div class="a wd sil sh" style="left:0;width:750px;text-align:center;top:46px;font-size:46px;letter-spacing:.3em;margin-left:.15em;font-weight:400">Овощерезка</div>
<div class="a it" style="left:0;width:750px;text-align:center;top:112px;font-size:25px;color:#e9dcc0">салаты к новогоднему столу — за минуты</div>
{k(48,'Мелкий нож','сыр, шоколад, чеснок — в стружку')}{k(278,'Средний нож','овощи и фрукты соломкой')}{k(508,'Нож-диск','ровные ломтики и кружочки')}
<div class="a" style="left:48px;top:170px;width:654px;height:1px;background:rgba(216,181,116,.35)"></div>''', L('180deg', .75, 42))

# 6 — Тесто и лапша
page(6, 6, f'''<div class="a" style="left:24px;top:22px;width:200px;height:150px;border-radius:12px;overflow:hidden;border:1px solid rgba(216,181,116,.6);box-shadow:0 12px 34px rgba(0,0,0,.6);background:url(file://{D}/fixed/10.png) 42% 40%/138% auto no-repeat"></div>
<div class="a" style="left:240px;top:26px"><div class="wd" style="font-size:9.5px;color:{G}">+ в комплекте</div>
<div class="h1 sil sh" style="font-size:26px;margin-top:6px">Лапшерезка</div><div class="lt" style="font-size:13px;margin-top:8px">ровная лапша для лагмана</div></div>
<div class="a wd" style="left:40px;top:560px;font-size:11px;color:{G}">Тестораскатка · лапшерезка</div>
<div class="a h1 sil sh" style="left:38px;top:582px;font-size:50px">Тесто для бешбармака</div>
<div class="a lt" style="left:40px;top:646px;font-size:15px">8 толщин — от тонкого листа до плотного, ровная лапша за минуты</div>''', L('0deg', .9, 40))

# 7 — Блендер
f7 = lambda y, i, t, d: f'<div class="a" style="left:40px;top:{y}px;display:flex;gap:14px;align-items:flex-start">{ico(i, "#fff", 26)}<div><div style="font-family:Man;font-weight:500;font-size:15px">{t}</div><div class="lt" style="font-size:12.5px">{d}</div></div></div>'
page(7, 7, f'''<div class="a h1 sil sh" style="left:38px;top:50px;font-size:44px">Оптимальный<br>объём</div>
<div class="a cn gold" style="left:40px;top:150px;font-size:84px">1,5 л</div>
<div class="a it" style="left:42px;top:258px;font-size:24px;color:#e9dcc0">гранатовый смузи к празднику</div>
{f7(322,'glass','Жаропрочное стекло','выдерживает горячее')}{f7(384,'scale','Мерная шкала','для точности')}{f7(446,'push','Толкатель','в комплекте')}''', L('90deg', .7, 55))

# 8 — Мясорубка
page(8, 8, f'''<div class="a cn" style="left:40px;top:40px;font-size:30px;line-height:1.05"><span class="sil">Высокая<br>производительность:</span><br><span class="gold" style="font-size:48px">3 кг мяса</span></div>
<div class="a lt" style="left:42px;top:170px;font-size:13.5px;width:220px">Фарш для мантов, котлет и&nbsp;пельменей — к праздничному столу</div>
<div class="a" style="left:42px;top:236px;display:flex;flex-direction:column;gap:8px">
<div class="sm" style="font-size:11.5px;color:{G}">3 решётки для фарша</div><div class="sm" style="font-size:11.5px;color:#ddd">насадки для колбасок<br>и кеббе</div></div>''', L('135deg', .6, 45))

# 9 — Подарок
page(9, 9, f'''<div class="a" style="left:0;width:750px;text-align:center;top:40px"><div class="it sil sh" style="font-size:72px;line-height:1">Лучший подарок</div>
<div class="cn gold" style="font-size:34px;letter-spacing:.14em;margin-top:6px">на Новый год</div>
<div class="lt" style="font-size:15px;margin-top:10px">маме, жене, на новоселье и свадьбу</div>
<div style="display:inline-flex;gap:10px;align-items:center;margin-top:18px;border:1px solid {G};border-radius:30px;padding:8px 18px">{ico('gift', G, 18)}<span class="sm" style="font-size:11.5px">Фирменная коробка</span></div></div>''', L('180deg', .85, 46))
print('ok')
