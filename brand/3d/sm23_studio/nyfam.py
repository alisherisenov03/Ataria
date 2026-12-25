"""«Последние 10 секунд», постановка целиком в Blender: одна семья, одна комната, непрерывное действие. 12 к/с.
python3 nyfam.py still КАДР:СЕК[,..] ПРЕФ W SPP | anim DIR W SPP N K (K-я часть из N)
Мама успевает украсить торт до полуночи, сын считает секунды по экрану комбайна, семья ждёт за столом."""
import sys,os,math,random,numpy as np
import ny, nyp2 as P2, live as l, scene, bpy, room
from mathutils import Vector,Matrix
V,un,ez,lerp,model=ny.V,ny.un,ny.ez,ny.lerp,ny.model
FL=-90; TZ=-15   # пол, столешница обеденного стола
SH=[('s1',4.0),('s2',3.2),('s3',1.6),('s4',2.4),('s5',2.6),('s6',3.2),('s7',1.6),('s8',2.6),('s9',3.2),('s10',3.6)]; FPS=12
C={}
def mat(n,c,r=.75,met=0):
    if n not in C: C[n]=model.P('fam_'+n,c,met,r)[0]
    return C[n]
def cols():
    mat('grey',(.23,.22,.21)); mat('wall',(.17,.165,.16)); mat('floor',(.12,.10,.085)); mat('skin',(.52,.31,.21),.6); mat('hair',(.035,.02,.014),.55); mat('ghair',(.42,.40,.38),.6)
    mat('green',(.012,.13,.075),.55); mat('red',(.42,.03,.03),.8); mat('navy',(.03,.045,.09),.8); mat('cream',(.74,.66,.54),.8); mat('rose',(.50,.20,.20),.8); mat('white',(.80,.76,.68),.6); mat('wood',(.17,.09,.045),.6); mat('dark',(.02,.02,.022),.5); mat('fir',(.02,.07,.035),.9); mat('gold',(.70,.46,.18),.35,1); mat('berry',(.45,.02,.03),.5); mat('drink',(.40,.015,.025),.3); mat('eye',(.012,.009,.008),.15); mat('lip',(.36,.10,.085),.6); mat('blk',(.018,.018,.022),.7)
    C['night']=room.glow('fam_night',(.016,.030,.075),1); C['bulb']=room.glow('fam_bulb',(1,.62,.25),7); C['fire']=room.glow('fam_fire',(1,.55,.18),14); C['fw']=room.glow('fam_fw',(1,.70,.35),12)
class A:
    """человек: тело, голова со взглядом, две руки"""
    def __init__(s,nm,kind,H,cloth,hair,bun=False,dress=False,seat=False):
        s.nm,s.H,s.cloth=nm,H,C[cloth]; b=set(bpy.data.objects); ny.MT['skin'],a=C['skin'],ny.MT['skin']; ny.MT['_c'],ny.MT['_h']=C[cloth],C[hair]; s.p,s.sh=ny.person(kind,0,0,0,0,H,'_c','_h',bun=bun,dress=dress,seat=seat,nm=nm); s.h=ny.SET['head_'+nm]; T=lambda *q:V(*q)*H
        def add(o): o.parent=s.h; o.location=(0,0,-143*H); return o
        s.lid=[add(ny.ball('eye',[T(x,8.9,160.6)],1.15*H,C['eye'])) for x in (-3.5,3.5)]; [add(model.tube('brow',[tuple(T(x-1.7,9.3,163.4)),tuple(T(x,9.7,164.0)),tuple(T(x+1.7,9.2,163.5))],.32*H,C[hair])) for x in (-3.6,3.6)]
        add(model.tube('mouth',[tuple(T(x,10.9-abs(x)*.22,153.4+.09*x*x)) for x in np.linspace(-3,3,9)],.42*H,C['lip'])); s.o=[o for o in bpy.data.objects if o not in b]; s.arms={}
    def set(s,x,y,z,yaw,rx=0,ry=0,look=None,roll=0,mx=1.15):
        s.p.location=(x,y,z); s.p.rotation_euler=(math.radians(-rx),math.radians(ry),math.radians(yaw)); bpy.context.view_layer.update()
        if look is not None:
            q=np.array(s.p.matrix_world.inverted()@Vector(look))-V(0,3,160)*s.H; ya=max(-mx,min(mx,math.atan2(-q[0],q[1]))); pt=max(-.6,min(.45,math.atan2(q[2],math.hypot(q[0],q[1])))); s.h.rotation_euler=(pt,math.radians(roll),ya)
        bpy.context.view_layer.update(); s.arms={}
    def w(s,*p): return np.array(s.p.matrix_world@Vector(tuple(V(*p)*s.H)))
    def face(s,*p): return np.array(s.h.matrix_world@Vector(tuple(V(*p)*s.H-V(0,0,143)*s.H)))
    def dirw(s,*p): return un(np.array(s.p.matrix_world.to_3x3()@Vector(p)))
    def arm(s,i,W,d,n,curls=(.35,.4,.45,.5),thumb='rest',pole=None,tip=False):
        """i: 0 левая, 1 правая; W запястье (или точка кончика указательного при tip)"""
        k=.80*s.H/.92; mir=1 if i==0 else -1; kw=dict(curls=curls,thumb=thumb,m=C['skin'],s=k,mir=mir); W=np.asarray(W,float)
        if tip: W=W-P2.hand3(V(0,0,0),d,n,draw=False,**kw)
        S=np.array(s.p.matrix_world@Vector(tuple(s.sh[i]))); La=(32*s.H,29.5*s.H); D=W-S; L=np.linalg.norm(D)
        if L>sum(La)*.99: W=S+D/L*sum(La)*.99
        P2.hand3(W,d,n,**kw); pole=s.dirw(-.6 if i==0 else .6,-.5,-1) if pole is None else pole; P2.arm3(S,W,pole,s.cloth,*La,s.H*.98,name=s.nm+str(i)); return W
    def rest(s,i,sw=0):
        x=-1 if i==0 else 1; s.arm(i,s.w(x*(19 if s.H>.8 else 21),6+sw,86),s.dirw(-x*.1,.25,-1),s.dirw(-x,0,0))
    def lap(s,i):
        x=-1 if i==0 else 1; s.arm(i,s.w(x*13,30,99),s.dirw(-x*.35,1,-.05),V(0,0,-1),(.15,.15,.2,.25))
    def show(s,v):
        for o in s.o: o.hide_render=not v
