# Образцы премиального текста (3 стиля) на чистых кадрах
import sys; sys.path.insert(0,'.')
from build import *
FH='/home/user/Ataria/brand/fonts_hand/'
def frame(src,t,crop,out):
    x,y,w,h=crop
    subprocess.run(['ffmpeg','-v','error','-y','-ss',str(t),'-i',SRC[src],'-frames:v','1','-vf',f"crop={w}:{h}:{x}:{y},scale={W}:{HH}:flags=lanczos,"+GRADE,out],check=True)
    return Image.open(out).convert('RGBA')
def font(name,size,w=None):
    f=ImageFont.truetype(FH+name,size)
    if w: f.set_variation_by_axes([w])
    return f
def shadow(layer,blur=16,op=0.45):
    a=layer.split()[3]; s=Image.new('RGBA',layer.size,(0,0,0,0)); s.putalpha(a.filter(ImageFilter.GaussianBlur(blur)).point(lambda v:int(v*op)))
    return s
def tracked(d,xy,txt,f,fill,track):
    x,y=xy
    for ch in txt: d.text((x,y),ch,font=f,fill=fill); x+=d.textlength(ch,font=f)+track
def tw_tracked(d,txt,f,track): return sum(d.textlength(c,font=f)+track for c in txt)-track
def styleA(bg,small,big,y=250):   # Editorial: тонкая подпись капсом + крупный курсив с засечками
    L=Image.new('RGBA',bg.size,(0,0,0,0)); d=ImageDraw.Draw(L)
    fs=font('Montserrat[wght].ttf',34,600); fb=font('CormorantGaramond-Italic[wght].ttf',112,500)
    w=tw_tracked(d,small,fs,9); tracked(d,((W-w)/2,y),small,fs,(255,255,255,235),9)
    yy=y+70
    for line in big:
        lw=d.textlength(line,font=fb); d.text(((W-lw)/2,yy),line,font=fb,fill=(255,255,255,255)); yy+=118
    return Image.alpha_composite(Image.alpha_composite(bg,shadow(L,18,0.55)),L)
def styleB(bg,small,big,y=230):   # Каллиграфия: Great Vibes + капс
    L=Image.new('RGBA',bg.size,(0,0,0,0)); d=ImageDraw.Draw(L)
    fs=font('Montserrat[wght].ttf',32,600); fb=font('GreatVibes-Regular.ttf',150)
    yy=y
    for line in big:
        lw=d.textlength(line,font=fb); d.text(((W-lw)/2,yy),line,font=fb,fill=(255,255,255,255)); yy+=150
    w=tw_tracked(d,small,fs,10); tracked(d,((W-w)/2,yy+40),small,fs,(255,255,255,235),10)
    return Image.alpha_composite(Image.alpha_composite(bg,shadow(L,16,0.6)),L)
def styleC(bg,lines,y=330):       # Как нативный Instagram: белые плашки, тёмный текст, эмодзи
    out=bg.copy(); f=font('Montserrat[wght].ttf',54,600); d0=ImageDraw.Draw(out); yy=y
    for t,e in lines:
        tw=d0.textlength(t,font=f); em=emoji(e,52) if e else None; total=tw+(14+em.width if em else 0)
        bx=(W-total)/2; P=Image.new('RGBA',bg.size,(0,0,0,0)); dp=ImageDraw.Draw(P)
        dp.rounded_rectangle((bx-30,yy-14,bx+total+30,yy+78),radius=24,fill=(255,255,255,240))
        out=Image.alpha_composite(out,shadow(P,14,0.25)); out=Image.alpha_composite(out,P); d=ImageDraw.Draw(out)
        d.text((bx,yy),t,font=f,fill=(38,34,34,255))
        if em: out.alpha_composite(em,(int(bx+tw+14),int(yy+6)))
        yy+=104
    return out
CB=(200,60,520,924); CZ=(40,60,640,1138)
f1=frame('v3',22,CB,TMP+'/c1.png'); f2=frame('v3',36,CZ,TMP+'/c2.png')
A=[styleA(f1,'ДЕВУШКА',['хочу iPhone']),styleA(f2,'ЖЕНЩИНА',['хочу кухонный','комбайн ATARIA'])]
B=[styleB(f1,'ДЕВУШКА ХОЧЕТ',['iPhone']),styleB(f2,'А ЖЕНЩИНА — КОМБАЙН ATARIA',['мечта'])]
C=[styleC(f1,[('Девушка: хочу iPhone','📱')]),styleC(f2,[('Женщина: хочу кухонный',None),('комбайн ATARIA','🤍')])]
th=[]
for row in (A,B,C):
    for im in row: th.append(im.convert('RGB').resize((360,640),Image.LANCZOS))
sheet=Image.new('RGB',(360*6+50,700),(245,240,236)); dd=ImageDraw.Draw(sheet); fl=font('Montserrat[wght].ttf',30,700)
for i,im in enumerate(th): sheet.paste(im,(i*360+(i//2)*25,50))
for k,lab in enumerate(['A  Журнальный','B  Каллиграфия','C  Как в Instagram']): dd.text((k*745+10,8),lab,font=fl,fill=(40,30,30))
OUTD=os.path.join(ROOT,'готовые_v2'); os.makedirs(OUTD,exist_ok=True)
sheet.save(OUTD+'/образцы_текста_ABC.jpg',quality=92)
for n,row in zip('ABC',(A,B,C)): row[1].convert('RGB').save(f'{OUTD}/образец_{n}.jpg',quality=93)
