"""Подписи и логотип поверх кадров. python captions.py IN OUT"""
import os,sys,math; from PIL import Image,ImageDraw,ImageFont; from timeline import CAPTIONS,LOGO,TOTAL
H=os.path.dirname(os.path.abspath(__file__)); TEN=os.path.join(H,'../../product/sm23/kaspi_cards/v4_новый_год/_src/fonts/TenorSans.ttf'); BE=(244,241,236); FD=8
def al(f,a,b): k=min((f-a)/FD,(b-f)/FD,1.0); return 0 if k<=0 else .5-.5*math.cos(math.pi*k)
def text(L,t,cy,size,tr,a,rise):
    # мягкая тень под текстом, чтобы читался поверх металла
    from PIL import ImageFilter
    f=ImageFont.truetype(TEN,size); k=size*tr; d=ImageDraw.Draw(L); w=sum(d.textlength(c,font=f)+k for c in t)-k; x0=(L.width-w)/2; y=cy-size/2+rise
    for col,blur in (((0,18,12,int(170*a)),True),((*BE,int(255*a)),False)):
        T=Image.new('RGBA',L.size,(0,0,0,0)) if blur else L; e=ImageDraw.Draw(T); x=x0
        for c in t: e.text((x,y),c,font=f,fill=col); x+=e.textlength(c,font=f)+k
        lw=L.width*.06; e.line([(L.width/2-lw/2,y+size*1.6),(L.width/2+lw/2,y+size*1.6)],fill=col,width=2)
        if blur: T=T.filter(ImageFilter.GaussianBlur(size*.35)); L.alpha_composite(T); L.alpha_composite(T)
def main(s,o):
    os.makedirs(o,exist_ok=True); lg=Image.open(os.path.join(H,'tex/logo.png')).convert('RGBA'); lg=lg.crop(lg.getbbox())
    for f in range(TOTAL):
        p=f'{s}/f{f:04d}.png'
        if not os.path.exists(p): continue
        im=Image.open(p).convert('RGBA'); W,HH=im.size; L=Image.new('RGBA',im.size,(0,0,0,0)); fin=f>=LOGO[0]
        for a,b,t in CAPTIONS:
            k=al(f,a,b); k and text(L,t.upper(),HH*(.178 if fin else .215 if a==282 else .885),int(W*.034),.20,k,(1-k)*HH*.006)
        k=al(f,LOGO[0],LOGO[1]+30)
        if k>0: w=int(W*.42); q=lg.resize((w,int(lg.height*w/lg.width)),Image.LANCZOS); q.putalpha(q.split()[3].point(lambda v:int(v*k))); L.alpha_composite(q,((W-w)//2,int(HH*.105)))
        im.alpha_composite(L); im.convert('RGB').save(f'{o}/f{f:04d}.png',compress_level=1)
main(*sys.argv[1:3])
