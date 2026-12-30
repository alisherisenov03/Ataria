CSS='''*{margin:0;box-sizing:border-box}'''+''.join(f"@font-face{{font-family:M;src:url(fonts/Manrope-{n}.ttf);font-weight:{w}}}" for n,w in(('Light',300),('Medium',500),('Bold',700),('ExtraBold',800)))+'''
body{width:1500px;height:1500px;overflow:hidden;background:#0c0c0d;font-family:M;color:#f1efeb;position:relative}
.a{position:absolute}.t{position:absolute;white-space:nowrap;line-height:1.12}.m{color:#b9b5af}
.s{background:linear-gradient(170deg,#fff 10%,#b9bcc2 55%,#eef0f3 90%);-webkit-background-clip:text;-webkit-text-fill-color:transparent;padding-right:.08em}'''
def t(x,y,s,h,w=500,c='',st=''): return f'<div class="t {c}" style="left:{x}px;top:{y}px;font-size:{s}px;font-weight:{w};{st}">{h}</div>'
def img(f,x,y,h,st=''): return f'<img class="a" src="out/{f}.png" style="left:{x}px;top:{y}px;height:{h}px;{st}">'
def bg(c): return f'<div class="a" style="inset:0;background:{c}"></div>'
def glow(x,y,a=.2,rx=48,ry=48): return bg(f'radial-gradient(ellipse {rx}% {ry}% at {x}% {y}%,rgba(255,248,238,{a}),rgba(255,248,238,{a*.35}) 55%,transparent)')
def hl(x,y,w): return f'<div class="a" style="left:{x}px;top:{y}px;width:{w}px;height:2px;background:linear-gradient(90deg,#d9dbdf,#6d6e72)"></div>'
def logo(x=90,y=84,w=250): return f'<img class="a" src="out/ataria_logo_white.svg" style="left:{x}px;top:{y}px;width:{w}px">'
RF='-webkit-box-reflect:below -14px linear-gradient(transparent 93%,rgba(0,0,0,.35));'
FL=bg('radial-gradient(ellipse 60% 12% at 50% 93%,rgba(255,248,238,.13),transparent)')
def num(x,y,s,n,u): return t(x,y,s,f'{n}<span style="font-size:.42em;letter-spacing:0;margin-left:.16em">{u}</span>',300,'s','letter-spacing:-.045em;line-height:1')
def feat(x,y,w,a,b): return hl(x,y,w)+t(x,y+26,46,a,700)+t(x,y+88,38,b,500,'m')
C={}
C['1_Главная']=glow(38,52,.2,46,56)+FL+f'<img class="a" src="out/ataria_logo_white.svg" style="left:90px;top:96px;width:1320px;opacity:.94">'+img('p1L',110,200,1160,RF)+''.join(hl(1010,430+i*225,400)+num(1010,462+i*225,120,n,u)+t(1012,590+i*225,38,d,500,'m') for i,(n,u,d) in enumerate((('1300','Вт','Мощность'),('5','л','Стальная чаша'),('1,5','л','Стеклянный блендер'),('6','','Скоростей'))))+t(90,1392,58,'Кухонный комбайн 3 в 1',700)
C['2_Три_в_одном']=glow(50,55,.17,60,40)+logo()+t(90,170,118,'3 в 1',800,'s','letter-spacing:-.02em')+t(90,318,50,'Один мотор вместо трёх приборов',500,'m')
for i,(f,h,dy,a,b) in enumerate((('acc2',560,0,'Миксер','Крем, бисквит,<br>тесто'),('gr',560,0,'Мясорубка','Домашний<br>фарш'),('blg',620,0,'Блендер','Смузи, коктейли,<br>соусы'))):
    cx=300+i*450;C['2_Три_в_одном']+=f'<div class="a" style="left:{cx-215}px;top:{1080-h}px;width:430px;text-align:center"><img src="out/{f}.png" style="height:{h}px;max-width:430px;object-fit:contain"></div>'+hl(cx-190,1140,380)+t(cx-190,1170,60,a,700)+t(cx-190,1256,42,b,500,'m')
