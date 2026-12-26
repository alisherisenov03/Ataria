"""«Последние 10 секунд», v5: часы на стене 3-2-1 -> 12:00 -> камера к семье, праздник (5,7-17,5 с фильма). Основа v4: 24 к/с, настоящие шаги (стопа стоит, пока на ней вес), движения не короче 0,7 с.
python3 takt.py still 0,3.9 ПРЕФ W SPP | anim DIR W SPP N K [STEP]   (CLAY=1 серый макет для Higgsfield) | check"""
import sys,os,math,types,numpy as np
import ny
D0=os.path.dirname(os.path.abspath(__file__))
# фигуры без «приклеенных» ног: юбка до колена у мамы, ноги рисуются на каждый кадр
s_=open(D0+'/ny.py').read(); i=s_.index('def person('); j=s_.index('def world('); p_=s_[i:j]
p_=p_.replace("(T(0,0,92),T(0,2,6),16*s,25*s)","(T(0,0,92),T(0,1,56),15.5*s,18.5*s)").replace("+[(T(q*8,0,90),T(q*9,0,8),9*s,6*s) for q in (-1,1)]","").replace("if not dress and not seat:","if False:").replace("elif seat: body+=[(T(-6,0,95),T(6,0,95),13*s,13*s)]","elif seat: body+=[(T(-6,0,95),T(6,0,95),13*s,13*s),(T(0,0,92),T(0,1,56),15*s,17*s)]")
exec(p_,ny.__dict__)
s_=open(D0+'/nyfam.py').read().replace("((158,16),(186,20),(236,14))","((143,16),(203,20),(238,14))"); n=types.ModuleType('nyfam2'); n.__file__=D0+'/nyfam.py'; sys.modules['nyfam2']=n; exec(compile(s_,'nyfam2','exec'),n.__dict__)
V,un,ez,lerp,F,ST,FL,TZ,l=n.V,n.un,n.ez,n.lerp,n.F,n.ST,n.FL,n.TZ,n.l
from scipy.interpolate import CubicSpline
q=math.sin; T=18.0; FPS=24; T0=float(os.environ.get('T0','6.2')); T1=float(os.environ.get('T1','18')); CC=V(297,149,118); CK=V(60,-2,0); TC=V(173,0,TZ)
S=lambda t,a,b:ez((t-a)/(b-a))
def K(t,*k):
    if t<=k[0][0]: return np.asarray(k[0][1],float)
    for (a,p),(b,r) in zip(k,k[1:]):
        if t<=b: return lerp(np.asarray(p,float),np.asarray(r,float),ez((t-a)/(b-a)))
    return np.asarray(k[-1][1],float)
# ---- где стоит и куда повёрнут каждый (x,y,yaw)
def P_mom(t): x,y=K(t,(5.7,(54,47)),(8.8,(137,33))); w=K(t,(5.1,184),(6.7,266),(9.5,266),(10.9,200)); return x,y,float(w)
def P_son(t): x,y=K(t,(5.2,(103,-10)),(6.9,(99,-22)),(12.6,(99,-22)),(14.2,(101,-20))); w=K(t,(0,97),(5.2,97),(7.2,278),(12.4,278),(14.4,205)); return x,y,float(w)
def P_dad(t): x,y=K(t,(11.2,(185,55)),(12.9,(174,53))); w=K(t,(5.0,196),(6.4,166),(9.0,166),(10.0,184),(11.2,184),(12.6,170)); return x,y,float(w)
P=dict(mom=P_mom,son=P_son,dad=P_dad); FT={}
def stepper(k,H):
    """опорные стопы: пока одна в воздухе, другая стоит неподвижно"""
    f=P[k]; N=int(T*FPS)+1; hw=8*H
    def home(i,t): x,y,w=f(min(t,T)); a=math.radians(w); sx=-hw if i==0 else hw; return np.array([x+sx*math.cos(a),y+sx*math.sin(a),w])
    pl=[home(0,0),home(1,0)]; sw=None; out=[]; last=1; D=.42 if H>.9 else .36
    for fr in range(N):
        t=fr/FPS
        if sw is None:
            e=[]
            for i in(0,1): h=home(i,t+.22); e.append(np.hypot(*(h[:2]-pl[i][:2]))/ (9*H)+abs(h[2]-pl[i][2])/20)
            i=int(np.argmax(e)); 
            if e[0]>1 and e[1]>1: i=1-last
            if e[i]>1 or (e[i]>.35 and np.abs(np.array(f(min(T,t+.3)))-np.array(f(t))).max()<.4): sw=(i,t,pl[i].copy(),home(i,t+D+.16)); last=i
        pos=[pl[0].copy(),pl[1].copy()]; z=[0,0]
        if sw:
            i,t0,a,b=sw; u=(t-t0)/D; 
            if u>=1: pl[i]=b; pos[i]=b.copy(); sw=None
            else: e_=ez(u); pos[i]=a+(b-a)*e_; z[i]=(3+.10*np.hypot(*(b-a)[:2]))*math.sin(math.pi*u)*H
        out.append((pos,z))
    FT[k]=out
