# Cut a reel from clips.  usage: edit.py plan.json out.mp4 [only_second ...]
# plan: {"palette":"mocha|navy|bed","clips":[{"f":path,"a":start,"b":end,"speed":1,"x":crossfade_s,"zoom":[1,1.05]}],"titles":[{"t":[a,b],"kind":"title|callout|sub","text":[..],"y":..,"p":[px,py]}],"end":true}
import sys,os,json,subprocess,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont,ImageFilter
R=os.path.abspath(__file__).split('/brand/')[0]+'/brand/'; P=json.load(open(sys.argv[1])); OUT=sys.argv[2]; ONLY=[float(x) for x in sys.argv[3:]]; W,H,FPS=1080,1920,24
def font(s,w=600): f=ImageFont.truetype(R+'photos/pillow1_silk/_src/fonts/CormorantGaramond[wght].ttf',s); f.set_variation_by_axes([w]); return f
class Clip:
    def __init__(s,c):
        s.c=c; s.still=None
        if c['f'].endswith(('png','jpg')): im=cv2.imread(c['f']); s.still=cv2.resize(im,None,fx=1400/im.shape[1],fy=1400/im.shape[1],interpolation=cv2.INTER_AREA); s.dur=c['b']-c['a']; return
        v=cv2.VideoCapture(c['f']); s.n=int(v.get(7)); s.fps=v.get(5); s.v=v; s.pos=0; s.last=None; s.dur=(c['b']-c['a'])/c.get('speed',1); s.cache={}
    def raw(s,i):
        i=min(max(i,0),s.n-1)
        if i in s.cache: return s.cache[i]
        if i<s.pos or i>s.pos+60: s.v.set(1,i); s.pos=i
        while s.pos<=i:
            ok,f=s.v.read(); s.pos+=1
            if ok: s.last=f
        s.cache[i]=s.last
        if len(s.cache)>6: s.cache.pop(next(iter(s.cache)))
        return s.last
    def at(s,t):                                              # t seconds inside the cut
        if s.still is None: q=(s.c['a']+t*s.c.get('speed',1))*s.fps; i=int(q+1e-4); u=q-i; a=s.raw(i)
        else: u=0; a=s.still
        if u>.04 and s.c.get('speed',1)!=1:
            b=s.raw(i+1); g=[cv2.resize(cv2.cvtColor(z,6),(540,960)) for z in(a,b)]; fl=cv2.DISOpticalFlow_create(1); F=cv2.resize(fl.calc(*g,None),(a.shape[1],a.shape[0]))*(a.shape[1]/540); yy,xx=np.mgrid[:a.shape[0],:a.shape[1]].astype(np.float32); m=lambda z,k:cv2.remap(z,xx-k*F[...,0],yy-k*F[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).astype(np.float32); a=m(a,u)*(1-u)+m(b,u-1)*u
        h,w=a.shape[:2]; k=max(W/w,H/h); z=s.c.get('zoom',[1,1]); k*=z[0]+(z[1]-z[0])*t/s.dur; cx,cy=s.c.get('c',[.5,.5]); M=np.float32([[k,0,W*.5-cx*w*k],[0,k,H*.5-cy*h*k]]); M[0,2]=min(0,max(M[0,2],W-w*k)); M[1,2]=min(0,max(M[1,2],H-h*k))
        o=cv2.warpAffine(np.asarray(a,np.float32),M,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); n=s.c.get('neutral',0)
        if n:                                                 # pull coloured spill off the white fabric
            g=o.mean(2,keepdims=True); w=np.clip((g-95)/60,0,1)*np.clip((o[...,:1]-o[...,2:]+4)/8,0,1)*n; o=o*(1-w)+(g+np.float32([-1,0,1])*2)*w
        return o
clips=[Clip(c) for c in P['clips']]; T0=[];t=0
for c in clips: t-=c.c.get('x',0); T0.append(t); t+=c.dur
END=t; TOT=END+(1.9 if P.get('end',True) else 0)
class LN:                                                    # lining figures: 11, not old-style digits
    def __init__(s,d): s.d=d
    def text(s,*a,**k): s.d.text(*a,**k,features=['lnum'])
    def textlength(s,*a,**k): return s.d.textlength(*a,**k,features=['lnum'])
    def __getattr__(s,n): return getattr(s.d,n)
for x in P.get('titles',[]):                                 # titles can be tied to a clip: {"c":index,"in":s,"out":s}
    if 'c' in x: i=x['c']; j=x.get('to',i); x['t']=[T0[i]+x.get('in',clips[i].c.get('x',0)+.1),(T0[j]+clips[j].dur-x.get('out',(clips[j+1].c.get('x',0) if j+1<len(clips) else 0)))]
def layer(d_):
    m=Image.new('L',(W,H),0); d_(LN(ImageDraw.Draw(m))); sh=np.asarray(m.filter(ImageFilter.GaussianBlur(10)),np.float32)/255*.65; return np.asarray(m,np.float32)[...,None]/255,np.minimum(sh*1.3,1)[...,None]
def art(t):
    k,X=t['kind'],t['text']
    def f(d):
        if k=='title':
            s=t.get('s',92); y=t.get('y',250)
            for l in X: d.text((W//2,y),l,font=font(s,700),fill=255,anchor='ma'); y+=int(s*1.1)
        elif k=='dim':                                        # size line with ticks: p0,p1, label at 'at'
            a,b=np.float32(t['p0']),np.float32(t['p1']); v=(b-a)/np.linalg.norm(b-a); n=np.float32([-v[1],v[0]])*20; d.line([tuple(a),tuple(b)],fill=255,width=4)
            for q in(a,b): d.line([tuple(q-n),tuple(q+n)],fill=255,width=4)
            d.text(tuple(t['at']),X[0],font=font(t.get('s',78),700),fill=255,anchor=t.get('anchor','mm'))
        elif k=='sub':
            s=t.get('s',58); y=t.get('y',1560)
            for l in X: d.text((W//2,y),l,font=font(s,600),fill=255,anchor='ma'); y+=int(s*1.15)
        else:
            s=t.get('s',58); x,y=t['at']; px,py=t['p']; F=font(s,700); w=d.textlength(X[0],font=F); d.text((x,y),X[0],font=F,fill=255,anchor='ls'); ry=y+18 if py>y else y-s; ex=x+w if px>x+w/2 else x
            d.line([(x,ry),(x+w,ry)],fill=255,width=3); d.line([(ex,ry),(px,py)],fill=255,width=3); d.ellipse((px-8,py-8,px+8,py+8),fill=255); d.ellipse((px-20,py-20,px+20,py+20),outline=255,width=3)
    return layer(f)
def shade(x):                                                # soft darkening behind captions that sit on white fabric
    if x['kind']!='sub' or not x.get('grad',1): return None
    y0=x.get('y',1560)+x.get('s',58)*.6*len(x['text']); yy=np.arange(H,dtype=np.float32); return (.62*np.exp(-np.abs((yy-y0)/300)**2.4))[:,None,None]
TT=[(x['t'][0],x['t'][1],art(x),shade(x),x.get('ink')) for x in P.get('titles',[])]
sm=lambda u:(lambda t:t*t*(3-2*t))(min(max(u,0),1))
lg=Image.open(R+'ataria_logo_reference.jpg').convert('L'); lg=lg.crop(lg.point(lambda v:255*(v>90)).getbbox()); lg=lg.resize((560,int(560*lg.height/lg.width)),Image.LANCZOS)
def endcard():
    bg,ink=dict(mocha=((243,234,226),(125,58,69)),bed=((243,234,226),(125,58,69)),navy=((22,29,46),(240,238,233)))[P.get('palette','bed')]; c=Image.new('RGB',(W,H),bg); c.paste(ink,((W-560)//2,690),lg); ImageDraw.Draw(c).text((W//2,1190),'Директ  ·  Kaspi  ·  WhatsApp',font=font(62,600),fill=ink,anchor='mm'); return np.asarray(c,np.float32)[...,::-1]
EC=endcard()
def frame(t):
    im=None
    for c,a in zip(clips,T0):
        if a-1e-6<=t<a+c.dur or (c is clips[-1] and t>=a):
            f=c.at(min(t-a,c.dur-1/FPS)); x=c.c.get('x',0); im=f if im is None or x==0 else im*(1-sm((t-a)/x))+f*sm((t-a)/x)
    K=[sm((t-a)/.45)*sm((b-t)/.3) for a,b,*_ in TT]
    for k,(_,_,_,gr,_) in zip(K,TT):
        if k>0 and gr is not None: im=im*(1-gr*k)
    for k,(_,_,(m,sh),_,ink) in zip(K,TT):                    # ink 'dark': mocha text for light scenes, no shadow
        if k>0: im=im if ink else im*(1-sh*k*.7); im=im*(1-m*k)+np.float32([44,34,62] if ink else [246,252,255])*m*k
    if P.get('end',True): e=sm((t-END+.45)/.5); im=im*(1-e)+EC*e
    return np.clip(im,0,255).astype(np.uint8)
if ONLY:
    cv2.imwrite(OUT,np.hstack([cv2.resize(frame(x),(405,720),interpolation=cv2.INTER_AREA) for x in ONLY]))
else:
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int+bicubic','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-c:v','libx264','-crf','16','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',OUT],stdin=subprocess.PIPE)
    for i in range(int(TOT*FPS)): p.stdin.write(frame(i/FPS).tobytes())
    p.stdin.close(); p.wait(); print(OUT,round(TOT,2),'s')
