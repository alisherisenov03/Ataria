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
W,H=2928,2112; import numpy as np
from PIL import ImageChops
def seg(d,x,y,w,h,t,on,c):
    s=h*0.08; g=t*0.16
    def P(px,py): return (x+px+s*(1-py/h), y+py)
    def hz(yc,x0,x1): return [P(x0+g,yc),P(x0+g+t/2,yc-t/2),P(x1-g-t/2,yc-t/2),P(x1-g,yc),P(x1-g-t/2,yc+t/2),P(x0+g+t/2,yc+t/2)]
    def vt(xc,y0,y1): return [P(xc,y0+g),P(xc+t/2,y0+g+t/2),P(xc+t/2,y1-g-t/2),P(xc,y1-g),P(xc-t/2,y1-g-t/2),P(xc-t/2,y0+g+t/2)]
    L,R,T,M,Bt=t/2,w-t/2,t/2,h/2,h-t/2
    A={'a':hz(T,L,R),'b':vt(R,T,M),'c':vt(R,M,Bt),'d':hz(Bt,L,R),'e':vt(L,M,Bt),'f':vt(L,T,M),'g':hz(M,L,R)}
    for k in on: d.polygon(A[k],fill=c)
# синяя подложка: ярче в центре, темнее к краям, как у подсвеченного табло
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); u=(xx-1464)/1204; v=(yy-670)/480
k=np.clip(1.08-.42*(u**2*.8+v**2*.7),.35,1.1)[...,None]; blue=np.array([24,20,215],np.float32)*k; blue[...,1]+=18*np.clip(1-(u**2+v**2),0,1)
win=Image.new('L',(W,H),0); ImageDraw.Draw(win).rounded_rectangle((260,190,2668,1150),24,fill=255)
im=Image.composite(Image.fromarray(np.clip(blue,0,255).astype(np.uint8)),Image.new('RGB',(W,H),(0,0,0)),win); d=ImageDraw.Draw(im)
xs=[430,950,1580,2100]; dw,dh,y0,tk=410,740,300,82
for x in xs: seg(d,x,y0,dw,dh,tk,'abcdefg',(30,26,150)); d.ellipse((x+dw+22,y0+dh-60,x+dw+76,y0+dh-6),fill=(30,26,150))   # незажжённые сегменты
on=Image.new('L',(W,H),0); o=ImageDraw.Draw(on)
for x,n in zip(xs,'0030'): seg(o,x,y0,dw,dh,tk,{'0':'abcdef','3':'abcdg'}[n],255)
for q in (y0+205,y0+475): o.ellipse((1438,q,1508,q+70),fill=255)
halo=np.asarray(on.filter(ImageFilter.GaussianBlur(46)),np.float32)[...,None]/255; core=np.asarray(on.filter(ImageFilter.GaussianBlur(3)),np.float32)[...,None]/255; wn=np.asarray(win,np.float32)[...,None]/255
a=np.asarray(im,np.float32); a=a+halo*wn*np.array([70,95,60],np.float32); inner=np.asarray(on.filter(ImageFilter.GaussianBlur(20)),np.float32)[...,None]/255
a=a*(1-core)+core*(np.array([196,216,255],np.float32)+np.array([55,38,0],np.float32)*np.clip(inner*1.3-.3,0,1))
im=Image.fromarray(np.clip(a,0,255).astype(np.uint8)); bt=Image.new('L',(W,H),0); d=ImageDraw.Draw(bt)
for x,t in ((840,'TIME'),(1464,'+'),(2088,'-')):
    d.ellipse((x-215,1470,x+215,1900),outline=255,width=17)
    if t=='TIME': d.text((x,1688),t,font=font(136,600),fill=255,anchor='mm')
    else:
        d.rounded_rectangle((x-78,1675,x+78,1697),8,fill=255)
        if t=='+': d.rounded_rectangle((x-11,1608,x+11,1764),8,fill=255)
g=np.asarray(bt.filter(ImageFilter.GaussianBlur(28)),np.float32)[...,None]/255; b=np.asarray(bt,np.float32)[...,None]/255; a=np.asarray(im,np.float32); a=a+g*np.array([22,26,120],np.float32); a=a*(1-b)+b*np.array([120,150,255],np.float32)
Image.fromarray(np.clip(a,0,255).astype(np.uint8)).save(D+'/tex/display.png')
# --- шкала: чёрные символы на прозрачном (диаметр 8.8 см)
N=2048; im=Image.new('RGBA',(N,N),(0,0,0,0)); d=ImageDraw.Draw(im); C=N/2; R=N/2*0.835
d.arc((C-R,C-R,C+R,C+R),-90+8,-90+212,fill=(0,0,0,255),width=9)
for a,t in ((-32,'P'),(3,'0'),(40,'1'),(75,'2'),(111,'3'),(147,'4'),(182,'5'),(218,'6')):
    x=C+R*math.sin(math.radians(a)); y=C-R*math.cos(math.radians(a)); q=80
    d.ellipse((x-q,y-q,x+q,y+q),fill=(0,0,0,0)); d.ellipse((x-q,y-q,x+q,y+q),outline=(0,0,0,255),width=13)
    d.text((x,y),t,font=font(118,700),fill=(0,0,0,255),anchor='mm')
im.save(D+'/tex/dial.png')
# --- замок (2.6 x 1.5 см)
im=Image.new('RGBA',(1040,600),(0,0,0,0)); d=ImageDraw.Draw(im); w=(235,238,242,255)
d.rectangle((60,300,300,520),outline=w,width=30); d.arc((130,110,340,350),180,385,fill=w,width=28); d.line((144,225,144,310),fill=w,width=28)
d.arc((-60,-560,900,500),25,82,fill=w,width=22)
im.save(D+'/tex/lock.png')
