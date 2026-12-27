import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
D='/home/user/Ataria/brand/product/lh214a/_src/';O=D+'img/';F=lambda s,n='Bold':ImageFont.truetype(D+f'fonts/Manrope-{n}.ttf',s)
B=Image.open('sr/body.png').convert('RGBA');k=2524/1656;W,H=B.size
# чистка мелких надписей: кнопки дисплея, OFF и 3 на кольце
r=B.convert('RGB');s=4
def patch(box,fn):
    x0,y0,x1,y1=[int(v) for v in box];p=r.crop((x0,y0,x1,y1)).resize(((x1-x0)*s,(y1-y0)*s),3);fn(ImageDraw.Draw(p),lambda x,y:((x-x0)*s,(y-y0)*s));r.paste(p.resize((x1-x0,y1-y0),1),(x0,y0))
def btn(d,q):
    for cx,t in((1389,'TIME'),(1430,'+'),(1470,'–')):
        x,y=q(cx*k,1366*k);R=26*s;d.ellipse((x-R,y-R,x+R,y+R),fill=(22,26,84),outline=(70,92,205),width=7);d.text((x,y-(4 if t!='TIME' else 0)),t,font=F(66 if t=='TIME' else 150,'ExtraBold'),fill=(214,226,255),anchor='mm')
patch((1352*k,1340*k,1506*k,1390*k),btn)
a=np.array(r);m=np.zeros(a.shape[:2],np.uint8)
for cx,cy,w,h in((1374,1850,13,9),(1462,1741,8,10),(1406,1801,7,10)): cv2.ellipse(m,(int(cx*k),int(cy*k)),(int(w*k),int(h*k)),0,0,360,255,-1)
a=cv2.inpaint(a,m,9,cv2.INPAINT_TELEA);r=Image.fromarray(a)
def ring(d,q):
    for cx,cy,t,sz in((1373,1850,'OFF',50),(1462,1741,'3',86)): d.text(q(cx*k,cy*k),t,font=F(sz,'Bold'),fill=(58,62,70),anchor='mm')
patch((1350*k,1715*k,1485*k,1875*k),ring)
# бренд: убираем COOK MACHINE с площадки на полосе, ставим ATARIA
a=np.array(r).astype(np.float32);x0,x1=int(828*k),int(1078*k)
for y in range(int(1026*k),int(1092*k)):
    l=a[y,x0-6:x0].mean(0);yr=min(y+int(3*k),int(1066*k));e=a[yr,x1:x1+6].mean(0);w=np.linspace(0,1,x1-x0)[:,None];a[y,x0:x1]=l*(1-w)+e*w