def body(k,t,lean=0,roll=0,look=None,hr=0,mx=1.15,dz=0):
    a=F[k]; x,y,w=P[k](t); (p,z)=FT[k][min(len(FT[k])-1,int(round(t*FPS)))]; mid=(p[0][:2]+p[1][:2])/2; sep=np.hypot(*(p[0][:2]-p[1][:2])); drop=max(0,sep-16*a.H)**2/(330*a.H); up=(z[0]-z[1])*.10
    c=lerp(V(x,y,0),V(mid[0],mid[1],0),.35); a.set(c[0],c[1],FL-drop-.3*a.H+dz,w,lean,roll+up,look=look,roll=hr,mx=mx)
    for i in(0,1):
        hip=a.w(-8 if i==0 else 8,0,90); yw=math.radians(p[i][2]); fw_=V(-math.sin(yw),math.cos(yw),0); an=V(p[i][0],p[i][1],FL+8*a.H+z[i]); bare=k=='mom'; m=n.C['skin'] if bare else a.cloth; r=(7.0,5.2,3.6) if bare else (8.6,6.6,5.6)
        kn,_=ny.ik(hip,an,41.7*a.H,40.8*a.H,fw_+V(0,0,.05)); h=a.H; ny.dyn(ny.blob('leg',[(hip,kn,r[0]*h,r[1]*h),(kn,an,r[1]*h,r[2]*h)],m,1.3*h,2.0)); ny.dyn(ny.blob('shoe',[(an-fw_*3*h-V(0,0,4.6*h),an+fw_*12*h-V(0,0,5.4*h),4.4*h,3.6*h)],n.C['dark'],1.2*h,2.0))
    return a
def swing(k,t):
    p,_=FT[k][min(len(FT[k])-1,int(round(t*FPS)))]; w=math.radians(P[k](t)[2]); f=V(-math.sin(w),math.cos(w),0); d=float(np.dot((p[1]-p[0])[:2],f[:2])); return d*.32
# ---- рука = (запястье, направление, ладонь, пальцы); смешиваем плавно
def rest(a,i,sw=0): x=-1 if i==0 else 1; return (a.w(x*(20 if a.H>.8 else 21),5+sw*(1 if i==0 else -1),87),a.dirw(-x*.08,.22+sw*.01,-1),a.dirw(-x,0,0),(.35,.4,.45,.5))
def mix(*k):   # k: (вес, поза); первый — основа, далее накладываются
    W,d,nn,c=k[0][1]; d,nn,c=un(d),un(nn),np.array(c,float); W=np.asarray(W,float)
    for u,(W2,d2,n2,c2) in k[1:]: W=lerp(W,np.asarray(W2,float),u); d=un(lerp(d,un(d2),u)+1e-6); nn=un(lerp(nn,un(n2),u)+1e-6); c=lerp(c,np.array(c2,float),u)
    return W,d,nn,tuple(c)
