# Монтаж «нежных» роликов ATARIA из реальной съёмки: кадрирование, тёплая пастельная грейдинг-обработка,
# рукописный текст с цветными эмодзи, мягкие переходы. Выход 1080x1920, H.264 CRF 16 (без заметной потери).
import os, sys, json, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
H=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.join(H,'..'); TMP='/tmp/claude-0/-home-user-Ataria/35acc8e7-3670-50d9-bc8d-f2f812161a25/scratchpad/build'
os.makedirs(TMP,exist_ok=True)
FH='/home/user/Ataria/brand/fonts_hand/'
FONTS={'caveat':FH+'Caveat[wght].ttf','marck':FH+'MarckScript-Regular.ttf','bad':FH+'BadScript-Regular.ttf'}
EM=ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf',109)
SRC={'v2':os.path.join(ROOT,'исходник_2_морковь.mp4'),'v3':os.path.join(ROOT,'исходник_3_пирог_вертикальный.mp4')}
W,HH,FPS=1080,1920,30
GRADE=("eq=brightness=0.025:contrast=0.96:saturation=1.06:gamma=1.03,"
       "colorbalance=rs=0.03:gs=0.01:bs=-0.02:rm=0.03:bm=-0.02:rh=0.02:bh=-0.01,"
       "curves=all='0/0.04 0.5/0.53 1/0.98',"
       "unsharp=5:5:0.45:5:5:0.0")
def emoji(ch,h):
    im=Image.new('RGBA',(170,170),(0,0,0,0)); ImageDraw.Draw(im).text((0,0),ch,font=EM,embedded_color=True)
    im=im.crop(im.getbbox()); return im.resize((max(1,int(im.width*h/im.height)),h),Image.LANCZOS)
def text_png(lines,path,y=300,font='caveat',size=126,color=(255,255,255),glow=(105,50,60)):
    """lines: list of (text, emoji or None). Белый рукописный текст с мягким розовым свечением."""
    im=Image.new('RGBA',(W,HH),(0,0,0,0)); F=ImageFont.truetype(FONTS[font],size)
    if font=='caveat': F.set_variation_by_axes([700])
    layer=Image.new('RGBA',(W,HH),(0,0,0,0)); d=ImageDraw.Draw(layer)
    items=[]; yy=y
    for t,e in lines:
        tw=d.textlength(t,font=F); em=emoji(e,int(size*0.78)) if e else None
        total=tw+(18+em.width if em else 0); x=(W-total)/2
        d.text((x,yy),t,font=F,fill=color+(255,)); items.append((em,int(x+tw+18),int(yy+size*0.22))); yy+=int(size*1.18)
    a=layer.split()[3]
    sh=Image.new('RGBA',(W,HH),glow+(0,)); sh.putalpha(a.filter(ImageFilter.GaussianBlur(12)).point(lambda v:min(255,int(v*2.3))))
    sh2=Image.new('RGBA',(W,HH),(60,30,35,0)); sh2.putalpha(a.filter(ImageFilter.GaussianBlur(3)).point(lambda v:int(v*0.55)))
    im=Image.alpha_composite(im,sh); im=Image.alpha_composite(im,sh2.transform(sh2.size,Image.AFFINE,(1,0,-2,0,1,-3)))
    im=Image.alpha_composite(im,layer)
    for em,x,yv in items:
        if em: im.alpha_composite(em,(x,yv))
    im.save(path)
def snow_png_seq(dur,path):
    """Падающий снег (мягкие хлопья) как прозрачное видео."""
    n=int(dur*FPS); rng=np.random.default_rng(7); N=140
    x=rng.uniform(0,W,N); y=rng.uniform(-HH,HH,N); r=rng.uniform(3,10,N); v=r*1.6+rng.uniform(1,3,N); ph=rng.uniform(0,6.28,N)
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgba','-s',f'{W}x{HH}','-r',str(FPS),'-i','-','-c:v','qtrle',path],stdin=subprocess.PIPE)
    base=Image.new('RGBA',(W,HH))
    for k in range(n):
        im=Image.new('RGBA',(W,HH),(0,0,0,0)); d=ImageDraw.Draw(im)
        yy=(y+v*k)%(HH+40)-20; xx=x+np.sin(ph+k*0.05)*18
        for i in range(N):
            al=int(150+100*(r[i]/10)); d.ellipse((xx[i]-r[i],yy[i]-r[i],xx[i]+r[i],yy[i]+r[i]),fill=(255,255,255,al))
        im=im.filter(ImageFilter.GaussianBlur(1.6)); p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait()
