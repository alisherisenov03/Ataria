"""Инфографика LH-214A (3 в 1), 8 карточек 1500x1500. Светлый стиль, синий акцент от LED: чтобы не путать с AT-SM23.
python3 gen.py && node render.js 1 2 3 4 5 6 7 8"""
import os
D=os.path.dirname(os.path.abspath(__file__)); I=lambda n:f'img/{n}'
CSS='''<style>
'''+''.join(f'@font-face{{font-family:M;font-weight:{w};src:url(fonts/Manrope-{n}.ttf)}}' for w,n in((300,'Light'),(500,'Medium'),(700,'Bold'),(800,'ExtraBold')))+'''
*{margin:0;padding:0;box-sizing:border-box}
body{width:750px;height:750px;overflow:hidden;position:relative;font-family:M;color:#1E2126;background:#fff}
.a{position:absolute}.bg{position:absolute;inset:0}
.h{font-weight:800;letter-spacing:-1.6px;line-height:.98}
.b{color:#1F4BFF}.t{font-weight:500;color:#5A606A;line-height:1.32}
.n{font-weight:800;letter-spacing:-2px;line-height:.95}
.mul{mix-blend-mode:multiply}
.pill{background:#1F4BFF;color:#fff;font-weight:700;border-radius:40px;padding:9px 20px;font-size:19px}
.card{background:#fff;border-radius:22px;box-shadow:0 10px 30px rgba(30,40,70,.10)}
.sh{position:absolute;border-radius:50%;background:radial-gradient(closest-side,rgba(20,24,34,.50),rgba(20,24,34,0))}
</style>'''
BGL='background:radial-gradient(120% 90% at 60% 35%,#fff 0%,#F3F5F9 55%,#E3E7EF 100%)'
def plate(r,rows,hr,s=120):
    """решётка мясорубки: диск с отверстиями"""
    import math
    o=[]
    for k in range(rows+1):
        R=0 if k==0 else 16+(38-16)*k/rows if rows>1 else 27
        n=1 if k==0 else max(5,int(2*math.pi*R/(hr*2+3.2)))
        for j in range(n):
            if k==0: o.append('<circle cx="50" cy="50" r="5" fill="#2b2f36"/>'); continue
            a=2*math.pi*(j+.5*(k%2))/n; o.append(f'<circle cx="{50+R*math.cos(a):.2f}" cy="{50+R*math.sin(a):.2f}" r="{hr}" fill="#2b2f36"/><circle cx="{50+R*math.cos(a)+.5:.2f}" cy="{50+R*math.sin(a)+.6:.2f}" r="{hr*.86:.2f}" fill="#454b55"/>')
    return f'<svg width="{s}" height="{s}" viewBox="0 0 100 100"><defs><linearGradient id="g{r}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f4f6f8"/><stop offset=".45" stop-color="#b9bfc7"/><stop offset=".6" stop-color="#e6e9ed"/><stop offset="1" stop-color="#9aa1ab"/></linearGradient></defs><circle cx="50" cy="51.5" r="47" fill="#7f8791"/><circle cx="50" cy="50" r="47" fill="url(#g{r})"/><circle cx="50" cy="50" r="43.5" fill="none" stroke="#fff" stroke-opacity=".7" stroke-width="1"/>{"".join(o)}</svg>'
