import json
W,S,H,T=529,249,381,242
CSS='''@font-face{font-family:M;src:url(fonts/Manrope-Light.ttf);font-weight:300}@font-face{font-family:M;src:url(fonts/Manrope-Medium.ttf);font-weight:500}@font-face{font-family:M;src:url(fonts/Manrope-Bold.ttf);font-weight:700}
*{margin:0;box-sizing:border-box}body{background:#000}.p{position:relative;overflow:hidden;width:calc(var(--w)*4px);height:calc(var(--h)*4px);font-family:M;color:#d9d7d3}
.a{position:absolute}.a img{display:block;width:100%}.t{position:absolute;white-space:nowrap;line-height:1.25}
.foilmode{background:#000!important}.foilmode .pr{visibility:hidden}.foilmode .im{filter:brightness(0)}.foilmode .f,.foilmode .uv{filter:brightness(0) invert(1)}.foilmode .f img{opacity:1}
.printmode .f{visibility:hidden}'''
def box(x,y,w,inner,cls='',h=None,z=0): return f'<div class="a {cls}" style="left:{x*4}px;top:{y*4}px;width:{w*4}px;{f"height:{h*4}px;" if h else ""}z-index:{z}">{inner}</div>'
def logo(x,y,w,c='f',op=1): return box(x,y,w,f'<img src="out/ataria_logo_white.svg" style="opacity:{op}">',c)
def txt(x,y,s,t,w=300,ls=.02,c='#d9d7d3',al='left'):
    pos=f'left:{x*4}px' if al=='left' else f'left:{x*4}px;transform:translateX(-50%);text-align:center'
    return f'<div class="t pr" style="{pos};top:{y*4}px;font-size:{s*4}px;font-weight:{w};letter-spacing:{ls}em;color:{c}">{t}</div>'
def prod(n,x,y,h): return f'<div class="a im" style="left:{x*4}px;top:{y*4}px;z-index:3"><img src="out/{n}.png" style="height:{h*4}px;width:auto"></div>'
def glow(x,y,r,a): return f'<div class="a pr" style="left:{(x-r)*4}px;top:{(y-r)*4}px;width:{r*8}px;height:{r*8}px;background:radial-gradient(closest-side,rgba(255,250,242,{a}),rgba(255,250,242,{a*.45}) 45%,transparent)"></div>'
def shadow(x,y,w): return f'<div class="a pr" style="left:{x*4}px;top:{y*4}px;width:{w*4}px;height:{14*4}px;background:radial-gradient(closest-side,rgba(0,0,0,.75),transparent);z-index:2"></div>'
def rot(cx,cy,w,c='f',op=1):  # логотип вертикально, читается снизу вверх
    h=w*291/2234
    return f'<div class="a {c}" style="left:{(cx-w/2)*4}px;top:{(cy-h/2)*4}px;width:{w*4}px;transform:rotate(-90deg)"><img src="out/ataria_logo_white.svg" style="opacity:{op}"></div>'
def half(side,x,y,h,c='f',op=1):  # половина знака
    w=h*777/774; ox=0 if side=='L' else -w
    return f'<div class="a {c}" style="left:{x*4}px;top:{y*4}px;width:{w*4}px;height:{h*4}px;overflow:hidden"><img src="out/ataria_znak_white.png" style="opacity:{op};width:{2*w*4}px;max-width:none;margin-left:{ox*4}px"></div>'
G='#8f8c88';N='Кухонный комбайн';F3='Миксер&ensp;·&ensp;Мясорубка&ensp;·&ensp;Блендер'
def back(lc,n='p3',y0=150):   # верх по центру 235–295 мм свободен: там замок-клапан
    s=prod(n,262,56,290)+glow(350,195,175,.09)+shadow(285,337,215)+logo(36,60,150,lc)
    s+=txt(36,92,10.5,N,500)+txt(36,107,8,'Ас үй комбайны',300,c=G)
    for i,(a,b) in enumerate((('Миксер','Миксер'),('Мясорубка','Еттартқыш'),('Блендер','Блендер'))): s+=txt(36,y0+i*(18 if y0==150 else 16),9,a,300)
    s+=txt(36,y0+66 if y0==150 else y0+53,7.5,'414 × 215 × 550 мм',300,c=G)
    s+=f'<div class="a pr" style="left:{36*4}px;top:{290*4}px;width:{150*4}px;height:{52*4}px;border:3px dashed #6b6966;display:flex;align-items:center;justify-content:center;text-align:center;font-size:21px;color:{G};line-height:1.5">Место: штрихкод, EAC,<br>характеристики, импортёр</div>'
    return s
def line(y,w,h=5.4): return box(0,y,w,'<div style="width:100%;height:100%;background:#fff"></div>','f',h)
K={}
B1='#0f0f10';B4='#2d2d2f'
K['1']=(B1,dict(front=glow(350,190,178,.11)+shadow(300,346,185)+prod('p5',290,27,330)+logo(38,163,205)+txt(38.5,203,15,N)+txt(38.5,226,9.6,F3,300,c=G),
  sideR=rot(S/2,H/2,318),sideL=rot(S/2,H/2,318),back=back('f'),top=logo(W/2-90,T/2-12,180)))
K['2']=(B1,dict(front=logo(38,H-70,170)+txt(W-0,0,1,'')+half('L',W-2-232,72,231)+txt(38.5,H-34,12,N,300,c='#b9b6b1'),
  sideR=half('R',2,72,231)+txt(S/2,H-32,1,''),sideL=rot(S/2,H/2,250),back=back('f','p1'),top=logo(W/2-90,T/2-12,180)))
ph=322;k=ph/1747;px=250;py=30;ly=py+(948-38)*k+.4
K['3']=(B1,dict(front=glow(350,190,178,.11)+shadow(300,342,190)+line(ly,W)+prod('p1',px,py,ph)+logo(38,ly-44,185)+txt(38.5,ly+16,15,N)+txt(38.5,ly+39,9.6,F3,300,c=G),
  sideR=line(ly,S)+logo(S/2-62,ly-34,124),sideL=line(ly,S)+logo(S/2-62,ly-34,124),back=line(ly,W)+back('f',y0=212),top=logo(W/2-90,T/2-12,180)))
W4='pr'
K['4']=(B4,dict(front=glow(W/2,180,240,.13)+shadow(W/2-85,352,215)+prod('p1',W/2-119,34,322)+logo(34,34,118,W4)+txt(W-34-100,33,11.5,N,300)+txt(34,H-68,10,'Миксер<br>Мясорубка<br>Блендер',300,c='#aaa7a3'),
  sideR=half('L',S/2-263,70,262,'uv',.075)+half('R',S/2,70,262,'uv',.075)+logo(S/2-59,H-62,118,W4),sideL=half('L',S/2-263,70,262,'uv',.075)+half('R',S/2,70,262,'uv',.075)+logo(S/2-59,H-62,118,W4),back=back(W4),top=logo(W/2-80,T/2-11,160,W4)))
dim=dict(front=(W,H),back=(W,H),sideR=(S,H),sideL=(S,H),top=(W,T));L=[]
for k,(bg,ps) in K.items():
    for n,h in ps.items():
        w_,h_=dim[n];f=f'pg_{k}_{n}.html'
        open(f,'w').write(f'<meta charset=utf8><style>{CSS}</style><div id=p class="p" style="--w:{w_};--h:{h_};background:{bg}">{h}</div>');L.append([k,n,w_*4,h_*4])
json.dump(L,open('list.json','w'))