F={}; ST={}
def build():
    ny.build(); P2.mats(); cols(); b=set(bpy.data.objects)
    room.box('ffl',-420,420,-520,160,FL-3,FL,C['floor']); room.box('wR',330,336,-520,160,FL,200,C['wall']); room.box('wL',-330,-324,-520,160,FL,200,C['wall']); room.box('wB',-420,420,-526,-520,FL,200,C['wall'])
    room.box('ceil',-420,420,-520,160,200,204,C['wall'])
    # окно, шкафы, кухонный фронт
    room.boxes('wN',[(-330,60,150,154,FL,200),(262,336,150,154,FL,200),(60,262,150,154,FL,-6),(60,262,150,154,178,200)],C['wall']); room.box('nt',-60,760,300,302,-90,330,C['night'])
    room.boxes('fr',[(56,62,146,154,-10,182),(260,266,146,154,-10,182),(56,266,146,154,-10,-5),(56,266,146,154,177,182),(158,163,147,153,-5,178)]+[(62,260,148,152,z,z+2) for z in (55,116)]+[(x,x+2,148,152,-5,178) for x in (109,210)],C['dark'])
    for x in range(-320,40,49): room.box('up',x+.5,x+48.5,112,150,84,184,C['blk'],.5)
    for x in range(-320,40,49): room.box('lo',x+.5,x+48.5,96,150,-86,-5,C['blk'],.5); 
    room.box('ct',-322,44,94,150,-5,-1,C['dark'],.4); room.box('led',-320,40,142,143,82.4,83.4,room.glow('fam_led',(1,.62,.3),4))
    # гирлянда вокруг окна и ёлка у дальней стены (видна за сыном в обратном кадре)
    def gar(pts,r,n,sd):
        model.tube('gar',[tuple(p) for p in pts],r,C['fir']); R=random.Random(sd); L=[]
        for a,q in zip(pts,pts[1:]):
            a,q=V(*a),V(*q); m=max(2,int(np.linalg.norm(q-a)/n)); L+=[lerp(a,q,(i+.5)/m)+V(R.uniform(-1,1)*r*.8,-r*.9,R.uniform(-1,1)*r*.8) for i in range(m)]
        ny.ball('gl',L,1.1,C['bulb'])
    gar([(58,142,-5),(58,142,183),(162,142,178),(264,142,183),(264,142,-5)],6,13,1)
    model.lathe('tree',[(0,0),(58,2),(38,60),(46,62),(26,115),(33,117),(0,190)],C['fir'],(70,-440,FL+8),n=40); R=random.Random(3); ny.ball('tl',[(70+math.cos(a)*r,-440+math.sin(a)*r,FL+10+z) for a,z,r in [(R.uniform(0,6.28),z,52*(1-z/195)+3) for z in [R.uniform(8,180) for _ in range(90)]]],1.7,C['bulb'])
    # стол семьи
    room.box('tt',112,244,-44,38,TZ-4,TZ,C['wood'],.8); [room.box('tl',x,x+6,y,y+6,FL,TZ-4,C['wood']) for x in (118,232) for y in (-38,26)]
    for x,y in ((140,24),(178,26),(214,24),(232,-4),(196,-30),(146,-30)): model.lathe('pl',[(0,0),(9,0),(12.5,1.3),(12.5,1.7),(8,.7),(0,.7)],C['cream'],(x,y,TZ),n=40)
    for i,(x,h) in enumerate(((158,16),(186,20),(236,14))): model.lathe('ch',[(0,0),(3.6,0),(3.6,.6),(.8,1.4),(.7,6),(1.7,7.5),(0,7.5)],C['gold'],(x,-3-i*2,TZ),n=28); model.lathe('cw',[(0,0),(1.05,0),(1.0,h),(0,h)],C['white'],(x,-3-i*2,TZ+7.4),n=20); ST.setdefault('wk',[]).append(V(x,-3-i*2,TZ+7.6+h))
    ST['tum']=[]
    for x,y in ((160,12),(194,14),(226,14),(214,-20),(166,-24)):
        o=model.lathe('tu',[(0,0),(3.2,0),(3.7,10),(0,10)],C['drink'],n=28); ST['tum'].append(o)
    ny.ball('mnd',[(206,-14,TZ+3.2),(213,-19,TZ+3.2),(212,-10,TZ+3.2)],3.3,mat('org',(.62,.20,.03)))
    for x,y,a in ((250,2,0),(172,56,1),(212,56,1)): room.boxes('st',[(x-20,x+20,y-20,y+20,-46,-42)]+([(x+17,x+21,y-20,y+20,-42,8)] if a==0 else [(x-20,x+20,y+17,y+21,-42,8)])+[(x+q*17-1.5,x+q*17+1.5,y+r*17-1.5,y+r*17+1.5,FL,-46) for q in (-1,1) for r in (-1,1)],C['wood'])
    ST['set']=[o for o in bpy.data.objects if o not in b]
    # торт, крем, ягоды, лопатка
    e=bpy.data.objects.new('cake',None); bpy.context.scene.collection.objects.link(e); ST['cake']=e; n0=set(bpy.data.objects)
    model.lathe('ck0',[(0,0),(8,0),(8,.7),(2,1.6),(1.8,6),(15,7.6),(15,8.2),(0,8.2)],C['cream'],n=56); model.lathe('ck1',model.fil([(0,8.2),(12.4,8.2),(12.4,19),(0,19)],1.0),mat('sponge',(.50,.30,.14)),n=56); ST['ck']=[o for o in bpy.data.objects if o not in n0]
    n1=set(bpy.data.objects); model.lathe('ice',model.fil([(0,8.4),(13.1,8.4),(13.2,19.8),(0,20)],1.3),C['white'],n=64); ST['ice']=[o for o in bpy.data.objects if o not in n1]
    n2=set(bpy.data.objects); ny.ball('ber',[(8.2*math.cos(a),8.2*math.sin(a),21.4) for a in np.linspace(0,6.283,13)[:-1]]+[(3*math.cos(a),3*math.sin(a),21.4) for a in np.linspace(0,6.283,6)[:-1]],1.5,C['berry']); ST['ber']=[o for o in bpy.data.objects if o not in n2]
    for o in ST['ck']+ST['ice']+ST['ber']: o.parent=e
    n3=set(bpy.data.objects); j=model.lathe('jg',[(0,0),(5.2,0),(6.0,4),(5.4,9),(4.6,13),(5.0,14.5),(0,14)],C['cream'],n=40); ST['jug']=j
    e=bpy.data.objects.new('bcr',None); model.lathe('cbw',[(0,0),(6,0),(10.5,5),(12,10.5),(11.4,10.5),(10,5.6),(0,5)],C['dark'],(-74,20,0),n=48); ny.blob('cbz',[(V(-74,20,7),V(-74,20,9),9,8),(V(-75,19,11),V(-73,20,14),4,1)],C['white'],.8,2)
    ST['prop']=[o for o in bpy.data.objects if o not in n3]
    F['mom']=A('mom','f',1.0,'green','hair',bun=True,dress=True); F['dad']=A('dad','m',1.07,'navy','hair'); F['aje']=A('aje','f',.93,'rose','ghair',bun=True,seat=True); F['son']=A('son','m',.72,'red','hair'); F['dau']=A('dau','f',.66,'cream','hair',seat=True)
    F['son'].h.scale=F['dau'].h.scale=(1.17,)*3
    for q in ('kw','kt','kn','ks'):
        d=bpy.data.lights.new(q,'AREA'); d.shape='RECTANGLE'; o=bpy.data.objects.new(q,d); bpy.context.scene.collection.objects.link(o); ST[q]=o
    for q in ('c0','c1','c2','bl'): d=bpy.data.lights.new(q,'POINT'); d.shadow_soft_size=3; o=bpy.data.objects.new(q,d); bpy.context.scene.collection.objects.link(o); ST[q]=o
