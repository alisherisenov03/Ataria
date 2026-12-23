"""Текстуры дисплея по фото 24/25: свечение, маска цифр, печать на стекле. python tex/make_display.py"""
import os,math,numpy as np; from PIL import Image,ImageDraw,ImageFont,ImageFilter
D=os.path.dirname(os.path.abspath(__file__)); W,H=2392,1752; k=W/208.   # пиксели фото 24 -> текстура (стекло 208×170 в кадре, с поправкой ракурса)
F=ImageFont.truetype(D+'/../../../product/sm23/kaspi_cards/v4_новый_год/_src/fonts/Manrope-Medium.ttf',int(W*.052))
wx0,wx1,wy0,wy1=W*.095,W*.905,H*.185,H*.575; hh=(wy1-wy0)*.78; ww=hh*.50; t=hh*.098; sl=.115; cyc=(wy0+wy1)/2
SEG=dict(a=((0,0),(1,0)),b=((1,0),(1,1)),c=((1,1),(1,2)),d=((0,2),(1,2)),e=((0,1),(0,2)),f=((0,0),(0,1)),g=((0,1),(1,1)))
DG={'0':'abcdef','3':'abcdg'}
def seg(d,x0,s,val):
    (ax,ay),(bx,by)=SEG[s]; P=lambda u,v:(x0+u*ww+(hh/2-v*hh/2)*sl,cyc-hh/2+v*hh/2); a,b=np.array(P(ax,ay)),np.array(P(bx,by)); u=(b-a)/np.linalg.norm(b-a); n=np.array([-u[1],u[0]]); g=t*.16; a=a+u*g; b=b-u*g; h=t/2
    d.polygon([tuple(q) for q in (a,a+u*h+n*h,b-u*h+n*h,b,b-u*h-n*h,a+u*h-n*h)],fill=val)
X=[wx0+(wx1-wx0)*v for v in (.085,.300,.570,.785)]; dots=[(wx0+(wx1-wx0)*.512+q*sl*hh,cyc-q*hh) for q in (.17,-.17)]
def L(): i=Image.new('L',(W,H),0); return i,ImageDraw.Draw(i)
on,d=L(); [seg(d,x,s,255) for x,c in zip(X,'0030') for s in DG[c]]; [d.ellipse((x-t*.62,y-t*.62,x+t*.62,y+t*.62),fill=255) for x,y in dots]
gh,d=L(); [seg(d,x,s,255) for x in X for s in 'abcdefg']
win,d=L(); d.rounded_rectangle((wx0,wy0,wx1,wy1),10,fill=255)
bt,d=L(); r=W*.090; lw=int(W*.0062)
for i,s in enumerate(('TIME','+','−')):
    x,y=W*(.262+.236*i),H*.795; d.ellipse((x-r,y-r,x+r,y+r),outline=255,width=lw)
    if i==0: d.text((x,y),s,font=F,fill=255,anchor='mm')
    else:
        q=r*.36; h=lw*.8; d.rectangle((x-q,y-h,x+q,y+h),fill=255); i==1 and d.rectangle((x-h,y-q,x+h,y+q),fill=255)
A=lambda i,b=0:np.asarray(i.filter(ImageFilter.GaussianBlur(b)) if b else i).astype(float)/255
o,o1,o2,g,w,w2,b,b2=A(on,1.6),A(on,14),A(on,60),A(gh,1.5),A(win,1.5),A(win,38),A(bt,1.2),A(bt,16)
yy,xx=np.mgrid[0:H,0:W]; u=(xx-wx0)/(wx1-wx0); v=(yy-wy0)/(wy1-wy0)
# подсветка матрицы неровная: два светодиода снизу по краям, к углам темнее
bl=.50+.42*np.exp(-((u-.24)**2/.05+(v-.85)**2/.5))+.42*np.exp(-((u-.78)**2/.05+(v-.85)**2/.5)); ed=np.minimum(np.minimum(u,1-u)*9,np.minimum(v,1-v)*4.5); bl*=.62+.38*np.clip(ed,0,1)
rng=np.random.default_rng(3); bl*=1+.05*(A(Image.fromarray((rng.random((H//4,W//4))*255).astype('uint8')).resize((W,H)),2)-.5)*2
C=lambda c:np.array(c,float)[None,None]
em=(w*bl)[...,None]*C((.040,.026,.95))+((w2*(1-w))*.055)[...,None]*C((.10,.10,1))+((o1*.55+o2*.35)*w)[...,None]*C((.05,.14,1.0))+(b*.42)[...,None]*C((.34,.48,1.0))+(b2*.10)[...,None]*C((.1,.18,1))
em=em*(1-(g*w*(1-o))[...,None]*.16)
em=em*(1-o[...,None])+o[...,None]*C((.62,.93,1.0))
srgb=lambda a:np.where(a<=.0031308,12.92*a,1.055*np.clip(a,1e-9,None)**(1/2.4)-.055)
sv=lambda n,a:Image.fromarray((np.clip(srgb(np.clip(a,0,1)),0,1)*255+rng.random(a.shape)-.5).clip(0,255).astype('uint8')).save(D+'/'+n,optimize=True)
sv('disp_emit.png',em); Image.fromarray((o*255).astype('uint8')).save(D+'/disp_mask.png')
sv('disp_print.png',np.repeat((.0025+w*.007+g*w*.012+b*.42)[...,None],3,2))