def put(a,i,po,tip=False,pole=None,thumb='rest'): a.arm(i,po[0],po[1],po[2],po[3],thumb,pole=pole,tip=tip)
def scene_(t):
    n.base(max(0,10-int(t+1e-6)),.5); n.tumhome()
    br=lambda p,s=1.0:s*q(t*1.9+p)
    # --- мама
    reach=S(t,3.0,4.0)*(1-S(t,4.5,5.2)); lift=S(t,5.0,5.9); down=S(t,8.7,9.7)
    son_h=V(*P_son(t)[:2],FL+.72*160); face=V(88,-10,FL+.72*158)
    lk=lerp(lerp(CK+V(0,0,18),face,S(t,2.6,3.4)),V(174,30,40),S(t,5.2,6.3)); lk=lerp(lk,TC+V(0,0,12),S(t,8.3,9.1)); lk=lerp(lk,V(150,150,105),S(t,10.0,10.9)); lk=lerp(lk,V(100,-20,30),S(t,11.6,12.7)); lk=lerp(lk,V(60,-120,45),S(t,14.0,15.2))
    m=body('mom',t,lean=9+7*reach-9*S(t,5.0,6.0)+13*S(t,8.6,9.4)*(1-S(t,9.6,10.5))+3*S(t,11.6,12.8)+br(0,.5),roll=1.2*q(t*1.1)*(1-lift),look=lk,hr=5*reach+4*S(t,11.8,12.9))
    c=lerp(lerp(CK,m.w(0,35,112),lift),TC,down); n.cake(*c,ice=True,ber=1)
    u_,sd=m.dirw(0,1,0),m.dirw(1,0,0); g=[(c-sd*13.5-u_*7+V(0,0,1.5),un(u_+sd*.45),un(V(0,0,1)+sd*.4),(.5,.5,.55,.6)),(c+sd*13.5-u_*7+V(0,0,1.5),un(u_-sd*.45),un(V(0,0,1)-sd*.4),(.5,.5,.55,.6))]
    grab=S(t,4.4,5.1); let=S(t,9.7,10.6)
    tipoff=V(0,0,0); nose=F['son'].face(0,12.6,157.4) if False else None
    # --- сын (до рук мамы: нужен нос)
    gig=S(t,3.9,4.4)*(1-S(t,5.0,5.8)); joy=S(t,10.1,11.0)*(1-S(t,12.0,13.0))
    ls=lerp(V(13.4,-10,27),CK+V(0,0,20),S(t,1.2,2.1)); ls=lerp(ls,V(56,44,62),S(t,2.6,3.4)); ls=lerp(ls,V(176,20,40),S(t,5.4,6.8)); ls=lerp(ls,TC+V(0,0,18),S(t,8.6,9.4)); ls=lerp(ls,V(150,150,105),S(t,10.0,10.8)); ls=lerp(ls,V(134,30,66),S(t,11.9,12.9)); ls=lerp(ls,V(14,-14,30),S(t,13.6,14.8))
    s=body('son',t,lean=6+2*gig*q(t*11)-3*S(t,5,6)+br(1,.5),roll=1.4*gig*q(t*9),look=ls,hr=5*gig,mx=1.3,dz=1.6*joy*q(t*8.5)-1.2*joy)
    if t>3.95: ny.dyn(ny.ball('dab',[s.face(0,13.0,157.8)],1.1,n.C['white']))
    nose=s.face(0,12.9,157.6)
    ov=S(t,5.0,5.9); cnt=(V(85,-20,2),V(-.9,.35,-.1),V(0,0,-1),(.15,.15,.2,.25)); sw=swing('son',t)
    up=lambda i:(s.w((-1)**(i+1)*17,10,170),V(0,.1,1),s.dirw(0,1,0),(.12,)*4)
    put(s,0,mix((1,rest(s,0,sw)),(1-ov,cnt),(joy,up(0)))); put(s,1,mix((1,rest(s,1,sw)),(joy,up(1))))
    # --- руки мамы
    bi=lerp(lerp(CK+V(-20,14,40),CK+V(-3,2,23.5),S(t,.3,1.7)),CK+V(-19,15,34),S(t,2.1,3.0)); A1=(bi,V(.4,-.7,-.6),V(-.1,.2,-1),(.35,.9,1.0,1.1))
    hug1=(s.w(-6,-9,135),V(-.55,-.75,-.25),V(-.1,.2,-1),(.2,)*4); hug=S(t,11.5,12.8); r1=rest(m,1,swing('mom',t)); chest=(m.w(7,19,121),m.dirw(-.8,.2,.5),m.dirw(0,-1,0),(.3,)*4)
    put(m,1,mix((1,A1),(S(t,2.3,3.2),(V(31,17,2),V(.15,-.95,-.1),V(0,0,-1),(.2,.2,.25,.3))),(grab,g[1]),(let,chest),(hug,hug1)),tip=False)
    A0=(V(86,17,2),V(-.1,-.95,-.1),V(0,0,-1),(.2,.2,.25,.3)); w0=nose+V(1.2,2.0,.4)-un(V(.35,-.9,-.12))*17.5; N0=(w0,V(.35,-.9,-.12),V(.1,-.1,-1),(.10,1.0,1.1,1.2))
    d=F['dad']; hugd=(V(166,60,-90+107*1.07*1.0),V(.9,.35,0),V(0,1,0),(.2,)*4)
    put(m,0,mix((1,A0),(reach,N0),(grab,g[0]),(let,(m.w(-7,19,118),m.dirw(.8,.2,.5),m.dirw(0,-1,0),(.3,)*4)),(hug,hugd)))
    # --- папа
    ld=lerp(TC+V(0,0,10),V(100,40,55),S(t,4.8,5.9)); ld=lerp(ld,V(150,10,20),S(t,8.2,9.2)); ld=lerp(ld,V(160,150,110),S(t,10.1,11.0)); ld=lerp(ld,V(120,0,40),S(t,11.8,12.9)); ld=lerp(ld,V(60,-120,45),S(t,14.2,15.4))
    d=body('dad',t,lean=4+br(2,.6)+3*S(t,11.6,12.8),roll=1.0*q(t*.9),look=ld); be=S(t,5.4,6.4)*(1-S(t,7.4,8.4)); y=.5+.5*q((t-5.4)*5.2)
    wave=(d.w(-25,25,130+5*y),V(-.25+.4*y,-.3,.9),V(1,-.2,.1),(.15+.3*y,)*4); hg=S(t,11.4,12.7); hD=(m.w(-13,-12,128),V(-.9,-.3,0),V(0,-1,-.2),(.2,)*4); gg=F['dau']
    put(d,1,mix((1,rest(d,1)),(hg,hD)),pole=lerp(d.dirw(.6,-.5,-1),V(.1,.4,-1),hg)); G=(V(206,24,FL+26+.66*132),V(.8,-.5,-.1),V(0,-.3,-1),(.2,)*4); put(d,0,mix((1,rest(d,0)),(be,wave),(S(t,11.9,13.2),G)))
    # --- дочка на стульчике и бабушка: всё время здесь
    lg=lerp(V(178,10,10),V(120,30,45),S(t,5.0,6.0)); lg=lerp(lg,TC+V(0,0,14),S(t,8.6,9.4)); lg=lerp(lg,V(170,150,110),S(t,10.05,10.8)); lg=lerp(lg,V(168,40,70),S(t,12.0,13.0)); lg=lerp(lg,V(60,-120,45),S(t,14.1,15.2))
    g_=F['dau']; g_.set(212,34,FL+26,178+4*q(t*.8),4+br(3,.7)+3*S(t,8.6,9.3),1.6*q(t*1.3),look=lg,roll=4*q(t*1.1)); cl=S(t,5.8,6.6)*(1-S(t,8.0,8.8))+S(t,10.2,10.9)*(1-S(t,12.2,13.0)); kk=3.2+4.2*(.5+.5*q(t*13))
    for i in(0,1): e=(-1)**(i+1); put(g_,i,mix((1,(g_.w(e*11,28,101),g_.dirw(-e*.3,1,0),V(0,0,-1),(.2,)*4)),(cl,(g_.w(e*kk,25,125),g_.dirw(-e*.2,.5,1),g_.dirw(-e,0,0),(.05,)*4))))
    la=lerp(V(190,10,20),V(110,30,45),S(t,5.2,6.4)); la=lerp(la,TC+V(0,0,14),S(t,8.6,9.6)); la=lerp(la,V(170,150,105),S(t,10.2,11.2)); la=lerp(la,V(200,34,50),S(t,12.0,13.2)); la=lerp(la,V(60,-120,45),S(t,14.3,15.5))
    a=F['aje']; a.set(240,14,FL+3,lerp(118,138,S(t,11.8,13.2)),5+br(4,.6),1.0*q(t*.9),look=la); ca=S(t,8.8,9.8)*(1-0*t)
    for i in(0,1): e=(-1)**(i+1); put(a,i,mix((1,(a.w(e*8,20,102),a.dirw(-e*.8,.4,0),V(0,0,-1),(.3,)*4)),(ca,(a.w(e*4,17,122),a.dirw(-e*.5,.2,1),a.dirw(-e,0,0),(.12,)*4))))
    n.candles((1,1,1),t*12*.7)
    if t>10: n.fw(t-10,-.05); cr=.6+.4*q(t*5); ST['kn'].data.energy=lerp(70000,70000+80000*cr,S(t,10,10.6)); ST['kn'].data.color=tuple(lerp(V(.45,.6,1),V(.9,.66,.45),S(t,10,10.6)))
    p_=CAM(t); l.cam(0,tuple(p_[:3]),tuple(p_[3:]),float(31-3*S(t,10.8,16)),tuple(p_[3:]),3.6,0)