def area(k,loc,at,pw,col,sx,sy): o=ST[k]; o.location=loc; scene.look(o,at); d=o.data; d.energy=pw; d.color=col; d.size=sx; d.size_y=sy
def flame(p,s=1,j=0): ny.dyn(model.lathe('fl',[(0,0),(.55*s,.8*s),(.62*s,1.5*s),(.3*s,3.0*s),(0,(4.4+.3*math.sin(j*2.3))*s)],C['fire'],tuple(p),n=14))
def base(dig,ex=.5):
    ny.clear(); sc=bpy.context.scene; sc.view_settings.exposure=ex; l.show('mixer'); ny.vis(False); l.O['glowwall'].hide_render=True
    for o in ny.RM:
        if o.name.split('.')[0] not in('top','island'): o.hide_render=True
    for o in ST['set']+ST['prop']: o.hide_render=False
    for k in F: F[k].show(True)
    l.em('m_disp',1.5); l.em('m_glow',2.0); l.O['piv_knob'].rotation_euler[1]=math.radians(80); ny.show_digit(dig); ny.kl(1.0,1.2)
    W=(1,.74,.48); area('kw',(60,-250,170),(60,-10,10),260000,(1,.80,.60),220,120); area('kt',(180,-20,150),(180,0,0),150000,W,120,70); area('kn',(162,135,90),(120,0,0),70000,(.45,.6,1),190,150); area('ks',(-60,40,120),(-40,20,20),60000,W,70,50)
    for i,k in enumerate(('c0','c1','c2')): ST[k].location=tuple(ST['wk'][i]+V(0,-2,5)); ST[k].data.energy=0; ST[k].data.color=(1,.6,.28)
    ST['jug'].matrix_world=Matrix.Translation((-150,120,0)); ST['bl'].location=(17,-24,28); ST['bl'].data.color=(.25,.4,1); ST['bl'].data.energy=900; ST['bl'].data.shadow_soft_size=5
