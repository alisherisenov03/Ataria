from PIL import Image,ImageDraw,ImageFont,ImageFilter
import numpy as np,sys
def make(src,out,ty,band):
    im=Image.open(src).convert('RGB');W,H=im.size
    base=np.array(im).astype(np.float32)
    # soft dark gradient band for legibility (our own graphic, no blur of photo)
    yy=np.arange(H)[:,None]
    c=ty+0.07*H
    g=np.exp(-((yy-c)/(band*H))**2)*0.55
    base=base*(1-g[...,None])+np.array([10,20,16])*g[...,None]
    # bottom gradient
    gb=np.clip((yy-0.80*H)/(0.20*H),0,1)**1.5*0.6
    base=base*(1-gb[...,None])+np.array([8,16,13])*gb[...,None]
    im=Image.fromarray(base.clip(0,255).astype(np.uint8)).convert('RGBA')
    sh=Image.new('RGBA',im.size,(0,0,0,0));d=ImageDraw.Draw(sh);T=Image.new('RGBA',im.size,(0,0,0,0));t=ImageDraw.Draw(T)
    fi=ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf',int(W*0.083))
    fc=ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf',int(W*0.135))
    fs=ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Medium.otf',int(W*0.030))
    cream=(246,241,232,255)
    l1='самые пышные домашние';w=t.textlength(l1,font=fi);x=(W-w)/2;y=ty
    for D_,col in [(d,(0,0,0,170)),(t,cream)]:
        D_.text((x+(4 if D_ is d else 0),y+(5 if D_ is d else 0)),l1,font=fi,fill=col)
    l2='БУЛОЧКИ';sp=int(W*0.022);ws=[t.textlength(ch,font=fc) for ch in l2];tot=sum(ws)+sp*(len(l2)-1);x=(W-tot)/2;y2=ty+int(W*0.105)
    for D_,col,o in [(d,(0,0,0,170),(5,6)),(t,cream,(0,0))]:
        xx=x
        for ch,cw in zip(l2,ws): D_.text((xx+o[0],y2+o[1]),ch,font=fc,fill=col);xx+=cw+sp
    # thin gold line
    ly=y2+int(W*0.175);t.line([(W/2-W*0.07,ly),(W/2+W*0.07,ly)],fill=(201,168,106,255),width=max(2,W//500))
    sh=sh.filter(ImageFilter.GaussianBlur(W/220))
    # bottom: recipe + logo
    l3='РЕЦЕПТ В ОПИСАНИИ';sp3=int(W*0.006);ws3=[t.textlength(ch,font=fs) for ch in l3];tot=sum(ws3)+sp3*(len(l3)-1);xx=(W-tot)/2;y3=int(H*0.905)
    for ch,cw in zip(l3,ws3): t.text((xx,y3),ch,font=fs,fill=(246,241,232,230));xx+=cw+sp3
    logo=Image.open('logo_w.png').convert('RGBA');lw=int(W*0.26);logo=logo.resize((lw,int(logo.height*lw/logo.width)),Image.LANCZOS)
    out_im=Image.alpha_composite(Image.alpha_composite(im,sh),T)
    out_im.alpha_composite(logo,((W-lw)//2,int(H*0.945)))
    out_im.convert('RGB').save(out,quality=95)
make('covA.png','covA_text.jpg',int(2752*0.035),0.10)
make('covB.png','covB_text.jpg',int(2752*0.36),0.11)