CK_=[(0,(20,-116,36, 27,-12,28)),(2.6,(52,-164,43, 53,-4,33)),(5.2,(68,-190,46, 70,2,36)),(8.8,(136,-238,43, 156,6,33)),(10.8,(146,-262,42, 166,8,35)),(16,(-72,-322,38, 96,2,38))]
CAM=CubicSpline([k[0] for k in CK_],[k[1] for k in CK_],bc_type='clamped')
CK5=[(5.7,(297,80,118, 297,149,118)),(9.3,(296.5,74,119.5, 297,149,119.5)),(10.7,(286,8,112, 288,149,112)),(12.1,(240,-128,84, 228,86,76)),(13.5,(178,-238,53, 181,20,43)),(14.8,(160,-268,46, 168,12,41)),(18,(148,-284,45, 164,10,43))]
CAM5=CubicSpline([k[0] for k in CK5],[k[1] for k in CK5],bc_type='clamped')
HAND={}
def clock():
    """часы на стене: тёмный обод, светлый циферблат, красная секундная стрелка"""
    import bpy; e=bpy.data.objects.new('clk',None); bpy.context.scene.collection.objects.link(e); b=set(bpy.data.objects); m=n.model; P=lambda k,c,r,mt=0:m.P('clk_'+k,c,mt,r)[0]
    face,rim,ink,red,br=P('face',(.86,.83,.76),.55),P('rim',(.035,.035,.038),.32,.6),P('ink',(.02,.02,.022),.5),P('red',(.62,.03,.02),.4),P('br',(.72,.50,.24),.25,1)
    m.lathe('cf',[(0,0),(15.6,0),(15.6,1.0),(0,1.0)],face,n=96); m.lathe('cr',m.fil([(15.2,0),(17.2,0),(17.2,3.2),(15.6,3.2),(15.2,1.0)],.4),rim,n=96); m.lathe('cb',m.fil([(14.9,.9),(15.35,.9),(15.35,1.6),(14.9,1.6)],.12),br,n=96)
    for i in range(60):
        a=math.radians(i*6); L=1.7 if i%5==0 else .8; w_=.24 if i%5==0 else .1; o=n.room.box('tk',-w_,w_,-L/2,L/2,1.0,1.12,ink); o.location=(math.sin(a)*(14.1-L/2),math.cos(a)*(14.1-L/2),0); o.rotation_euler=(0,0,-a)
    f=bpy.data.fonts.load('/home/user/Ataria/brand/fonts_hand/Montserrat[wght].ttf')
    for k in range(1,13):
        a=math.radians(k*30); c=bpy.data.curves.new('nm','FONT'); c.body=str(k); c.font=f; c.size=3.5; c.align_x='CENTER'; c.align_y='CENTER'; c.extrude=.05; c.offset=.085; o=bpy.data.objects.new('nm',c); o.data.materials.append(ink); bpy.context.scene.collection.objects.link(o); o.location=(math.sin(a)*10.2,math.cos(a)*10.2,1.06)
    for k,(L,t_,w_,z,mt) in dict(h=(6.8,1.6,.55,1.5,ink),m=(11.2,2.0,.40,1.8,ink),s=(13.0,3.6,.20,2.1,red)).items(): HAND[k]=n.room.box('hd'+k,-w_,w_,-t_,L,z,z+.16,mt)
    m.lathe('cp',[(0,1.4),(.75,1.4),(.75,2.4),(0,2.5)],red,n=40)
    for o in [x for x in bpy.data.objects if x not in b]: o.parent=e; ST['set'].append(o)
    e.location=tuple(CC); e.rotation_euler=(math.radians(90),0,0)
    d=bpy.data.lights.new('kc','AREA'); d.shape='RECTANGLE'; o=bpy.data.objects.new('kc',d); bpy.context.scene.collection.objects.link(o); ST['kc']=o