def cake(x,y,z,ice=True,ber=0,rz=0):
    e=ST['cake']; e.location=(x,y,z); e.rotation_euler=(0,0,rz); bpy.context.view_layer.update()
    for o in ST['ck']: o.hide_render=False
    for o in ST['ice']: o.hide_render=not ice
    for o in ST['ber']: o.hide_render=not ber
def candles(on,f):
    for i,v in enumerate(on):
        if v>.05: flame(ST['wk'][i],v,f+i*5); ST[('c0','c1','c2')[i]].data.energy=9000*v
def kn(t,*K):   # ключи движения: (время, значение)
    if t<=K[0][0]: return np.asarray(K[0][1],float)
    for (a,p),(b,q) in zip(K,K[1:]):
        if t<=b: return lerp(np.asarray(p,float),np.asarray(q,float),ez((t-a)/(b-a)))
    return np.asarray(K[-1][1],float)
def cam(t,T,c0,c1,a0,a1,mm,foc,ap=3.0,m1=None): u=t/T; l.cam(0,tuple(lerp(V(*c0),V(*c1),u)),tuple(lerp(V(*a0),V(*a1),u)),lerp(mm,m1 or mm,u),tuple(foc),ap,0)
def table(t,look,talk=1,dad=True,stand=0,cheer=0):
    """семья за столом; stand 0..1 встают, cheer 0..1 поднимают бокалы"""
    q=math.sin; a,g,d=F['aje'],F['dau'],F['dad']; b=2.0*q(t*2.6)
    a.set(249-3*stand,3,-138+26*stand,90+6*q(t*.9),4+b*.6+4*talk*q(t*1.7),0,look=look); g.set(214,56-4*stand,-101+16*stand+2.5*cheer*abs(q(t*7)),180,5+3*q(t*2.1),3*q(t*2.9),look=look,roll=5*q(t*1.6))
    if dad: d.set(166,57,FL,180,3+1.5*q(t*1.5),0,look=look)
def tum(i,W,d,n,hi=0):   # бокал в руке
    o=ST['tum'][i]; o.location=tuple(W)
def tumhome():
    for o,(x,y) in zip(ST['tum'],((160,12),(194,14),(226,14),(214,-20),(166,-24))): o.location=(x,y,TZ); o.rotation_euler=(0,0,0)
def hold(a,i,p,tu,pole=None):
    """рука a держит бокал tu, центр бокала p"""
    p=np.asarray(p,float); S=a.w(-16 if i==0 else 16,0,136); u=un((p-S)*V(1,1,.15)); sd=np.cross(u,V(0,0,1))*(-1 if i==0 else 1); n=un(-sd*1.0); W=p+V(0,0,5)-u*7.2*a.H+sd*3.6; a.arm(i,W,un(u+V(0,0,.05)),n,(.75,.8,.85,.9),'wrap',pole); ST['tum'][tu].location=tuple(p)
# ================= кадры
MS=(-46,47)   # мама стоит за островом лицом к нам
def s1(t,T):   # общий: вся комната, у каждого своё дело
    base(10,.55); tumhome(); m,s=F['mom'],F['son']; q=math.sin
    m.set(*MS,FL,184,9+2*q(t*1.6),0,look=(-14,0,26)); 
    rn=min(1,t/1.35); go=1-ez((t-1.2)/.3); ps=lerp(V(2,-196,0),V(44,-64,0),rn); hop=2.4*abs(q(t*11))*go+3.2*ez((t-2.5)/.3); s.set(ps[0],ps[1],FL+hop,lerp(-18,38,ez((t-.9)/.6)),4+7*go,4*q(t*11)*go,look=(0,-5,30) if t<1.6 else ((-40,44,62) if t<2.5 else (14,-10,27)))
    table(t,(60,0,40) if t>2.6 else (178,0,5)); k=.82+.18*ez(t/.5); jug(m,k); cake(-84,-8,0,ice=False)
    F['aje'].lap(0);F['aje'].lap(1);F['dau'].lap(0); w=ez((t-1.6)/.5); F['dau'].arm(1,F['dau'].w(20,16,120+40*w+5*q(t*9)*w),V(0,-.1,1),V(0,-1,0),(.05,.05,.05,.08))
    d=F['dad']; W=ST['wk'][0]+V(3.5,2.5,1.5); match(d,W,t); sw=14*q(t*11)*go; s.rest(0,sw); s.rest(1,-sw) if t<1.45 else s.arm(1,lerp(s.w(21,8,88),V(30,-34,2.2),ez((t-1.45)/.3)),V(-.5,.8,-.1),V(0,0,-1),(.2,.2,.25,.3)); candles((0,0,ez((t-.2)/.4)),t*12)
    cam(t,T,(-158,-292,46),(-128,-248,40),(38,-20,24),(38,-20,27),28,(30,-10,20),5.6)
