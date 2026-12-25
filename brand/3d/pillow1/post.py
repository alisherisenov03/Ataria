# frames -> finished reel: hands, titles, callouts, end card.  usage: post.py framesdir out.mp4 [only_frame ...] (stills go to framesdir/../st_XXXX.jpg)
import sys,os,subprocess,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont,ImageFilter
R=os.path.abspath(__file__).split('/brand/')[0]+'/brand/'; FR,OUT=sys.argv[1:3]; ONLY=[int(x) for x in sys.argv[3:]]
W,H=1080,1920; FPS=24; N=468; END=N+48
FP=R+'photos/pillow1_silk/_src/fonts/CormorantGaramond[wght].ttf'
def font(s,w=600): f=ImageFont.truetype(FP,s); f.set_variation_by_axes([w]); return f
def layer(draw):                                # white art + soft shadow, premultiplied float
    m=Image.new('L',(W,H),0); draw(ImageDraw.Draw(m)); sh=np.asarray(m.filter(ImageFilter.GaussianBlur(9)),np.float32)/255*.6
    return np.asarray(m,np.float32)[...,None]/255,np.minimum(sh,1)[...,None]
def lines(d,x,y,L,anchor='la',gap=1.0):
    for t,s,w in L: f=font(s,w); d.text((x,y),t,font=f,fill=255,anchor=anchor); y+=int(s*1.12*gap)
def arc(d,p0,p1,p2):                            # curved arrow p0->p2
    q=[((1-u)**2*p0[0]+2*u*(1-u)*p1[0]+u*u*p2[0],(1-u)**2*p0[1]+2*u*(1-u)*p1[1]+u*u*p2[1]) for u in np.linspace(0,1,60)]; d.line(q,fill=255,width=4,joint='curve')
    v=np.array(p2,float)-p1; v/=np.linalg.norm(v); n=np.array([-v[1],v[0]]); e=np.array(p2,float); d.polygon([tuple(e+v*6),tuple(e-v*20+n*10),tuple(e-v*20-n*10)],fill=255)
def t1(d):
    lines(d,662,850,[('СОЗДАНА ДЛЯ',45,700),('КОМФОРТА',62,700),('КАЖДЫЙ ДЕНЬ',46,700)]); arc(d,(840,825),(830,705),(700,685)); arc(d,(840,1055),(830,1180),(700,1200))
def call(x,y,t,px,py,s=58):                     # label with a rule on the side of the target, so the leader never crosses the text
    def f(d):
        F=font(s,700); w=d.textlength(t,font=F); d.text((x,y),t,font=F,fill=255,anchor='ls'); ry=y+18 if py>y else y-s; ex=x+w if px>x+w/2 else x
        d.line([(x,ry),(x+w,ry)],fill=255,width=3); d.line([(ex,ry),(px,py)],fill=255,width=3); d.ellipse((px-8,py-8,px+8,py+8),fill=255); d.ellipse((px-20,py-20,px+20,py+20),outline=255,width=3)
    return f
