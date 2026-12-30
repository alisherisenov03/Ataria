import pymupdf,numpy as np
from PIL import Image,ImageDraw,ImageFilter
mm=72/25.4;D='/home/user/Ataria/brand/product/at2300/korob/vneshnij/';import os;os.makedirs(D,exist_ok=True)
src=pymupdf.open('in/w.pdf');a=pymupdf.open('out/ow.pdf');print('pages',len(a),a[0].rect.width/mm,a[0].rect.height/mm)
d=pymupdf.open();r=src[0].rect;pg=d.new_page(width=r.width,height=r.height);o1=d.add_ocg('1 Печать чёрным');o2=d.add_ocg('2 Контур завода')
ar=a[0].rect;pg.show_pdf_page(pymupdf.Rect(0,0,ar.width,ar.height),a,0,oc=o1);pg.show_pdf_page(pg.rect,src,0,oc=o2)
F=D+'AT-2300_внешний_короб_534x254x391.pdf';d.save(F,garbage=3,deflate=True)
pymupdf.open(F)[0].get_pixmap(matrix=pymupdf.Matrix(1.6/mm,1.6/mm)).save('out/ow.png');Image.open('out/ow.png').convert('RGB').save(D+'Развёртка_просмотр.jpg',quality=93)
# текстуры
q=3;px=a[0].get_pixmap(matrix=pymupdf.Matrix(q/mm,q/mm),colorspace=pymupdf.csGRAY);g=np.frombuffer(px.samples,np.uint8).reshape(px.height,px.stride)[:,:px.width]/255
rng=np.random.default_rng(1)
def kraft(w,h):
    n=np.asarray(Image.fromarray((rng.random((h//2,w//9))*255).astype(np.uint8)).resize((w,h),3))/255-.5;f=rng.random((h,w))-.5
    return np.array([150,119,85])*(1+.05*n+.05*f)[...,None]
for n,x,w in(('front',.2,534),('sideR',534.2,254)):
    m=g[int(189.6*q):int(580.6*q),int(x*q):int((x+w)*q)];t=kraft(m.shape[1],m.shape[0]);t=t*m[...,None]+np.array([26,24,23])*(1-m[...,None])
    Image.fromarray(np.clip(t,0,255).astype(np.uint8)).save(f'out/t_w_{n}_print.png')
t=Image.fromarray(np.clip(kraft(534*q,254*q),0,255).astype(np.uint8));dr=ImageDraw.Draw(t,'RGBA');c=127*q;dr.rectangle((0,c-24*q,534*q,c+24*q),fill=(175,146,108,80));dr.line((0,c,534*q,c),fill=(70,48,28,255),width=4);t.save('out/t_w_top_print.png')
for n in('front','sideR','top'):
    for m in('foil','uv'): Image.new('L',(8,8),0).save(f'out/t_w_{n}_{m}.png')
s=open('r5.py').read().replace("W,S,H=5.29,2.49,3.81","W,S,H=5.34,2.54,3.91").replace("foil=k!='4'","foil=False").replace("(.006,.006,.006,1) if k!='4' else (.027,.027,.029,1)","(.26,.165,.085,1)").replace("(.14,.134,.127,1)","(.42,.41,.40,1)")
open('r6.py','w').write(s)