def jug(m,k,lift=0):
    p=lerp(V(-26,25,34),V(-24,14,43),k); tl=lerp(5,62,k); ax=Vector((-.45,-.9,0)).normalized(); d_=V(.80,-.60,0); R=Matrix.Rotation(math.radians(tl),4,Vector(np.cross(V(0,0,1),d_))); M=Matrix.Translation(Vector(p))@R@Matrix.Translation(Vector((0,0,-7))); ST['jug'].matrix_world=M; bpy.context.view_layer.update()
    lip=np.array(M@Vector(tuple(d_*5.0+V(0,0,14.3))));
    if k>.75: end=V(-12,3,20); Q=[lip+(end-lip)*V(1,1,0)*u+V(0,0,(end-lip)[2]*u**2) for u in np.linspace(0,ez((k-.75)/.25),9)]; len(Q)>1 and k>.78 and ny.dyn(model.tube('strm',[tuple(x) for x in Q],.75,C['white']))
    sd=un(np.cross(d_,V(0,0,1))); up=np.array(M.to_3x3()@Vector((0,0,1)))
    m.arm(1,p+sd*-6.4*-1*0+V(-9.5,3.0,3),un(V(.9,-.45,-.1)),un(V(.35,.75,-.35)),(.6,.65,.7,.75),'wrap'); m.arm(0,p+V(4,10.0,-8),un(V(-.35,-.85,.2)),un(V(-.2,-.1,1)),(.4,.4,.45,.5),'wrap')
def match(d,tgt,t,s=1):
    tgt=np.asarray(tgt,float); u=un(V(.35,-.75,-.35)); pin=tgt-u*8; ny.dyn(model.tube('mt',[tuple(pin-u*2),tuple(tgt)],.28,C['wood'])); flame(tgt,.7,t*12); d.arm(0,pin-u*9+V(0,2,3),un(u+V(0,0,-.2)),un(V(.1,-.4,-1)),(.6,.7,.8,.9),'pinch'); d.rest(1)
def s2(t,T):   # мама льёт сливки, сын поворачивает ручку, переглянулись
    base(10,.5); tumhome(); m,s=F['mom'],F['son']; q=math.sin; g=ez((t-1.7)/.35)
    s.set(43,-55,FL,40,8+2*g,0,look=lerp(V(14,-10,17),V(*MS,62),g),roll=5*g); eye=s.face(0,12,158); m.set(*MS,FL,184,11-4*g,1.5*q(t*1.7),look=lerp(V(-12,4,24),eye,ez((t-1.5)/.4)),roll=-6*ez((t-1.6)/.5)); k=1-.0*t; jug(m,1-.55*ez((t-1.9)/.6)); cake(-84,-8,0,ice=False)
    l.O['piv_knob'].rotation_euler[1]=math.radians(lerp(0,80,ez((t-.5)/.7))); l.em('m_glow',2.0*ez((t-.9)/.3)); l.em('m_disp',1.5)
    kb=np.array(l.O['piv_knob'].matrix_world.translation); s.arm(0,kb+V(4,-15.5,-1),V(-.25,1,.06),V(-.3,0,1)*(1),(.5,.55,.6,.65),'wrap'); s.arm(1,(42,-34,2.2),V(-.3,.9,-.1),V(0,0,-1),(.2,.2,.25,.3)); table(t,(178,0,5)); F['dad'].rest(0);F['dad'].rest(1);F['aje'].lap(0);F['aje'].lap(1);F['dau'].lap(0);F['dau'].lap(1); candles((0,0,1),t*12)
    cam(t,T,(-58,-222,42),(-54,-198,40),(-3,-8,32),(-3,-8,36),38,(0,-8,30),3.2)
def s3(t,T):   # через плечо сына: экран идёт вниз
    base([9,8,7][min(2,int(t/.533))],.45); tumhome(); s=F['son']; s.set(46,-57,FL,38,6,0,look=(13.5,-10,27)); F['mom'].set(*MS,FL,186,9,0,look=(-10,0,22)); F['mom'].arm(1,(-26,20,6),V(.6,-.8,-.1),V(0,0,-1)); F['mom'].arm(0,(-40,22,2),V(.3,-.9,0),V(0,0,-1)); s.rest(0); s.arm(1,(40,-32,2.2),V(-.3,.9,-.1),V(0,0,-1)); cake(-84,-8,0,ice=False); table(t,(178,0,5)); [F[k].lap(i) for k in('aje','dau') for i in(0,1)]; F['dad'].rest(0);F['dad'].rest(1); candles((0,0,1),t*12)
    cam(t,T,(36,-112,44),(33,-104,42),(18,-10,28),(17,-10,28),42,(13.4,-10,27),2.2)
def s4(t,T):   # лицо сына: синий свет, считает на пальцах, оборачивается к столу
    base(6,.75); s=F['son']; q=math.sin; r=ez((t-1.25)/.35); s.set(40,-58,FL,30-28*r,7-5*r,0,look=lerp(V(14,-10,27),V(185,-10,20),r),mx=1.5,roll=4*q(t*2)); n=min(3,1+int(t/.42)); cu=[.05 if i<n else 1.35 for i in range(4)]
    s.arm(1,s.w(13,24,134-4*r),un(V(.05,.15,1)),un(V(-.35,1,0)),cu,'wrap'); s.arm(0,(24,-34,2.2),V(-.4,.9,0),V(0,0,-1)); [F[k].show(False) for k in('mom','dad','aje','dau')]; cake(-84,-8,0,ice=False); ST['bl'].location=(20,-26,30); ST['bl'].data.energy=5200; area('ks',(-30,60,110),(40,-60,30),90000,(1,.76,.5),60,50); candles((0,0,0),0)
    cam(t,T,(27,46,33),(28,38,33),(41,-58,28),(42,-58,28),50,(40,-50,30),1.8)