C['3_Чаша_5_литров']=glow(68,62,.17,46,50)+img('p1L',430,-800,2358)+bg('linear-gradient(90deg,#0c0c0d 22%,rgba(12,12,13,.0) 46%),linear-gradient(0deg,#0c0c0d 5%,transparent 20%)')+logo()+num(80,420,330,'5','л')+t(90,790,58,'Чаша из<br>нержавеющей<br>стали',700)+hl(90,1050,470)+t(90,1082,44,'Планетарное<br>движение',700)+t(90,1196,38,'Насадка крутится<br>и обходит всю чашу',500,'m')
C['4_Насадки']=glow(50,52,.17,62,40)+logo()+t(90,170,100,'Три насадки',800,'s')+t(90,296,50,'Для крема, бисквита и хлебного теста',500,'m')
for i,(n,a,b,m) in enumerate(((2,'Венчик','Крем, белки','Нержавеющая сталь'),(1,'Лопатка','Блины, бисквит','Алюминиевый сплав'),(3,'Крюк','Хлебное тесто','Алюминиевый сплав'))):
    cx=300+i*450;C['4_Насадки']+=f'<div class="a" style="left:{cx-215}px;top:450px;width:430px;text-align:center"><img src="out/acc{n}.png" style="height:560px;max-width:430px;object-fit:contain"></div>'+hl(cx-190,1090,380)+t(cx-190,1122,60,a,700)+t(cx-190,1208,44,b,500)+t(cx-190,1276,36,m,500,'m')
C['5_Мясорубка']=glow(66,48,.18,48,52)+img('p5L',770,-20,2700)+bg('linear-gradient(0deg,#0c0c0d 2%,transparent 12%)')+logo()+t(90,420,104,'Мясорубка',800,'s','letter-spacing:-.02em')+t(90,560,50,'Домашний фарш<br>из свежего мяса',500,'m')+feat(90,790,470,'В комплекте','Не нужно докупать')+feat(90,970,470,'Лоток сверху','Для мяса кусочками')+feat(90,1150,470,'Толкатель','Подаёт мясо внутрь')
C['6_Блендер']=glow(70,50,.24,40,52)+img('blg',640,230,1040,RF)+logo()+num(80,350,300,'1,5','л')+t(90,680,62,'Стеклянный<br>блендер',700)+feat(90,890,500,'Стекло','Не впитывает запахи')+feat(90,1070,500,'Смузи и коктейли','Соусы и пюре')
C['7_Управление']=glow(70,42,.2,40,42)+img('p1L',620,60,1080,RF)+logo()+t(90,330,120,'Одна<br>ручка',800,'s')+t(90,640,50,'6 скоростей:<br>от теста<br>до крема',500,'m')+feat(90,1200,400,'Защита','От перегрева<br>мотора')+feat(550,1200,400,'Откидная голова','Легко сменить<br>насадку')+feat(1010,1200,400,'Ножки','Не скользят<br>по столу')
R=(('Мощность','1300 Вт'),('Чаша','5 л, нержавеющая сталь'),('Блендер','1,5 л, стекло'),('Мясорубка','в комплекте'),('Скорости','6'),('Насадки','венчик, лопатка, крюк'),('Напряжение','220–240 В'),('Вес','6,5 кг'))
C['8_Характеристики']=glow(24,55,.2,36,52)+img('p1L',70,440,760,RF)+logo()+t(90,170,100,'Характеристики',800,'s')+''.join(hl(690,400+i*118,720)+t(690,438+i*118,40,a,500,'m')+f'<div class="t" style="right:90px;top:{438+i*118}px;font-size:40px;font-weight:700">{b}</div>' for i,(a,b) in enumerate(R))+hl(690,400+8*118,720)+t(90,1392,44,'ATARIA AT-2300',700)
import json
for k,h in C.items(): open(f'c_{k}.html','w').write(f'<meta charset=utf8><style>{CSS}</style><body>{h}</body>')
json.dump(list(C),open('cl.json','w'))