def tick(t):
    k=math.floor(t+1e-6); p=t-k; x=50+k-1+(min(1,p/.09) if p<.09 else 1+.22*math.exp(-(p-.09)*16)*math.cos((p-.09)*55)*(1 if p<.5 else 0)); mn=59+x/60; HAND['s'].rotation_euler=(0,0,-math.radians(x*6)); HAND['m'].rotation_euler=(0,0,-math.radians(mn*6)); HAND['h'].rotation_euler=(0,0,-math.radians((11+mn/60)*30))
# ---- семья: стопы на месте, каждое движение одно и длинное (1,5-2 с), ничего не повторяется
FM=dict(mom=(131,58,212),dad=(173,62,192),son=(100,20,226),dau=(213,50,176),aje=(253,26,128))
def fig(k,dy=0,lean=0,roll=0,look=None,hr=0,mx=1.1):
    a=F[k]; x,y,w=FM[k]; h=a.H; a.set(x,y,FL+(26 if k=='dau' else 3 if k=='aje' else -.4*h),w+dy,lean,roll,look=look,roll=hr,mx=mx)
    if k in('dau','aje'): return a
    for i in(0,1):
        c_=math.radians(w+(9 if i==0 else -9)); w_=math.radians(w); sx=(-8.5 if i==0 else 8.5)*h; an=V(x+sx*math.cos(w_),y+sx*math.sin(w_),FL+8*h); fw_=V(-math.sin(c_),math.cos(c_),0); bare=k=='mom'; m=n.C['skin'] if bare else a.cloth; r=(7.0,5.2,3.6) if bare else (8.6,6.6,5.6); hip=a.w(-8 if i==0 else 8,0,90)
        kn,_=ny.ik(hip,an,41.7*h,40.8*h,fw_+V(0,0,.05)); ny.dyn(ny.blob('leg',[(hip,kn,r[0]*h,r[1]*h),(kn,an,r[1]*h,r[2]*h)],m,1.3*h,2.0)); ny.dyn(ny.blob('shoe',[(an-fw_*3*h-V(0,0,4.6*h),an+fw_*12*h-V(0,0,5.4*h),4.4*h,3.6*h)],n.C['dark'],1.2*h,2.0))
    return a