def s5(t,T):   # стол: последняя свеча, все оборачиваются, папа зовёт
    base(5,.5); tumhome(); r=ez((t-.95)/.4); q=math.sin; ey=lerp(V(176,-3,14),V(-10,-20,45),r); a,g,d=F['aje'],F['dau'],F['dad']; table(t,ey,dad=False); d.set(172,55,FL,180-24*r,12-9*r,0,look=ey)
    li=ez((t-.45)/.35); candles((li,1,1),t*12)
    if t<1.25: match(d,lerp(ST['wk'][0]+V(1,1,.6),ST['wk'][0]+V(10,14,8),ez((t-.85)/.4)),t)
    else: b=ez((t-1.2)/.35); y=.5+.5*q((t-1.3)*9); d.arm(1,d.w(27,24,134+7*y*b),un(V(-.25+.75*y,-.35,.9-.5*y)),un(V(1,-.1,.2)),(.1+.5*y,.12+.5*y,.15+.5*y,.2+.5*y)); d.rest(0)
    a.arm(1,a.w(12,30,108+16*r),a.dirw(-.6,.6,.5),a.dirw(-.8,0,-.2),(.3,.3,.35,.4)); a.arm(0,a.w(-12,30,108+16*r),a.dirw(.6,.6,.5),a.dirw(.8,0,-.2),(.3,.3,.35,.4)); g.lap(0); w=r; g.arm(1,g.w(20,18,112+34*w+4*q(t*10)*w),un(V(-.2,-.1,1)),V(0,-1,0),(.05,.05,.05,.08)); F['mom'].show(False); F['son'].show(False)
    cam(t,T,(168,-222,34),(171,-198,32),(184,14,14),(185,14,17),35,(178,20,14),2.6)
CK=(-58,-14,0)
def s6(t,T):   # мама дописывает крем, сын крадёт с пальца, мама мажет ему нос
    base(4,.5); m,s=F['mom'],F['son']; q=math.sin; cake(*CK,ice=True,ber=1); a=ez((t-.25)/.45)*(1-ez((t-.95)/.4)); eat=ez((t-.95)/.4); tch=ez((t-1.75)/.35); bk=ez((t-2.35)/.3)
    s.set(-111+3*eat,-17,FL,-84+4*eat,10*a+2-7*tch,0,look=lerp(lerp(V(*CK)+V(0,0,20),V(-60,40,60),eat),V(-60,40,56),tch),roll=6*q(t*6)*bk); nose=s.face(0,12.6,157.4); m.set(-54,44,FL,176+10*tch,13+5*tch,0,look=lerp(V(*CK)+V(0,0,18),nose,ez((t-.9)/.4)),roll=7*tch)
    st=V(*CK)+V(-10,-3,20.5); mouth=s.face(0,12.2,152.5); p=lerp(lerp(s.w(10,30,118),st,ez((t-.1)/.45)),mouth,eat); s.arm(1,p,un(lerp(V(.8,.1,-.5),V(-.35,.35,.85),eat)),un(lerp(V(.2,.2,-1),V(-.9,0,.1),eat)),(.12,1.1,1.2,1.25),'wrap',pole=V(-.2,-.25,-1),tip=True); s.arm(0,(-84,2,2),V(.95,.1,0),V(0,0,-1),(.2,.2,.25,.3))
    c=lerp(V(-54,0,26),nose+V(2.2,.6,1.0),tch)+V(14,8,6)*bk; m.arm(1,c,un(lerp(V(-.1,-.9,-.4),V(-.9,-.4,-.1),tch)),un(V(-.2,.2,-1)),(.10,1.0,1.1,1.2),'wrap',tip=True); m.arm(0,(-33,12,2),V(.1,-.95,-.1),V(0,0,-1),(.2,.2,.25,.3))
    if tch>.97: ny.dyn(ny.ball('dab',[s.face(0,13.0,157.8)],1.5*s.H,C['white']))
    if .5<t<1.35: ny.dyn(ny.ball('dab2',[p],1.0,C['white']))
    table(t,(-60,0,40)); [F[k].lap(i) for k in('aje','dau') for i in(0,1)]; F['dad'].rest(0);F['dad'].rest(1); candles((1,1,1),t*12)
    cam(t,T,(-72,-232,44),(-78,-206,42),(-79,0,33),(-89,0,35),41,(-70,-14,30),3.0)
def walk(t,x,y,yaw,a,H,look,sp=5.2,lean=5): b=abs(math.sin(t*sp)); a.set(x,y,FL+2.2*b*H,yaw,lean,2.0*math.sin(t*sp),look=look); return math.sin(t*sp)
def carry(m,dx=26,h=108):
    c=m.w(0,34,h); cake(*c,ice=True,ber=1); u,sd=m.dirw(0,1,0),m.dirw(1,0,0); m.arm(1,c+sd*13.5-u*7+V(0,0,1.5),un(u-sd*.45),un(V(0,0,1)-sd*.4),(.5,.5,.55,.6)); m.arm(0,c-sd*13.5-u*7+V(0,0,1.5),un(u+sd*.45),un(V(0,0,1)+sd*.4),(.5,.5,.55,.6)); return c
