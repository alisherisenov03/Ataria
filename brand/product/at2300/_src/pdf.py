import pymupdf,cv2,numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
mm=72/25.4
P=dict(sideL=(43.8,288.8,249,381),front=(292.8,288.8,529,381),sideR=(821.7,288.8,249,381),back=(1070.6,288.8,529,381),top=(292.8,46.6,529,242.2))
src=pymupdf.open('in/d.pdf');r=src[0].rect
doc=pymupdf.open();pg=doc.new_page(width=r.width,height=r.height)
oc={n:doc.add_ocg(n) for n in('1 Печать','2 Тиснение серебро','3 Контур завода')}
# заливка с вылетом 3 мм
q=4;pm=src[0].get_pixmap(matrix=pymupdf.Matrix(q/mm,q/mm),colorspace=pymupdf.csGRAY);g=np.frombuffer(pm.samples,np.uint8).reshape(pm.height,pm.stride)[:,:pm.width]
ln=(g<250).astype(np.uint8);ln[int(60*q):int(170*q),int(1075*q):]=0;ln=cv2.dilate(ln,np.ones((9,9)));ln=np.pad(ln,20)
ff=ln.copy();cv2.floodFill(ff,None,(0,0),2);sil=(ff!=2).astype(np.uint8);sil=cv2.morphologyEx(sil,cv2.MORPH_OPEN,np.ones((5,5)))
sil=cv2.dilate(sil,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(17,17)))
def paths(mask,scale,ox,oy,color,o,eps):
    cs,_=cv2.findContours(mask,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE);sh=pg.new_shape();n=0
    for c in cs:
        if len(c)<12: continue
        p=cv2.approxPolyDP(c,eps,True)[:,0]
        if len(p)<3: continue
        pts=[pymupdf.Point((x/scale+ox)*mm,(y/scale+oy)*mm) for x,y in p];sh.draw_polyline(pts+[pts[0]]);n+=1
    sh.finish(fill=color,color=None,width=0,even_odd=True,oc=o);sh.commit();return n
paths(sil,q,-20/q,-20/q,(12/255,12/255,13/255),oc['1 Печать'],.6)
for n,(x,y,w,h) in P.items():
    a=Image.open(f'out/t_z_{n}_print.png').convert('RGB');a.save(f'out/z_{n}.jpg',quality=93,dpi=(305,305))
    pg.insert_image(pymupdf.Rect(x*mm,y*mm,(x+w)*mm,(y+h)*mm),filename=f'out/z_{n}.jpg',keep_proportion=False,oc=oc['1 Печать'])
for n,(x,y,w,h) in P.items():
    f=cv2.imread(f'out/t_z_{n}_foil.png',0);m=(f>127).astype(np.uint8);k,l,st,_=cv2.connectedComponentsWithStats(m);m=np.isin(l,[i for i in range(1,k) if st[i,4]>60]).astype(np.uint8)
    print(n,paths(m,f.shape[1]/w,x,y,(.78,.79,.81),oc['2 Тиснение серебро'],.55))
pg.show_pdf_page(pg.rect,src,0,oc=oc['3 Контур завода'])
D='/home/user/Ataria/brand/product/at2300/korob/'
doc.save(D+'AT-2300_развёртка_529x249x381.pdf',deflate=True,garbage=3)
t=pymupdf.open(D+'AT-2300_развёртка_529x249x381.pdf')[0];print(t.rect.width/mm,t.rect.height/mm);t.get_pixmap(matrix=pymupdf.Matrix(2/mm,2/mm)).save('out/zz.png')
Image.open('out/zz.png').convert('RGB').save(D+'AT-2300_развёртка_просмотр.jpg',quality=92)
