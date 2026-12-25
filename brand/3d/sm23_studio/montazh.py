"""Сборка роликов из планов live.py. python3 montazh.py ПЛАН.json КАДРЫ ВЫХОД.mp4
ПЛАН: {"clips":[["dial",0,72],...],"text":[[t0,t1,"строка|подстрока","место"],...],"logo":[t0,t1],"wav":"..."}; место: top | bottom. Слои: план -> мука -> плёнка -> титры"""
import sys, os, json, subprocess, math, numpy as np, cv2
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont
D=os.path.dirname(os.path.abspath(__file__)); B=os.path.abspath(D+'/../..'); sys.path.insert(0,D); import post
TN=B+'/product/sm23/kaspi_cards/v4_новый_год/_src/fonts/TenorSans.ttf'; W,H=1080,1920
def ez(t): t=max(0,min(1,t)); return t*t*(3-2*t)
def line(txt,size,track,col):
    f=ImageFont.truetype(TN,size); w=sum(f.getlength(c)+track for c in txt)-track; im=Image.new('RGBA',(int(w)+40,int(size*1.6)),(0,0,0,0)); d=ImageDraw.Draw(im); x=20
    for c in txt: d.text((x,size*.15),c,font=f,fill=col); x+=f.getlength(c)+track
    return im
def card(s):
    a,*b=s.split('|'); L=[line(a,84 if len(a)<14 else 74,3,(246,240,230,255))]
    if b and b[0]: L.append(line(b[0],38,2,(222,196,150,255)))
    h=sum(i.height for i in L)+6*(len(L)-1); w=max(i.width for i in L); assert w<=W-100,(s,w); im=Image.new('RGBA',(w,h),(0,0,0,0)); y=0
    for i in L: im.alpha_composite(i,((w-i.width)//2,y)); y+=i.height+6
    return im
def logo(w):
    import cairosvg, io
    s=open(B+'/logo/ataria_logo_text.svg').read().replace('currentColor','#f6f0e6'); return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=s.encode(),output_width=w))).convert('RGBA')
def over(im,g,cx,y,a):
    g=np.asarray(g).astype(np.float32); h,w=g.shape[:2]; x=int(cx-w/2); y=int(y); al=g[...,3:]/255*a; r=im[y:y+h,x:x+w].astype(np.float32); im[y:y+h,x:x+w]=(r*(1-al)+g[...,2::-1]*al).clip(0,255).astype(np.uint8)
def go(a):
    i,src,dst,J=a; cv2.setNumThreads(1); im=cv2.imread(src)
    if im.shape[1]!=W: im=cv2.resize(im,(W,H),interpolation=cv2.INTER_LANCZOS4)
    im=post.film(im,i); t=i/24
    for t0,t1,s,pos in J.get('text',[]):
        if t0<=t<t1: k=ez((t-t0)/.35)*ez((t1-t)/.28); c=card(s); y=(250 if pos=='top' else 1390)+(1-ez((t-t0)/.6))*16; over(im,c,W/2,y,k)
    if J.get('logo') and J['logo'][0]<=t<J['logo'][1]:
        t0,t1=J['logo'][:2]; k=ez((t-t0)/.8); g=logo(430); over(im,g,W/2,J['logo'][2] if len(J['logo'])>2 else 300,k)
        for n,s in enumerate(J.get('end','').split('|')):
            if s: c=line(s,40 if n==0 else 32,3,(222,196,150,255)); over(im,c,W/2,(J['logo'][2] if len(J['logo'])>2 else 300)+92+n*62,ez((t-t0-.35-.2*n)/.7))
    b=J.get('black',.0)
    if b and i>=J['n']-int(b*24): im=(im*(1-ez((i-(J['n']-int(b*24)))/max(1,int(b*24)-1)))).astype(np.uint8)
    cv2.imwrite(dst,im)
if __name__=='__main__':
    J=json.load(open(sys.argv[1])); L=sys.argv[2]; out=sys.argv[3]; tmp=sys.argv[1][:-5]+'_f'; os.makedirs(tmp,exist_ok=True); [os.remove(tmp+'/'+q) for q in os.listdir(tmp)]
    S=[f'{L}/{c}/f{f:04d}.png' for c,a,b in J['clips'] for f in range(a,b)]; miss=[s for s in S if not os.path.exists(s)]; assert not miss,('нет кадров',len(miss),miss[:3]); J['n']=len(S)
    with Pool(int(os.environ.get('NP','4'))) as p: p.map(go,[(i,s,f'{tmp}/{i:04d}.png',J) for i,s in enumerate(S)],2)
    subprocess.run(['ffmpeg','-y','-v','error','-framerate','24','-i',tmp+'/%04d.png','-i',J['wav'],'-c:v','libx264','-crf',str(J.get('crf',17)),'-preset','medium','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-vf','scale=out_color_matrix=bt709:out_range=tv','-af','volume=-1.2dB,alimiter=limit=0.84:level=0','-ar','48000','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',out],check=True); print(out,len(S)/24)