def t3(d): lines(d,646,800,[('Настоящий',72,600),('комфорт',72,600),('начинается',72,600),('с ATARIA',78,700)])
def t4(d): lines(d,W//2,330,[('Съёмный чехол',84,600),('на молнии',84,600)],'ma')
def t5(d): lines(d,W//2,250,[('Шёлковая наволочка',98,700),('в подарок',98,700)],'ma')
CUES=[(3.3,6.9,t1),(7.8,9.7,call(60,300,'Стёжка «ромб»',560,470)),(8.1,9.7,call(90,1420,'Пена с эффектом памяти',330,1200)),(8.4,9.7,call(330,1160,'Мягкая ткань',870,900)),(11.75,13.35,t3),(14.3,15.75,t4),(17.1,99,t5)]
C=[(a,b,layer(f)) for a,b,f in CUES]
ease=lambda u:(lambda t:t*t*(3-2*t))(min(max(u,0),1))
hd=cv2.imread(R+'3d/pillow1/assets/hands.png',-1)[:,:,[2,1,0,3]].astype(np.float32); s=.78; hd=cv2.resize(hd,None,fx=s,fy=s,interpolation=cv2.INTER_AREA)
def hands(im,t):
    if t>1.0: return im
    k=ease(t/.95)**1.3; x0=W-hd.shape[1]+int(k*330); y0=1080+int(k*760); h=min(hd.shape[0],H-y0); w=min(hd.shape[1],W-x0)
    if h<=0 or w<=0: return im
    p=hd[:h,:w].copy(); b=int(k*14); p[...,:3]*=p[...,3:]/255
    if b>1: p=cv2.blur(p,(b//2+1,b))
    im[y0:y0+h,x0:x0+w]=im[y0:y0+h,x0:x0+w]*(1-p[...,3:]/255)+p[...,:3]*np.float32([.97,.95,.93]); return im
def frame(i):
    i=min(i,N-1); p=lambda k:f'{FR}/{k:04d}.jpg'
    if os.path.exists(p(i)): im=np.asarray(Image.open(p(i)).convert('RGB'))
    else:                                       # slow parts: optical-flow midpoint
        a,b=[np.asarray(Image.open(p(k)).convert('RGB')) for k in (i-1,min(i+1,N-2))]; g=[cv2.cvtColor(z,cv2.COLOR_RGB2GRAY) for z in (a,b)]
        fl=cv2.DISOpticalFlow_create(1).calc(*g,None); yy,xx=np.mgrid[:a.shape[0],:a.shape[1]].astype(np.float32); m=lambda z,k:cv2.remap(z,xx+k*fl[...,0],yy+k*fl[...,1],cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
        im=np.clip((m(a,-.5)+m(b,.5))/2,0,255).astype(np.uint8)
    im=cv2.resize(im,(W,H),interpolation=cv2.INTER_LANCZOS4); b=cv2.GaussianBlur(im,(0,0),1.6); return cv2.addWeighted(im,1.45,b,-.45,0).astype(np.float32)
lg=Image.open(R+'ataria_logo_reference.jpg').convert('L'); lg=lg.crop(lg.point(lambda v:255*(v>90)).getbbox()); lg=lg.resize((560,int(560*lg.height/lg.width)),Image.LANCZOS)
def endcard():
    c=Image.new('RGB',(W,H),(243,234,226)); wine=(125,58,69); c.paste(wine,((W-560)//2,690),lg); d=ImageDraw.Draw(c); y=1190
    d.text((W//2,y),'Директ  ·  Kaspi  ·  WhatsApp',font=font(62,600),fill=wine,anchor='mm'); return np.asarray(c,np.float32)
EC=endcard()
def comp(i):
    t=i/FPS; im=hands(frame(i),t)
    g=np.exp(-((t-SW)/.10)**2)*.55               # soft glint while the cover changes, pillow is edge-on
    im=im+(255-im)*g
    for a,b,(m,sh) in C:
        k=ease((t-a)/.45)*ease((b-t)/.3)
        if k>0: im=im*(1-sh*k*.75); im=im*(1-m*k)+np.float32([255,252,246])*m*k
    e=ease((t-19.3)/.5); return np.clip(im*(1-e)+EC*e,0,255).astype(np.uint8)
E3=lambda u:u**3*(u*(6*u-15)+10); SW=next(15.7+1.5*u for u in np.linspace(0,1,2000) if -262-144*E3(u)<=-359)
if ONLY:
    for i in ONLY: Image.fromarray(comp(i)).save(f'{FR}/../st_{i:04d}.jpg',quality=92)
else:
    from concurrent.futures import ThreadPoolExecutor as T
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-crf','16','-preset','medium','-pix_fmt','yuv420p','-movflags','+faststart',OUT],stdin=subprocess.PIPE)
    with T(3) as ex:
        for k in range(0,END,12):
            for z in ex.map(comp,range(k,min(k+12,END))): p.stdin.write(z.tobytes())
    p.stdin.close(); p.wait()
