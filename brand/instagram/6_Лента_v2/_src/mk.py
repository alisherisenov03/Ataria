import sys
G='#E8C068'
HEAD='''<html><head><meta charset="utf-8"><link href="https://fonts.googleapis.com/css2?family=Montserrat:wght@500;600;700;800;900&display=swap" rel="stylesheet">
<style>*{margin:0;padding:0}body{width:1080px;height:1350px;overflow:hidden;font-family:Montserrat;color:#fff;position:relative}
.ph{position:absolute;inset:0;width:1080px;height:1350px;object-fit:cover}.a{position:absolute}
.z{position:absolute;right:56px;bottom:52px;width:92px;opacity:.85;filter:brightness(0) invert(1) drop-shadow(0 2px 8px rgba(0,0,0,.4))}
.sh{text-shadow:0 3px 22px rgba(0,0,0,.45)}</style></head><body>'''
def page(name,body): open(name+'.html','w').write(HEAD+body+'</body></html>')
Z='<img class="z" src="znak.png">'
def grad(top=True,a=.55,h=520):
    d='180deg' if top else '0deg'
    return f'<div class="a" style="left:0;right:0;{"top" if top else "bottom"}:0;height:{h}px;background:linear-gradient({d},rgba(20,16,12,{a}),rgba(20,16,12,0))"></div>'
# --- feed posts
page('p_utro',f'<img class="ph" src="f1.jpg">{Z}')
page('p_ruki',f'<img class="ph" src="f2.jpg">{Z}')
page('p_dastarkhan',f'<img class="ph" src="f5.jpg">{Z}')
page('p_babushka',f'<img class="ph" src="f4.jpg">{Z}')
page('p_zima',f'<img class="ph" src="f6.jpg">{grad(True,.25,400)}<div class="a sh" style="left:70px;top:90px;font-weight:800;font-size:64px;line-height:1.05;color:#fff">Зима.<br>Время<br>собираться.</div>{Z}')
page('p_manty',f'<img class="ph" src="f3.jpg">{Z}')
page('p_detail',f'<img class="ph" src="m06.jpg">{Z}')
page('p_golos',f'<img class="ph" src="r2.jpg">{grad(False,.6,420)}<div class="a sh" style="left:70px;bottom:120px;font-weight:700;font-size:40px;line-height:1.3;width:760px">Дочка насыпает муку.<br>Тесто месит ATARIA.</div>')
# --- carousel «Бешбармак как у мамы»
def slide(n,img,title,txt,num,where='bottom'):
    g=grad(where=='top',.7,640) if True else ''
    pos='top:110px' if where=='top' else 'bottom:110px'
    page(n,f'''<img class="ph" src="{img}">{grad(where=="top",.72,700)}
<div class="a" style="left:70px;right:70px;{pos}"><div style="font-size:24px;font-weight:700;letter-spacing:.2em;color:{G}">{num}</div>
<div class="sh" style="font-weight:900;font-size:76px;line-height:1;text-transform:uppercase;margin-top:16px">{title}</div>
<div class="sh" style="font-weight:600;font-size:34px;line-height:1.35;margin-top:22px;opacity:.95">{txt}</div></div>{Z}''')
slide('c1','f7.jpg','Бешбармак<br>как у мамы','Рецепт на 6 человек. Сохраните, чтобы не потерять →','РЕЦЕПТ','top')
slide('c2','f2.jpg','Тесто','500 г муки · 2 яйца · 200 мл холодной воды · щепотка соли. Месить до гладкости.','ШАГ 1')
slide('c3','r2.jpg','Без усталости','Крюк, скорость 1–2, таймер 8 минут. Пока тесто месится — вы заняты своим.','ШАГ 2')
slide('c4','f4.jpg','Раскатать тонко','Пласт 1–2 мм, нарезать ромбами 6×6 см. Дать подсохнуть 15 минут.','ШАГ 3')
slide('c5','f5.jpg','Подать горячим','Мясо, тесто, лук в сорпе. И обязательно — всей семьёй.','ШАГ 4')
page('c6',f'''<div class="a" style="inset:0;background:radial-gradient(circle at 50% 40%,#38322C,#26221E 55%,#16130F)"></div>
<img src="znak.png" class="a" style="left:390px;top:330px;width:300px;filter:brightness(0) invert(.9) sepia(.3)">
<div class="a" style="left:90px;right:90px;top:560px;text-align:center"><div style="font-weight:900;font-size:62px;line-height:1.1;text-transform:uppercase">Готовите<br>бешбармак?</div>
<div style="font-weight:600;font-size:32px;line-height:1.45;margin-top:28px;opacity:.9">Покажите свой — отметьте<br>@ataria в сторис ❤️</div>
<div style="margin-top:60px;font-size:24px;letter-spacing:.2em;color:{G};font-weight:700">ATARIA · ДОМ, ГДЕ ВКУСНО</div></div>''')
