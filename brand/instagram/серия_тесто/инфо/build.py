# Инфо-карусель «Тесто»: фото + тонкие золотые указатели, минимум текста. 1080×1350 @2x
import math,os
F='/home/user/Ataria/brand/product/sm23/kaspi_cards/v4_новый_год/_src/fonts'
R=os.path.abspath('../raw')
G='#e3cd98'
CSS=f'''@font-face{{font-family:T;src:url(file://{F}/TenorSans.ttf)}}
body{{margin:0}}.s{{width:1080px;height:1350px;position:relative;overflow:hidden;background:#0d2a22}}
.bg{{position:absolute;inset:0;width:1080px;height:1350px;object-fit:cover}}
.lab{{font:400 22px T;fill:{G};letter-spacing:.16em;paint-order:stroke;stroke:rgba(5,20,15,.55);stroke-width:3px}}'''
def callout(x0,y0,x1,y1,text,anchor='start',dx=10):
    tx=x1+(dx if anchor=='start' else -dx)
    return f'''<circle cx="{x0}" cy="{y0}" r="4" fill="{G}"/><circle cx="{x0}" cy="{y0}" r="9" fill="none" stroke="{G}" stroke-opacity=".5"/>
<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y1}" stroke="{G}" stroke-width="1.2"/>
<text x="{tx}" y="{y1+7}" class="lab" text-anchor="{anchor}">{text}</text>'''
def planet():
    cx,cy,Rr=541,668,190;r=Rr/4;d=62;pts=[]
    for i in range(1441):
        t=i/1440*2*math.pi
        pts.append(f"{cx+(Rr-r)*math.cos(t)+d*math.cos((Rr-r)/r*t):.1f},{cy+(Rr-r)*math.sin(t)-d*math.sin((Rr-r)/r*t):.1f}")
    return f'''<defs><linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="#b8863a"/><stop offset="1" stop-color="#8a5f25"/></linearGradient>
<filter id="gl"><feGaussianBlur stdDeviation="1.2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<marker id="a" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,1 L9,5 L0,9" fill="none" stroke="{G}" stroke-width="1.4"/></marker></defs>
<circle cx="{cx}" cy="{cy}" r="{Rr-r:.0f}" fill="none" stroke="#9a6d2e" stroke-opacity=".8" stroke-width="1.6" stroke-dasharray="4 8"/>
<path d="M{' L'.join(pts)}" fill="none" stroke="url(#g)" stroke-width="2.6" filter="url(#gl)"/>
<path d="M{cx+250},{cy-120} A 280 280 0 0 1 {cx+255},{cy+110}" fill="none" stroke="{G}" stroke-width="1.3" marker-end="url(#a)"/>'''+callout(cx,cy-305,cx,cy-420,'')+f'<text x="{cx}" y="{cy-440}" class="lab" text-anchor="middle">ПЛАНЕТАРНОЕ ВРАЩЕНИЕ</text>'
LOGO=f'<img src="file://{os.path.abspath("ataria_logo_white.svg")}" style="position:absolute;left:50%;bottom:64px;width:170px;transform:translateX(-50%);opacity:.9">'
SL=[('01','1.png',callout(425,700,300,860,'КРЮК · 1–2','end'),''),
    ('02','3.png',planet(),''),
    ('03','2.png','',''),
    ('04','i3_pills.png',callout(608,344,470,250,'ТЕСТО','end')+callout(608,484,470,450,'КРЕМЫ','end')+callout(608,620,470,650,'НАЧИНКИ','end')+callout(765,1135,765,1215,'')+'<text x="765" y="1252" class="lab" text-anchor="middle">ТАЙМЕР ДО 15 МИНУТ</text>',''),
    ('05','6.png','',''),
    ('06','i6_cream.png',callout(330,580,160,300,'ВЕНЧИК · 1–MAX'),''),
    ('07','i5_rolls.png','',LOGO)]
html='<!doctype html><html><head><meta charset="utf-8"><style>'+CSS+'</style></head><body>'
for n,img,svg,extra in SL:
    html+=f'<div class="s" id="s{n}"><img class="bg" src="file://{R}/{img}"><svg width="1080" height="1350" style="position:absolute;inset:0">{svg}</svg>{extra}</div>'
open('slides.html','w').write(html+'</body></html>')