r=Image.fromarray(np.clip(a,0,255).astype(np.uint8))
lg=Image.open('logo.png').getchannel('A');lw=int(212*k);lg=lg.resize((lw*4,int(lw*4*291/2234)),1);c=Image.new('L',(lw*4+80,lg.height+120),0);c.paste(lg,(40,60));c=c.rotate(-1.3,3).resize((c.width//4,c.height//4),1)
r.paste(Image.new('RGB',c.size,(34,36,40)),(int(956*k)-c.width//2,int(1061*k)-c.height//2),c)
B=Image.merge('RGBA',(*r.split(),B.getchannel('A')))
al=np.array(B.getchannel('A'));al=cv2.erode(al,np.ones((3,3)),iterations=2);al=cv2.GaussianBlur(al,(0,0),1.3);B.putalpha(Image.fromarray(al));B.save(O+'body.png')
def poly(pts,blur=2,rnd=0):
    m=np.zeros((H,W),np.uint8);cv2.fillPoly(m,[np.int32(np.array(pts)*k)],255)
    if rnd: m=((cv2.GaussianBlur(m.astype(np.float32),(0,0),rnd)>127)*255).astype(np.uint8)
    return cv2.GaussianBlur(m,(0,0),blur)
def cut(pts,name,rnd=0):
    a=B.copy();a.putalpha(Image.fromarray((np.array(B.getchannel('A')).astype(float)*poly(pts,2,rnd)/255).astype(np.uint8)));a=a.crop(a.getbbox());a.save(O+name+'.png');w=Image.new('RGB',a.size,'white');w.paste(a,(0,0),a);w.thumbnail((700,700));w.save(O+name+'.jpg',quality=93);return a
cut([(0,270),(890,270),(890,510),(364,510),(362,868),(385,872),(408,905),(414,950),(406,1000),(385,1035),(355,1062),(180,1068),(120,1100),(0,1100)],'grinder')
cut([(960,-5),(1560,-5),(1560,700),(1405,740),(1416,822),(1240,812),(1030,800),(1010,720),(985,120)],'jar')
# герой: мясо на лотке, ягоды в кувшине
hr=Image.new('RGBA',(W,H+0),(0,0,0,0));meat=Image.open('stock/meat.png').convert('RGBA');mw=1010;meat=meat.resize((mw,int(meat.height*mw/meat.width)),1)
hr.paste(meat,(int(440*k)-mw//2,int(318*k)-int(meat.height*.62)),meat);hr.alpha_composite(B)
def berries(im,y0,y1,shift=0):
    a=np.array(im).astype(np.float32);b=Image.open('stock/berry.png').convert('RGBA');L=Image.new('RGBA',(W,H),(0,0,0,0));rg=np.random.default_rng(4)
    bw=[430,390,410,400,420,380,410,400]
    y=y1
    for row in range(4):
        for j in range(2):
            w=bw[(row*2+j)%8];q=b.resize((w,int(b.height*w/b.width)),1)
            if (row+j)%2:q=q.transpose(0)
            q=q.rotate(float(rg.uniform(-28,28)),3,expand=True);cx=(1130+170*j+(35 if row%2 else -15))*k;L.alpha_composite(q,(int(cx-q.width/2),int(y*k-q.height)))
        y-=(y1-y0)/3.6
    m=np.zeros((H,W),np.uint8);cv2.fillPoly(m,[np.int32(np.array([(1046,150),(1382,150),(1392,600),(1372,680),(1340,722),(1088,722),(1058,660)])*k)],255);m=cv2.GaussianBlur(m,(0,0),5).astype(np.float32)/255
    l=np.array(L).astype(np.float32);M=(m*cv2.GaussianBlur(l[...,3],(0,0),1)/255)[...,None];g=a[...,:3].mean(2,keepdims=True);sh=np.clip(g/222,.0,1.12)**.75;hi=np.clip((g-236)/19,0,1)*.45
    c=l[...,:3]*sh;c=c*(1-hi)+255*hi;c=c*.93+255*.05;a[...,:3]=a[...,:3]*(1-M)+c*M;return Image.fromarray(np.clip(a,0,255).astype(np.uint8),'RGBA')
hero=berries(hr,300,712);hero.resize((W*1700//H,1700),1).save(O+'hero.png')
B2=B;B=berries(B,300,712);cut([(960,-5),(1560,-5),(1560,700),(1405,740),(1416,822),(1240,812),(1030,800),(1010,720),(985,120)],'jar_b');B=B2
w=Image.new('RGB',(W,H),(236,239,245));w.paste(B,(0,0),B);w.crop([int(v*k) for v in(130,1120,1190,2130)]).save(O+'bowl.jpg',quality=94);w.crop([int(v*k) for v in(1300,1668,1656,2024)]).save('knob_src.png')
w=Image.new('RGB',(W,H),'white');w.paste(B,(0,0),B);w.thumbnail((900,900));w.save(O+'body.jpg',quality=94);Image.open(O+'body.png').resize((W*1500//H,1500),1).save(O+'body.png')
for f in('jar','jar_b','grinder'):
    a=Image.open(O+f+'.png');a.thumbnail((1500,1500));a.save(O+f+'.png')
# дисплей
d=Image.open('sr/disp.png').convert('RGB');k=1828/1537;W,H=d.size;m=poly([(306,1230),(350,1178),(1040,1196),(1150,1230),(1190,1300),(1184,1900),(1080,1950),(420,1908),(330,1880),(303,1800)],2,26);d.putalpha(Image.fromarray(m));d.crop(d.getbbox()).save(O+'disp.png')
for f in('hook','beater','whisk','scraper'): a=Image.open(f'sr/{f}.png').convert('RGB');a.thumbnail((700,700));a.save(O+f+'.jpg',quality=94)
for f in('berry','mince','dough'): a=Image.open(f'stock/{f}.jpg').convert('RGB');a.thumbnail((1100,1100));a=np.array(a).astype(float);a=np.clip((a-0)*255/247,0,255);Image.fromarray(a.astype(np.uint8)).save(O+f+'.jpg',quality=93)
a=Image.open('stock/kitchen.jpg').convert('RGB');print('кухня',a.size);h=a.height;a.crop((int(a.width*.30),0,int(a.width*.30)+h,h)).resize((1500,1500),1).save(O+'kitchen.jpg',quality=92)