def fam5(t):
    """лёгкая радость: переглядываются, один раз медленно и мягко чокаются"""
    n.base(0,.5); n.tumhome()
    for o in ST['set']:
        if o.name.split('.')[0]=='st' and (abs(sum((o.matrix_world@n.Vector(c)).x for c in o.bound_box)/8-212)>18): o.hide_render=True
    n.cake(*TC,ice=True,ber=1); up=S(t,12.7,15.3); dn=S(t,15.9,18.2)*.45; k_=up-dn; br=lambda p,s=.3:s*q(t*1.25+p); L=lambda a,b,t0,t1:lerp(a,b,S(t,t0,t1)); G1=V(150,24,31); G2=V(229,8,21)
    MF,DF=V(134,50,68),V(170,54,79)   # лица мамы и папы
    m=fig('mom',lean=4+br(0)+2.0*k_,roll=.6*q(t*.7),look=L(DF,V(152,20,40),12.6,14.6)+V(0,0,1.2*q(t*1.1)),hr=2.5*S(t,15.2,17.4))
    d=fig('dad',dy=6,lean=4+br(2)+2.2*k_,roll=.5*q(t*.65+1),look=L(MF,V(150,18,40),12.9,14.9)+V(0,0,1.2*q(t*1.0+2)))
    s=fig('son',lean=3+br(1)+1.5*k_,look=L(V(140,44,62),V(150,24,40),12.8,14.8))
    g=fig('dau',lean=4+br(3)+1.2*k_,look=L(V(246,22,46),V(226,10,30),12.8,14.8),hr=2.0*S(t,15.4,17.6)); a=fig('aje',lean=5+br(4)+2.0*k_,look=L(V(216,44,36),V(226,14,28),13.0,15.0))
    def glass(k,i,tu,p0,W): n.hold(k,i,lerp(k.w(*p0),W,k_),tu)
    glass(m,0,0,(-13,27,109),G1+V(-4.2,5,1)); glass(d,1,1,(13,28,107),G1+V(4.2,5,1)); glass(s,0,4,(-12,27,110),G1+V(-21,-3,-15)); glass(g,0,2,(-11,27,110),G2+V(-4.2,2,0)); glass(a,1,3,(11,28,107),G2+V(4.2,0,1))
    put(m,1,(s.w(-3,-10,136),V(-.62,-.72,-.30),V(-.1,.2,-1),(.22,)*4),pole=V(-.3,.5,-.8)); put(d,0,(g.w(8,-9,132),V(.93,-.3,-.15),V(0,-.4,-1),(.22,)*4),pole=V(-.1,.5,-.9))
    put(a,0,(a.w(-8,23,100),a.dirw(.6,.6,0),V(0,0,-1),(.25,)*4)); put(s,1,rest(s,1)); put(g,1,(g.w(10,27,103),g.dirw(-.4,1,0),V(0,0,-1),(.2,)*4))
    n.candles((1,1,1),t*5); n.fw(t-10,-.05); u=S(t,10,10.8); ST['kn'].data.energy=lerp(70000,120000+9000*q(t*1.6),u); ST['kn'].data.color=tuple(lerp(V(.45,.6,1),V(.9,.66,.45),u))