def s7(t,T):   # экран крупно, перед ним проносят торт
    base(3 if t<.8 else 2,.45); tumhome(); m,s=F['mom'],F['son']; x=lerp(-120,140,t/T); walk(t,x,-70,-90,m,1,(200,-20,40)); carry(m); s.show(False); table(t,(40,-40,40)); [F[k].lap(i) for k in('aje','dau') for i in(0,1)]; F['dad'].rest(0);F['dad'].rest(1); candles((1,1,1),t*12)
    cam(t,T,(-4,-150,30),(4,-142,30),(10,-8,25),(11,-8,25),55,(13.4,-10,27),2.0)
def s8(t,T):   # камера идёт вместе с ними к столу
    base(1,.5); tumhome(); m,s=F['mom'],F['son']; u=t/T; x=lerp(14,96,ez(u)*.5+u*.5); sw=walk(t,x,-66,-90+30*ez((u-.6)/.4),m,1,(180,0,20)); carry(m); s2_=walk(t+.3,x-31+4*u,-92,-80,s,.72,lerp(V(180,0,30),V(x,-60,60),ez((t-.8)/.4)),6.4); s.arm(1,s.w(8,26,116),s.dirw(-.2,1,.1),s.dirw(-1,0,0),(.7,.75,.8,.85),'wrap'); s.rest(0,10*s2_); g=ez((t-.9)/.8); table(t,(x,-60,45),stand=g); a=F['aje']; [a.arm(i,a.w((-1)**(i+1)*(16+10*g),34,104+14*g),a.dirw((-1)**(i+1)*.3,1,.3*g),V(0,0,1)*(2*g-1) if abs(2*g-1)>.1 else V(0,0,1),(.2,.2,.25,.3)) for i in(0,1)]; F['dau'].lap(0);F['dau'].arm(1,F['dau'].w(18,18,112+34*g+4*math.sin(t*10)*g),V(-.1,-.1,1),V(0,-1,0),(.05,)*4)
    d=F['dad']; [d.arm(i,d.w((-1)**(i+1)*(20+12*g),28,104+12*g),d.dirw((-1)**(i+1)*.5,1,.2),V(0,0,1),(.2,.2,.25,.3)) for i in(0,1)]; candles((1,1,1),t*12)
    cam(t,T,(18,-306,40),(104,-296,38),(34,-10,22),(128,-10,18),36,(x,-60,30),3.4)
def fw(t,t0=0):
    for i,(x,z,a) in enumerate(((110,120,0),(200,96,.35),(150,140,.9),(228,128,1.4),(96,92,1.9),(180,118,2.4),(130,104,2.9),(214,140,3.3))):
        u=(t-t0-a)/1.3
        if 0<u<1:
            rq=random.Random(i); r=34*(1-math.exp(-3*u)); fd=1-u
            for j in range(40): v=un(V(rq.gauss(0,1),.1*rq.gauss(0,1),rq.gauss(0,1))); e=V(x,230,z)+v*r-V(0,0,14*u*u); ny.dyn(model.tube('fw',[tuple(e-v*r*.62*fd),tuple(e)],.8*fd+.1,C['fw']))
def fam(t,up,hug=1):
    """полночь: все вместе у стола"""
    q=math.sin; ctr=V(176,-6,34); m,s,d,a,g=[F[k] for k in('mom','son','dad','aje','dau')]; j=2.2*abs(q(t*5.5))*up
    m.set(138,26,FL,-172+3*q(t*1.4),4,0,look=lerp(ctr,V(*(d.w(0,0,160)) ),.0) if t<1.7 else V(118,-10,30),roll=5*q(t*1.1)); d.set(176,54,FL,180,5,1.5*q(t*1.7),look=ctr); a.set(238,14,FL+3,128,5,0,look=ctr if t<1.5 else V(212,30,30)); g.set(212,34,FL+26+j*1.6,188,4,2*q(t*3),look=ctr,roll=6*q(t*2)); s.set(110,-14,FL+j,-62,3,2*q(t*3+1),look=ctr if t<1.6 else m.w(0,0,150),roll=-5*q(t*2))
def s9(t,T):   # 00:00: бокалы, объятия, салют
    base(0,.5); tumhome(); up=ez((t-.15)/.55); fam(t,up); cake(178,-14,TZ,ice=True,ber=1,rz=.6); im=.85; x=max(0,t-im); r=lerp(16,5.4,ez((t-.1)/.75))+1.6*ez((t-1.6)/.8); C0=V(177,4,lerp(8,31,up)); q=math.sin
    P=[(F['mom'],1,150),(F['dad'],0,85),(F['dau'],1,40),(F['aje'],0,330),(F['son'],0,205)]
    for i,(p,h,an) in enumerate(P): an=math.radians(an); hold(p,h,C0+V(math.cos(an)*r*1.05,math.sin(an)*r*.9,(0,2,-1,0,-3)[i]),i)
    hug=ez((t-1.5)/.6); F['mom'].arm(0,lerp(F['mom'].w(-20,18,100),F['son'].w(4,-10,134),hug),V(-.2,-.9,-.3),V(-.4,.4,-1),(.2,.2,.25,.3)); F['dad'].arm(1,lerp(F['dad'].w(20,10,95),F['mom'].w(13,-12,128),hug),V(-.9,-.3,0),V(0,-1,-.2),(.2,.2,.25,.3)); F['dau'].rest(0);F['aje'].rest(1);F['son'].rest(1); candles((1,1,1),t*12); fw(t,-.1); cr=.6+.4*math.sin(t*9); ST['kn'].data.energy=70000+90000*cr; ST['kn'].data.color=(.9,.66,.45)
    cam(t,T,(168,-238,30),(168,-212,32),(168,20,26),(168,20,30),33,(176,10,30),3.6)