def segment(name,src,start,dur,crop,speed=1.0,texts=(),snow=False,zoom=0.0):
    """crop=(x,y,w,h) в координатах 720x1280; zoom — медленный наезд за сегмент (0.04 = +4%)."""
    out=os.path.join(TMP,name+'.mp4'); x,y,w,h=crop
    vf=f"crop={w}:{h}:{x}:{y},scale={W}:{HH}:flags=lanczos,"
    if zoom: vf+=f"scale=w='{W}*(1+{zoom}*t/{dur})':h=-1:eval=frame:flags=lanczos,crop={W}:{HH},"
    vf+=GRADE+f",setpts=PTS/{speed},fps={FPS},trim=0:{dur},setpts=PTS-STARTPTS,format=yuv420p"
    inputs=['-ss',str(start),'-t',str(dur*speed+0.5),'-i',SRC[src]]; fc=f"[0:v]{vf}[b]"; last='b'; k=1
    for i,(png,t0,t1) in enumerate(texts):
        inputs+=['-loop','1','-t',str(dur),'-i',png]
        fc+=f";[{k}:v]format=rgba,fade=t=in:st={t0}:d=0.5:alpha=1,fade=t=out:st={t1-0.4}:d=0.4:alpha=1[t{i}];[{last}][t{i}]overlay=0:0:enable='between(t,{t0},{t1})'[o{i}]"; last=f'o{i}'; k+=1
    if snow:
        sp=os.path.join(TMP,'snow.mov')
        if not os.path.exists(sp): snow_png_seq(12,sp)
        inputs+=['-i',sp]; fc+=f";[{last}][{k}:v]overlay=0:0:shortest=1[sn]"; last='sn'; k+=1
    cmd=['ffmpeg','-v','error','-y']+inputs+['-filter_complex',fc,'-map',f'[{last}]','-an','-c:v','libx264','-preset','slow','-crf','12','-pix_fmt','yuv420p','-r',str(FPS),'-t',str(dur),out]
    subprocess.run(cmd,check=True); return out,dur
def join(parts,out,xf=0.35):
    """Склейка с мягкими переходами (fade)."""
    if len(parts)==1:
        subprocess.run(['ffmpeg','-v','error','-y','-i',parts[0][0],'-c:v','libx264','-preset','slow','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',out],check=True); return
    inputs=[]; fc=''; acc=parts[0][1]; last='0:v'
    for p,_ in parts: inputs+=['-i',p]
    for i in range(1,len(parts)):
        off=acc-xf; fc+=f"[{last}][{i}:v]xfade=transition=fade:duration={xf}:offset={off:.3f}[x{i}];"; last=f'x{i}'; acc+=parts[i][1]-xf
    fc=fc.rstrip(';')
    subprocess.run(['ffmpeg','-v','error','-y']+inputs+['-filter_complex',fc,'-map',f'[{last}]','-c:v','libx264','-preset','slow','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',out],check=True)

# ===== Стиль A «журнальный» (утверждён владельцем): мелкая подпись капсом + крупный тонкий курсив =====
FH2='/home/user/Ataria/brand/fonts_hand/'
def _f(name,size,w=None):
    f=ImageFont.truetype(FH2+name,size)
    if w: f.set_variation_by_axes([w])
    return f
def text_a(label,lines,path,y=250,big=112,em=None):
    """label — капс с разрядкой; lines — строки курсивом; em — маленький эмодзи после последней строки."""
    im=Image.new('RGBA',(W,HH),(0,0,0,0))
    g=np.zeros((HH,W),np.uint8); top=y+170+len(lines)*big
    for r in range(min(HH,top+260)): g[r,:]=int(70*max(0,1-r/(top+260))**1.4)
    grad=Image.new('RGBA',(W,HH),(20,14,12,0)); grad.putalpha(Image.fromarray(g)); im=Image.alpha_composite(im,grad)
    L=Image.new('RGBA',(W,HH),(0,0,0,0)); d=ImageDraw.Draw(L)
    yy=y
    if label:
        fs=_f('Montserrat[wght].ttf',34,600); tr=9
        while sum(d.textlength(c,font=fs)+tr for c in label)-tr>900: fs=_f('Montserrat[wght].ttf',fs.size-2,600)
        w=sum(d.textlength(c,font=fs)+tr for c in label)-tr; x=(W-w)/2
        for c in label: d.text((x,yy),c,font=fs,fill=(255,255,255,235)); x+=d.textlength(c,font=fs)+tr
        yy+=72
    size=big; fb=_f('CormorantGaramond-Italic[wght].ttf',size,500)
    emw=int(size*0.5)+16 if em else 0
    while max(d.textlength(t,font=fb) for t in lines)+emw>940:
        size-=4; fb=_f('CormorantGaramond-Italic[wght].ttf',size,500); emw=int(size*0.5)+16 if em else 0
    emxy=None
    for i,t in enumerate(lines):
        lw=d.textlength(t,font=fb); extra=emw if (em and i==len(lines)-1) else 0; x=(W-lw-extra)/2
        d.text((x,yy),t,font=fb,fill=(255,255,255,255))
        if extra: emxy=(int(x+lw+16),int(yy+size*0.42))
        yy+=int(size*1.06)
    a=L.split()[3]; s=Image.new('RGBA',(W,HH),(0,0,0,0)); s.putalpha(a.filter(ImageFilter.GaussianBlur(18)).point(lambda v:int(v*0.55)))
    im=Image.alpha_composite(Image.alpha_composite(im,s),L)
    if emxy: im.alpha_composite(emoji(em,int(size*0.5)),emxy)
    im.save(path)