def scene5(t):
    if not HAND: clock()
    if t>=10.3 or not HAND.get('ok'): fam5(max(10.0,t)); HAND['ok']=1
    tick(t); u=S(t,9.8,12.2); n.area('kc',(262,40,150),tuple(CC),lerp(62000,18000,u),(1,.80,.58),60,40)
    p_=CAM5(t); mm=float(31-1*S(t,12.6,18)); l.cam(0,tuple(p_[:3]),tuple(p_[3:]),mm,tuple(p_[3:]) if t>12.4 else tuple(lerp(CC,V(*p_[3:]),S(t,10.6,12.4))),3.6,0)
def jerk():
    """проверка рук: положение локтя и кисти в каждом кадре, рывок = скачок скорости"""
    Q={}; o_=n.P2.arm3
    def spy(Sh,W,pole,cloth,a_,b_,s_,r=0,name=''): E,W2=ny.ik(Sh,W,a_,b_,pole); Q.setdefault(name,[]).append(np.concatenate([E,W2])); 
    n.P2.arm3=spy; bl=ny.blob; e_=n.bpy.data.meshes.new('e'); ny.blob=lambda *a,**k:n.bpy.data.objects.new('x',n.bpy.data.meshes.new('x')); h3=n.P2.hand3; n.P2.hand3=lambda *a,**k:h3(*a,**k) if k.get('draw')is False else None; n.fw=lambda *a:None; n.flame=lambda *a:None; print('старт',flush=True)
    for f in range(int(10.3*24),int(T*24)): fam5(f/24)
    print('кадров',len(next(iter(Q.values()))),flush=True)
    for k,v in Q.items(): v=np.array(v); sp=np.diff(v,axis=0)*24; ac=np.abs(np.diff(sp,axis=0)).reshape(-1,2,3); print(k,'скорость локоть/кисть см/с',np.round(np.linalg.norm(sp.reshape(-1,2,3),axis=2).max(0)).tolist(),'рывок за кадр',np.round(np.linalg.norm(ac,axis=2).max(0),1).tolist())
