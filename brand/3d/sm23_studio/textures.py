"""Текстуры: логотип из официального SVG, дисплей 00:30, шкала P-0-6, замок."""
import cairosvg, math, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
D=os.path.dirname(os.path.abspath(__file__)); B=os.path.dirname(os.path.dirname(D))
F=B+'/fonts_hand/Montserrat[wght].ttf'
def font(s,w=600):
    f=ImageFont.truetype(F,s); f.set_variation_by_axes([w]); return f
svg=open(B+'/logo/ataria_logo_text.svg').read().replace('currentColor','#ffffff')
cairosvg.svg2png(bytestring=svg.encode(),write_to=D+'/tex/logo.png',output_width=2400)
# --- дисплей (6.1 x 4.4 см)
W,H=1464,1056; im=Image.new('RGB',(W,H),(0,0,0)); d=ImageDraw.Draw(im)
def seg(x,y,w,h,t,on,c):
    s=h*0.08; g=t*0.18
    def P(px,py): return (x+px+s*(1-py/h), y+py)
    def hz(yc,x0,x1): return [P(x0+g,yc),P(x0+g+t/2,yc-t/2),P(x1-g-t/2,yc-t/2),P(x1-g,yc),P(x1-g-t/2,yc+t/2),P(x0+g+t/2,yc+t/2)]
    def vt(xc,y0,y1): return [P(xc,y0+g),P(xc+t/2,y0+g+t/2),P(xc+t/2,y1-g-t/2),P(xc,y1-g),P(xc-t/2,y1-g-t/2),P(xc-t/2,y0+g+t/2)]
    L,R,T,M,Bt=t/2,w-t/2,t/2,h/2,h-t/2
    A={'a':hz(T,L,R),'b':vt(R,T,M),'c':vt(R,M,Bt),'d':hz(Bt,L,R),'e':vt(L,M,Bt),'f':vt(L,T,M),'g':hz(M,L,R)}
    for k in on: d.polygon(A[k],fill=c)
d.rounded_rectangle((130,95,1334,575),14,fill=(34,24,205)); c=(232,244,255); dw,dh=205,370; y0=150; xs=[215,475,790,1050]
for x,n in zip(xs,'0030'): seg(x,y0,dw,dh,40,{'0':'abcdef','3':'abcdg'}[n],c)
for yy in (y0+110,y0+240): d.ellipse((718,yy,754,yy+36),fill=c)
glow=im.filter(ImageFilter.GaussianBlur(26)).point(lambda v:int(v*.35))
from PIL import ImageChops
r,g,b=glow.split(); glow=Image.merge('RGB',(r.point(lambda v:int(v*.45)),g.point(lambda v:int(v*.55)),b))
im=im; d=ImageDraw.Draw(im); g2=(120,140,215)
for x,t in ((420,'TIME'),(732,'+'),(1044,'-')):
    d.ellipse((x-105,740,x+105,950),outline=g2,width=8)
    if t=='TIME': d.text((x,845),t,font=font(64,600),fill=g2,anchor='mm')
    else:
        d.rectangle((x-36,840,x+36,850),fill=g2)
        if t=='+': d.rectangle((x-5,809,x+5,881),fill=g2)
im.save(D+'/tex/display.png')
# --- шкала: чёрные символы на прозрачном (диаметр 8.8 см)
N=2048; im=Image.new('RGBA',(N,N),(0,0,0,0)); d=ImageDraw.Draw(im); C=N/2; R=N/2*0.835
d.arc((C-R,C-R,C+R,C+R),-90+8,-90+212,fill=(0,0,0,255),width=6)
for a,t in ((-32,'P'),(3,'0'),(40,'1'),(75,'2'),(111,'3'),(147,'4'),(182,'5'),(218,'6')):
    x=C+R*math.sin(math.radians(a)); y=C-R*math.cos(math.radians(a)); q=62
    d.ellipse((x-q,y-q,x+q,y+q),fill=(0,0,0,0)); d.ellipse((x-q,y-q,x+q,y+q),outline=(0,0,0,255),width=10)
    d.text((x,y),t,font=font(86,600),fill=(0,0,0,255),anchor='mm')
im.save(D+'/tex/dial.png')
# --- замок (2.6 x 1.5 см)
im=Image.new('RGBA',(1040,600),(0,0,0,0)); d=ImageDraw.Draw(im); w=(235,238,242,255)
d.rectangle((60,300,300,520),outline=w,width=30); d.arc((130,110,340,350),180,385,fill=w,width=28); d.line((144,225,144,310),fill=w,width=28)
d.arc((-60,-560,900,500),25,82,fill=w,width=22)
im.save(D+'/tex/lock.png')
