"""Подписи и логотип поверх кадров. python captions.py IN OUT"""
import os,sys,math,json; import numpy as np; from PIL import Image,ImageDraw,ImageFont; from timeline import CAPTIONS,LOGO,TOTAL,speed
H=os.path.dirname(os.path.abspath(__file__)); TEN=os.path.join(H,'../../product/sm23/kaspi_cards/v4_новый_год/_src/fonts/TenorSans.ttf'); BE=(244,241,236); FD=8
def al(f,a,b): k=min((f-a)/FD,(b-f)/FD,1.0); return 0 if k<=0 else .5-.5*math.cos(math.pi*k)
TR=json.load(open(os.path.join(H,'track.json'))); PX=300   # форма корпуса и камера; PX — точек текста на сантиметр
def decal(t,cx=13.4,z0=23.55):
    """Надпись как печать на корпусе: точки текста в сантиметрах сцены (один раз на запуск)."""
    p,q=t.split('\n'); W,h=int(6.9*PX),int(2.5*PX); M=Image.new('L',(W,h),0); d=ImageDraw.Draw(M)
    def ln(c,y,s,tr,fit):
        f=ImageFont.truetype(TEN,int(s*PX)); k=s*PX*tr; w=sum(d.textlength(i,font=f)+k for i in c)-k
        if fit and w>fit*PX: return ln(c,y,s*fit*PX/w,tr,None)
        x=(W-w)/2
        for i in c: d.text((x,y*PX),i,font=f,fill=255); x+=d.textlength(i,font=f)+k
    ln(p,0,1.0,.12,6.2); ln(q,1.42,.62,.10,6.2)
    A=np.asarray(M,float)/255; X,Z=np.meshgrid(cx-W/2/PX+np.arange(W)/PX,z0-np.arange(h)/PX)
    return A.ravel(),np.stack([X,np.interp(X,TR['xs'],TR['ys'])-.01,Z,np.ones_like(X)]).reshape(4,-1)
def put(im,D,f,op=1,n=5):
    """Проекция точек через камеру кадра; n положений внутри выдержки дают ту же смазку, что в рендере."""
    A,X=D; W,HH=im.size; sh=.22/speed(f); P=lambda g:np.array(TR['P'][str(g)]).reshape(3,4); acc=np.zeros(W*HH)
    for u in np.linspace(-sh/2,sh/2,n):
        M=P(f)+(P(f+1)-P(f) if u>0 else P(f)-P(f-1))*u; x,y,w=M@X; x=(x/w*.5+.5)*W; y=(.5-y/w*.5)*HH; ok=(x>=0)&(x<W)&(y>=0)&(y<HH); i=y[ok].astype(int)*W+x[ok].astype(int)
        s=np.bincount(i,A[ok],W*HH); c=np.bincount(i,minlength=W*HH); acc+=s/np.maximum(c,1)/n
    a=acc.reshape(HH,W,1)*.93*op; b=np.asarray(im.convert('RGB'),float); return Image.fromarray((b*(1-a)+np.array((226,225,221))*a+.5).astype('uint8')).convert('RGBA')
def text(L,t,cy,size,tr,a,rise,cx=.5):
    if '\n' in t:
        # две строки: крупная и поясняющая, черта только под второй
        p,q=t.split('\n'); W=L.width; f=ImageFont.truetype(TEN,size); d=ImageDraw.Draw(L); w=max(sum(d.textlength(c,font=f)+size*tr for c in x) for x in (p,q))
        cx=min(max(cx,(w/2+W*.05)/W),1-(w/2+W*.05)/W); line(L,p,cy,size,tr,a,rise,cx,False); return line(L,q,cy+size*1.75,size,tr,a,rise,cx,True)
    line(L,t,cy,size,tr,a,rise,cx,True)
def fit(t,W,m=.86,hi=.042):
    # крупно, но с полями: самая длинная строка не шире m кадра
    f=ImageFont.truetype(TEN,200); w=max(sum(f.getlength(c)+40 for c in x)-40 for x in t.split('\n'))/200; return int(W*min(hi,m/w))
def line(L,t,cy,size,tr,a,rise,cx,rule):
    # мягкая тень под текстом, чтобы читался поверх металла
    from PIL import ImageFilter
    f=ImageFont.truetype(TEN,size); k=size*tr; d=ImageDraw.Draw(L); w=sum(d.textlength(c,font=f)+k for c in t)-k; mid=L.width*cx; x0=mid-w/2; y=cy-size/2+rise
    for col,blur in (((0,18,12,int(170*a)),True),((*BE,int(255*a)),False)):
        T=Image.new('RGBA',L.size,(0,0,0,0)) if blur else L; e=ImageDraw.Draw(T); x=x0
        for c in t: e.text((x,y),c,font=f,fill=col); x+=e.textlength(c,font=f)+k
        lw=L.width*.06; rule and e.line([(mid-lw/2,y+size*1.6),(mid+lw/2,y+size*1.6)],fill=col,width=2)
        if blur: T=T.filter(ImageFilter.GaussianBlur(size*.35)); L.alpha_composite(T); L.alpha_composite(T)
def main(s,o):
    os.makedirs(o,exist_ok=True); lg=Image.open(os.path.join(H,'tex/logo.png')).convert('RGBA'); lg=lg.crop(lg.getbbox()); DC=None
    for f in range(TOTAL):
        p=f'{s}/f{f:04d}.png'
        if not os.path.exists(p): continue
        im=Image.open(p).convert('RGBA'); W,HH=im.size; L=Image.new('RGBA',im.size,(0,0,0,0))
        for a,b,t,cy in CAPTIONS:
            k=al(f,a,b)
            if cy=='disp':
                if a<=f<b: DC=DC or decal(t.upper()); im=put(im,DC,f,.5-.5*math.cos(math.pi*min(1,(b-f)/10)))      # появляется сразу, гаснет у верхнего края
            elif k: text(L,t.upper(),HH*cy,fit(t.upper(),W),.20,k,(1-k)*HH*.006)
        k=al(f,LOGO[0],LOGO[1]+30)
        if k>0: w=int(W*.42); q=lg.resize((w,int(lg.height*w/lg.width)),Image.LANCZOS); q.putalpha(q.split()[3].point(lambda v:int(v*k))); L.alpha_composite(q,((W-w)//2,int(HH*.105)))
        im.alpha_composite(L); im.convert('RGB').save(f'{o}/f{f:04d}.png',compress_level=1)
main(*sys.argv[1:3])