def s10(t,T):   # комбайн на острове, за ним семья в тепле
    base(0,.5); tumhome(); fam(t+3.2,.35); sn=F['son']; sn.set(106,-22,FL,118,3,2*math.sin(t*2),look=(20,-60,40) if t<2.2 else sn.w(30,30,190),roll=6*math.sin(t*2.4)); cake(178,-14,TZ,ice=True,ber=1,rz=.6); q=math.sin; F['mom'].arm(0,sn.w(-8,-8,140),V(-.5,-.8,-.2),V(-.3,.2,-1),(.2,.2,.25,.3)); F['mom'].arm(1,F['dad'].w(15,8,112),V(.8,.3,0),V(0,1,0),(.2,.2,.25,.3)); F['dad'].arm(1,F['mom'].w(13,-12,128),V(-.9,-.3,0),V(0,-1,-.2),(.2,.2,.25,.3)); F['dad'].arm(0,F['dau'].w(-10,-6,128),V(.9,-.3,0),V(0,-1,-.2),(.2,.2,.25,.3)); F['dau'].lap(0);F['dau'].arm(1,F['dau'].w(20,18,150+4*q(t*9)),V(-.1,-.1,1),V(0,-1,0),(.05,)*4); F['aje'].lap(0);F['aje'].lap(1);sn.rest(0); sn.arm(1,sn.w(25,18,146+5*q(t*9)),V(-.25+.3*q(t*9),-.1,1),V(-.5,-.85,0),(.05,)*4); candles((1,1,1),t*12); fw(t,-1.2); ST['kn'].data.energy=120000; ST['kn'].data.color=(.9,.66,.45)
    cam(t,T,(-44,-188,30),(-52,-200,31),(47,-20,30),(43,-20,33),23,(2,-10,22),2.4)
CG={'fam_green':.42,'fam_red':.26,'fam_navy':.16,'fam_cream':.5,'fam_rose':.36,'fam_white':.62,'fam_hair':.06,'fam_ghair':.5,'fam_skin':.34,'fam_wall':.2,'fam_floor':.17,'fam_blk':.09,'fam_dark':.07,'fam_wood':.22}
def clay():
    """серый макет для ИИ: только кадр и движение; у людей разный тон серого"""
    for o in bpy.data.objects:
        if o.type not in('MESH','CURVE','META'): continue
        ns=[q.material.name if q.material else '' for q in o.material_slots]
        if any(n.split('.')[0] in('fam_bulb','fam_fire','fam_fw','fam_led') for n in ns): o.hide_render=True; continue
        for q in o.material_slots:
            if q.material and not q.material.name.startswith(('m_','clay')):
                n=q.material.name.split('.')[0]; v=round(CG.get(n,.3),2); k=f'clay{v}'; m=bpy.data.materials.get(k)
                if not m: m=bpy.data.materials.new(k); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(v,v,v,1); b.inputs['Roughness'].default_value=.9
                q.link='OBJECT'; q.material=m
def clights():
    for o in bpy.data.objects:
        if o.type=='LIGHT': o.data.color=(1,1,1)
def main():
    M=sys.argv
    if os.environ.get('LEN'):
        ov={a.split('=')[0]:float(a.split('=')[1]) for a in os.environ['LEN'].split(',')}; SH[:]=[(a,ov.get(a,b)) for a,b in SH]
    build(); w,spp=int(M[4 if M[1]=='still' else 3]),int(M[5 if M[1]=='still' else 4]); scene.cfg(l.sc,w,spp); y=l.sc.cycles; y.max_bounces=5; y.diffuse_bounces=2; y.glossy_bounces=3; y.transmission_bounces=3; R=l.sc.render; R.use_motion_blur=False; R.use_persistent_data=False; D=dict(SH)
    if M[1]=='still':
        for q in M[2].split(','): s,t=q.split(':'); globals()[s](float(t),D[s]); R.filepath=os.path.abspath(f'{M[3]}_{s}_{t}.png'); os.environ.get('CLAY') and (clay(),clights()); bpy.ops.render.render(write_still=True)
    else:
        os.makedirs(M[2],exist_ok=True); N,k=int(M[5]),int(M[6]); J=[]; i=0
        for s,T in SH:
            for f in range(int(round(T*FPS))): J.append((i,s,f/FPS,T)); i+=1
        only=M[7].split(',') if len(M)>7 else None
        for i,s,t,T in J[k::N]:
            o=os.path.abspath(f'{M[2]}/f{i:04d}.png')
            if (only and s not in only) or os.path.exists(o): continue
            globals()[s](t,T); R.filepath=o
            if os.environ.get('CLAY'): clay(); clights()
            bpy.ops.render.render(write_still=True)
if __name__=='__main__': main()