IC={'bolt':'<path d="M13 2 4 14h6l-1 8 9-12h-6z"/>','heat':'<path d="M12 3v10"/><circle cx="12" cy="17" r="4"/><path d="M9 14V5a3 3 0 0 1 6 0v9"/>','pulse':'<path d="M2 12h4l3-8 5 16 3-8h5"/>','ok':'<path d="m5 12 5 5 9-10"/>','feet':'<path d="M4 6h16v8H4zM6 14v4h3v-4M15 14v4h3v-4"/>'}
ic=lambda n,s=30,c='#1F4BFF':f'<svg width="{s}" height="{s}" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{IC[n]}</svg>'
def stat(x,y,n,u,t): return f'<div class="a" style="left:{x}px;top:{y}px"><div class="n" style="font-size:56px">{n}<span class="b" style="font-size:34px;letter-spacing:-.5px"> {u}</span></div><div class="t" style="font-size:18px;margin-top:5px">{t}</div></div>'
S={}
S[1]=f'''<div class="bg" style="background:url({I('kitchen.jpg')}) center/cover"></div>
<div class="bg" style="background:linear-gradient(90deg,rgba(255,255,255,.94) 0%,rgba(255,255,255,.80) 38%,rgba(255,255,255,.05) 74%)"></div>
<div class="sh" style="left:300px;top:652px;width:450px;height:62px"></div>
<img class="a" src="{I('hero.png')}" style="left:283px;top:92px;height:602px">
<div class="a h" style="left:36px;top:34px;font-size:54px">Кухонный<br>комбайн<br><span class="b" style="font-size:86px;letter-spacing:-3px">3 в 1</span></div>
{stat(36,272,'2000','Вт','мощность')}{stat(36,374,'7','л','чаша из стали')}{stat(36,476,'1,5','л','стеклянный блендер')}{stat(36,578,'6','+ P','скоростей и импульс')}
<div class="a pill" style="left:36px;top:684px">LED-дисплей с таймером</div>'''
cl=lambda x,y,w,t,s:f'<div class="a card" style="left:{x}px;top:{y}px;width:{w}px;padding:15px 18px"><div style="font-weight:800;font-size:23px;letter-spacing:-.7px">{t}</div><div class="t" style="font-size:17px;margin-top:3px">{s}</div></div>'
S[2]=f'''<div class="bg" style="{BGL}"></div>
<div class="a h" style="left:0;width:750px;text-align:center;top:34px;font-size:56px">Три техники <span class="b">в одной</span></div>
<div class="sh" style="left:190px;top:668px;width:420px;height:52px"></div>
<img class="a" src="{I('body.png')}" style="left:190px;top:166px;height:530px">
<svg class="a" style="left:0;top:0" width="750" height="750" fill="none" stroke="#1F4BFF" stroke-width="2.5"><path d="M176 392H206"/><circle cx="206" cy="392" r="5" fill="#1F4BFF"/><path d="M590 262H492"/><circle cx="492" cy="262" r="5" fill="#1F4BFF"/><path d="M176 560H262"/><circle cx="262" cy="560" r="5" fill="#1F4BFF"/></svg>
{cl(16,336,164,'Мясорубка','фарш на трёх решётках')}{cl(588,206,146,'Блендер','смузи, соусы, пюре')}{cl(16,506,164,'Миксер','тесто, крем, начинки')}
<div class="a card" style="left:588px;top:372px;width:146px;padding:15px 16px"><div class="n b" style="font-size:32px;letter-spacing:-1.4px;white-space:nowrap">2000 Вт</div><div class="t" style="font-size:17px;margin-top:6px">один мотор на всё</div></div>'''
row=lambda y,i,t,s:f'<div class="a" style="left:40px;top:{y}px;display:flex;gap:18px;align-items:center"><div style="width:58px;height:58px;border-radius:18px;background:#E8EDFF;display:flex;align-items:center;justify-content:center">{ic(i)}</div><div><div style="font-weight:800;font-size:24px;letter-spacing:-.4px">{t}</div><div class="t" style="font-size:18px">{s}</div></div></div>'
S[3]=f'''<div class="bg" style="{BGL}"></div>
<div class="a" style="left:404px;top:196px;width:520px;height:520px;border-radius:50%;overflow:hidden;box-shadow:0 20px 60px rgba(20,30,60,.25);background:url({I('knob.jpg')}) center/cover"></div>
<div class="a n" style="left:34px;top:34px;font-size:176px;letter-spacing:-10px">2000<span class="b" style="font-size:92px;letter-spacing:-3px"> Вт</span></div>
<div class="a t" style="left:42px;top:214px;font-size:25px;width:320px">Месит, взбивает<br>и крутит фарш</div>
{row(330,'pulse','6 скоростей + P','импульс для коротких рывков')}{row(424,'heat','Защита мотора','отключится при перегреве')}{row(518,'bolt','LED-подсветка','вокруг ручки скоростей')}{row(612,'feet','Нескользящие ножки','стоит устойчиво')}'''
S[4]=f'''<div class="bg" style="background:radial-gradient(90% 80% at 64% 52%,#23315f 0%,#12172b 55%,#0B0E18 100%)"></div>
<div class="a" style="left:270px;top:210px;width:440px;height:440px;border-radius:50%;background:radial-gradient(closest-side,rgba(60,90,255,.55),rgba(60,90,255,0))"></div>
<img class="a" src="{I('disp.png')}" style="left:312px;top:240px;width:404px;filter:drop-shadow(0 24px 40px rgba(0,0,0,.55))">
<div class="a h" style="left:40px;top:42px;font-size:70px;color:#fff">LED-дисплей<br><span style="color:#8FA8FF">и таймер</span></div>
<div class="a" style="left:42px;top:262px;color:#fff;width:230px"><div style="font-weight:800;font-size:27px;line-height:1.15">Видно,<br>сколько осталось</div><div style="font-weight:500;font-size:19px;color:#AEB7D2;margin-top:10px;line-height:1.35">Задали время и занимайтесь другими делами</div></div>
<div class="a" style="left:42px;top:486px;color:#fff;font-size:19px;font-weight:700;line-height:2.15"><span style="color:#8FA8FF">TIME</span>&nbsp; включить таймер<br><span style="color:#8FA8FF">+ &minus;</span>&nbsp;&nbsp; задать время</div>'''
att=lambda y,f,h,t,s:f'<div class="a card" style="left:34px;top:{y}px;width:292px;height:142px;display:flex;align-items:center;padding:12px 16px;gap:14px"><div style="width:92px;text-align:center"><img class="mul" src="{I(f)}" style="height:{h}px;max-width:96px"></div><div><div style="font-weight:800;font-size:25px">{t}</div><div class="t" style="font-size:18px;margin-top:3px">{s}</div></div></div>'
S[5]=f'''<div class="bg" style="{BGL}"></div>
<div class="a h" style="left:36px;top:36px;font-size:58px">Планетарное <span class="b">вращение</span></div>
<div class="a t" style="left:38px;top:108px;font-size:22px">Насадка обходит всю чашу, комков не остаётся</div>
{att(182,'hook.jpg',112,'Крюк','хлеб, пельмени, баурсаки')}{att(342,'whisk.jpg',112,'Венчик','крем, белки, сливки')}{att(502,'beater.jpg',112,'Плоская','начинки, мягкое тесто')}
<img class="a" src="{I('bowl.jpg')}" style="left:352px;top:182px;width:364px;height:347px;border-radius:26px;box-shadow:0 14px 40px rgba(30,40,70,.18)">
<svg class="a" style="left:392px;top:556px" width="270" height="90" viewBox="0 0 270 90"></svg>
<div class="a" style="left:560px;top:160px;width:142px;height:142px;border-radius:50%;background:#1F4BFF;color:#fff;text-align:center;padding-top:28px;box-shadow:0 12px 30px rgba(31,75,255,.35)"><div class="n" style="font-size:60px">7 л</div><div style="font-weight:700;font-size:17px;margin-top:4px">чаша, сталь</div></div>
<img class="a mul" src="{I('dough.jpg')}" style="left:398px;top:532px;width:272px">'''
S[6]=f'''<div class="bg" style="background:#fff"></div>
<img class="a mul" src="{I('mince.jpg')}" style="left:150px;top:378px;width:290px">
<img class="a" src="{I('grinder.png')}" style="left:322px;top:172px;width:424px">
<div class="a h" style="left:36px;top:32px;font-size:76px">Мясорубка</div>
<div class="a h b" style="left:39px;top:112px;font-size:34px;letter-spacing:-.8px">домашний фарш из своего мяса</div>
<div class="a" style="left:38px;top:186px;font-size:21px;font-weight:700;line-height:1.95;color:#343942">{''.join(f'<div style="display:flex;gap:10px;align-items:center">{ic("ok",24)}{t}</div>' for t in ('Алюминиевый корпус','Большой лоток','Толкатель в комплекте'))}</div>
<div class="a" style="left:34px;top:584px;width:682px;height:138px;border-radius:26px;background:#EEF2FF"></div>
<div class="a" style="left:58px;top:616px;font-weight:800;font-size:27px;line-height:1.12;letter-spacing:-.5px">3 решётки<br><span class="b">из стали</span></div>
{''.join(f'<div class="a" style="left:{x}px;top:592px;width:130px;text-align:center">{plate(k,r,hr,92)}<div style="font-weight:700;font-size:18px;margin-top:-2px">{t}</div></div>' for k,(x,r,hr,t) in enumerate(((252,4,2.1,'мелкая'),(410,3,3.6,'средняя'),(568,2,5.8,'крупная'))))}'''
S[7]=f'''<div class="bg" style="background:radial-gradient(100% 90% at 70% 45%,#fff 0%,#FFF1F3 55%,#FBDDE2 100%)"></div>
<div class="sh" style="left:350px;top:678px;width:370px;height:50px"></div>
<img class="a" src="{I('jar_b.png')}" style="left:342px;top:122px;height:584px">
<div class="a h" style="left:38px;top:36px;font-size:84px">Блендер</div>
<div class="a n b" style="left:32px;top:136px;font-size:140px;letter-spacing:-8px">1,5<span style="font-size:80px;letter-spacing:-2px"> л</span></div>
<div class="a" style="left:40px;top:318px;font-size:23px;font-weight:700;line-height:2;color:#343942">{''.join(f'<div style="display:flex;gap:12px;align-items:center">{ic("ok",26)}{t}</div>' for t in ('Стеклянный кувшин','Смузи и коктейли','Соусы и супы-пюре'))}</div>
<img class="a mul" src="{I('berry.jpg')}" style="left:8px;top:492px;width:320px">'''
it=lambda x,y,w,h,f,ih,t,s='':f'<div class="a card" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;text-align:center;padding-top:12px"><div style="height:{h-66}px;display:flex;align-items:center;justify-content:center">{f if f.startswith("<") else f"<img class=mul src={I(f)} style=height:{ih}px>"}</div><div style="font-weight:800;font-size:18px;letter-spacing:-.2px">{t}</div><div class="t" style="font-size:15px">{s}</div></div>'
S[8]=f'''<div class="bg" style="{BGL}"></div>
<div class="a h" style="left:36px;top:34px;font-size:60px">Всё <span class="b">в комплекте</span></div>
{it(34,122,330,404,'body.jpg',326,'Комбайн с чашей 7 л','LED-дисплей, 6 скоростей + P')}
{it(380,122,160,196,'grinder.jpg',116,'Мясорубка')}{it(556,122,160,196,'jar.jpg',122,'Блендер 1,5 л')}
{it(380,330,160,196,'<div style="display:flex;margin-left:16px">'+''.join(f'<div style="margin-left:-16px">{plate(10+k,r,hr,62)}</div>' for k,(r,hr) in enumerate(((4,2.1),(3,3.6),(2,5.8))))+'</div>',0,'3 решётки')}{it(556,330,160,196,'scraper.jpg',124,'Скребок')}
{it(34,538,160,186,'hook.jpg',112,'Крюк')}{it(208,538,156,186,'whisk.jpg',112,'Венчик')}{it(380,538,160,186,'beater.jpg',112,'Плоская','насадка')}
<div class="a" style="left:556px;top:538px;width:160px;height:186px;border-radius:22px;background:#1F4BFF;color:#fff;padding:18px 16px"><div style="font-weight:800;font-size:21px">Коробка</div><div style="font-weight:700;font-size:18px;margin-top:4px;line-height:1.3">62×39×42 см</div><div style="font-weight:800;font-size:21px;margin-top:16px">Питание</div><div style="font-weight:700;font-size:18px;margin-top:4px">220–240 В</div></div>'''
for k,v in S.items(): open(f'{D}/s{k}.html','w').write('<!doctype html><meta charset=utf-8>'+CSS+'<body>'+v+f'<img class="a" src="img/ataria_logo_{"white" if k==4 else "black"}.svg" style="right:24px;top:15px;width:104px">'+'</body>')