def clayit(): n.clay(); n.clights()
def main():
    M=sys.argv; [stepper(k,h) for k,h in (('mom',1.0),('son',.72),('dad',1.07))]
    if M[1]=='check':
        for k in P:
            p=np.array([P[k](i/FPS) for i in range(int(T*FPS)+1)]); v=np.abs(np.diff(p,axis=0))*FPS; st=sum(1 for i in range(1,len(FT[k])) for j in(0,1) if FT[k][i][1][j]>0 and FT[k][i-1][1][j]==0); print(k,'скорость см/с',round(np.hypot(v[:,0],v[:,1]).max()),'поворот °/с',round(v[:,2].max()),'шагов',st)
        c=np.array([CAM(i/FPS) for i in range(int(T*FPS)+1)]); print('камера см/с',np.round(np.linalg.norm(np.diff(c[:,:3],axis=0),axis=1)[::24]*FPS).tolist()); return
    n.build(); 
    if M[1]=='jerk': jerk(); return
    st=M[1]=='still'; w,spp=int(M[4 if st else 3]),int(M[5 if st else 4]); n.scene.cfg(l.sc,w,spp); y=l.sc.cycles; y.max_bounces=4; y.diffuse_bounces=2; y.glossy_bounces=2; y.transmission_bounces=2; R=l.sc.render; R.use_motion_blur=False; R.use_persistent_data=False; cl=os.environ.get('CLAY')
    if st: J=[(float(x),os.path.abspath(f"{M[3]}_{float(x):05.2f}.png")) for x in M[2].split(',')]
    else: os.makedirs(M[2],exist_ok=True); sp=int(M[7]) if len(M)>7 else 1; J=[(f/FPS,os.path.abspath(f'{M[2]}/f{f:04d}.png')) for f in range(int(round(T0*FPS)),int(T1*FPS),sp)][int(M[6])::int(M[5])]
    for t,o in J:
        if not st and os.path.exists(o): continue
        scene5(t); R.filepath=o; cl and clayit(); n.bpy.ops.render.render(write_still=True)
if __name__=='__main__': main()
