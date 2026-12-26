"""«Последние 10 секунд», версия 3: ОДИН ДУБЛЬ. a: 00:10-00:03 (8 с), b: полночь (6 с). Камера идёт одной плавной кривой.
CLAY=1 python3 nyone.py still a:0,a:3 ПРЕФ W SPP | anim DIR W SPP N K"""
import sys,os,math,numpy as np
import nyfam as n
from nyfam import V,un,ez,lerp,F,ST,FL,TZ,base,kn,table,candles,fw,tumhome,cake,l
from scipy.interpolate import PchipInterpolator as PC
q=math.sin; T=dict(a=8.0,b=float(os.environ.get("TB","6"))); CK=(60,0,0)
def path(t,K,mm):
    ts=[k[0] for k in K]; f=lambda j:tuple(float(PC(ts,[k[j][i] for k in K])(t)) for i in range(3)); a=f(2); l.cam(0,f(1),a,mm,a,3.2,0)
def S(t,a,b): return ez((t-a)/(b-a))
def a(t):
    base(max(3,10-int(t+1e-6)),.5); tumhome(); m,s,d,g,j=[F[k] for k in('mom','son','dad','dau','aje')]
    lift=S(t,4.5,5.1); go=S(t,4.9,7.2); put=S(t,7.1,7.7); tch=S(t,3.35,3.75)*(1-S(t,4.3,4.6)); lg=S(t,3.7,4.0)
    # мама: ягода на торт -> нос -> поднимает торт -> несёт -> ставит на стол
    mx=lerp(46,128,go); my=lerp(48,40,go); w=S(t,4.9,5.3)*(1-S(t,6.9,7.3)); b=abs(q(t*5.4))*w; myaw=lerp(184,268,S(t,4.6,5.2))
    see=S(t,2.2,2.7); lk=lerp(lerp(V(*CK)+V(0,0,20),s_nose(t),see),V(175,0,25),S(t,4.5,5.0)); m.set(mx,my,FL+2.2*b,myaw,12*(1-lift)+4,1.8*q(t*5.4)*w,look=lk,roll=6*tch)
    # сын: считает у экрана -> крадёт крем -> смеётся -> бежит рядом к столу
    r=S(t,4.7,6.4); c0=S(t,1.45,2.35); run=max(S(t,4.7,5.0)*(1-S(t,6.1,6.4)),S(t,1.4,1.6)*(1-S(t,2.2,2.4))); sx=lerp(lerp(49,BX,c0),108,r); sy=lerp(lerp(-60,BY,c0),-46,r); hop=2.6*abs(q(t*10))*run+2.4*abs(q(t*12))*lg*(1-S(t,4.4,4.6)); yaw=lerp(lerp(32,98,c0),-80,S(t,4.6,5.0)); yaw=lerp(yaw,-50,S(t,7.0,7.5))
    lk=lerp(lerp(V(13.4,-10,27),V(*CK)+V(0,0,14),S(t,1.8,2.2)),V(46,46,66),S(t,2.9,3.3)); lk=lerp(lk,V(180,0,35),S(t,4.8,5.2)); s.set(sx,sy,FL+hop,yaw,5+6*S(t,2.0,2.5)*(1-S(t,4.5,4.8)),0,look=lk,roll=5*q(t*6)*lg*(1-run),mx=1.3)
    eat=S(t,2.7,3.1); nose=s.face(0,12.6,157.4)
    if t<4.7:
        rim=V(*CK)+V(13,-6,17); p=lerp(s.w(11,28,122),rim,S(t,2.0,2.45)); p=lerp(p,s.face(0,12.2,152.5),eat); p=lerp(p,s.w(14,24,100),S(t,3.8,4.2)) if t>3.8 else p
        s.arm(1,p,un(lerp(V(-.9,.1,-.3),V(-.7,.0,.7),eat)),un(lerp(V(0,0,-1),V(-.7,0,-.7),eat)),(.12,1.1,1.2,1.25),'wrap',tip=True,pole=V(.3,-.5,-1)); s.arm(0,(27,-36,2.2),V(-.3,.9,0),V(0,0,-1)) if t<1.4 else s.rest(0)
        if 2.4<t<3.1: n.ny.dyn(n.ny.ball('dab2',[p],1.0,n.C['white']))
    else: k=14*q(t*10)*run; s.rest(0,k); s.rest(1,-k)
    if t>3.6: n.ny.dyn(n.ny.ball('dab',[s.face(0,13.0,157.8)],1.1,n.C['white']))
    if t<4.5:
        ber=lerp(V(*CK)+V(-14,16,36),V(*CK)+V(-3,-1,23),S(t,.6,1.6)); ber=lerp(ber,V(*CK)+V(-12,16,34),S(t,1.8,2.4)); c=lerp(ber,nose+V(-1.6,.8,1.0),tch); m.arm(1,c,un(lerp(V(.4,-.7,-.7),V(.8,-.55,-.1),tch)),un(V(-.1,.2,-1)),(.12,1.0,1.1,1.2),'wrap',tip=True); m.arm(0,(74,16,2),V(-.1,-.95,-.1),V(0,0,-1),(.2,.2,.25,.3)); cake(*CK,ice=True,ber=1)
    elif t<7.2: c=m.w(0,34,lerp(100,116,lift)); c=lerp(V(*CK),c,lift); hands(m,c)
    else: c=lerp(m.w(0,34,116),V(172,-12,TZ),put); hands(m,c)
    # стол: ждут, оборачиваются, зовут
    see=S(t,4.6,5.4); ey=lerp(V(178,0,8),V(mx+10,my-20,40),see); table(t,ey,dad=False,stand=S(t,5.6,6.6)); d.set(176,57,FL,180-22*see,6-3*see,1.5*q(t*1.6),look=ey); y=.5+.5*q(t*8); be=S(t,5.0,5.4)*(1-S(t,6.8,7.2)); d.rest(1)
    d.arm(0,lerp(d.w(-21,14,96),d.w(-27,26,132+7*y),be),un(lerp(V(0,-.3,-1),V(-.3+.6*y,-.3,.9),be)),un(V(1,-.2,.1)),(.2+.4*y,)*4) if be>.02 else d.rest(0)
    w=S(t,5.2,5.6); g.lap(0); clap(g,t) if w>.5 else g.lap(1); [j.arm(i,j.w((-1)**(i+1)*(13+8*w),32,99+16*w),j.dirw((-1)**(i+1)*-.2,1,.3*w),V(0,0,-1),(.2,)*4) for i in(0,1)]
    candles((1,1,1),t*12)
    path(t,[(0,(17,-122,37),(27,-14,28)),(1.4,(24,-134,39),(31,-12,29)),(3.3,(60,-190,46),(63,0,37)),(4.6,(65,-198,47),(68,0,37)),(6.8,(118,-226,45),(136,0,32)),(8,(140,-206,42),(160,4,30))],33)
BX,BY=105,-8
def s_nose(t): return V(BX-12,BY,28)
def hands(m,c):
    ice=cake(*c,ice=True,ber=1); u,sd=m.dirw(0,1,0),m.dirw(1,0,0)
    for i,z in((1,1),(0,-1)): m.arm(i,c+sd*13.5*z-u*7+V(0,0,1.5),un(u-sd*.45*z),un(V(0,0,1)-sd*.4*z),(.5,.5,.55,.6))
def clap(g,t): k=3+5*abs(q(t*9)); [g.arm(i,g.w((-1)**(i+1)*k,26,128),g.dirw((-1)**(i+1)*-.2,.5,1),g.dirw((-1)**(i+1)*-1,0,0),(.05,)*4) for i in(0,1)]
def b(t):
    base(0,.5); tumhome(); up=1-S(t,1.6,2.6); m,s,d,g,j=[F[k] for k in('mom','son','dad','dau','aje')]; win=V(150,150,105); cam=V(-20,-120,38)
    lk=lambda p,a0,b0:lerp(win,V(*p),S(t,a0,b0)); J=2.6*abs(q(t*9))*up
    m.set(134,30,FL,-150+25*S(t,.9,1.6),4,0,look=lk((112,-14,34),.8,1.3),roll=6*q(t*1.4)); d.set(172,52,FL,165,5,1.4*q(t*1.7),look=lk((136,28,66),1.0,1.6)); j.set(238,14,FL+3,128,5,0,look=lk((206,30,30),1.1,1.7)); g.set(208,34,FL+26+J,175,4,2*q(t*3),look=lk((172,50,60),1.2,1.8),roll=5*q(t*2)); s.set(110,-10,FL+J*1.4,lerp(-20,20,S(t,2.6,3.4)),3,2*q(t*3),look=lerp(lk((134,28,66),.7,1.2),V(12,-10,30),S(t,2.8,3.4)),mx=1.4)
    h=S(t,.8,1.6); m.arm(0,lerp(m.w(-18,18,120),s.w(8,-8,134),h),V(-.3,-.9,-.3),V(-.3,.3,-1),(.2,)*4); m.arm(1,lerp(m.w(18,18,125),d.w(15,10,112),h),V(.8,.3,0),V(0,1,0),(.2,)*4); d.arm(1,lerp(d.w(20,14,110),m.w(13,-12,128),h),V(-.9,-.3,0),V(0,-1,-.2),(.2,)*4); d.arm(0,lerp(d.w(-20,14,110),g.w(-10,-6,130),h),V(.9,-.3,0),V(0,-1,-.2),(.2,)*4)
    clap(g,t) if t<1.6 else (g.lap(0),g.lap(1)); clap(j,t) if t<1.4 else (j.lap(0),j.lap(1)); a=1-S(t,1.4,2.0); [s.arm(i,lerp(s.w((-1)**(i+1)*20,8,90),s.w((-1)**(i+1)*20,10,176),a),un(lerp(V(0,.1,-1),V(0,.1,1),a)) if abs(a-.5)>.05 else V(0,1,0),V(0,-1,0),(.2,)*4) for i in(0,1)]
    cake(172,-12,TZ,ice=True,ber=1); candles((1,1,1),t*12); fw(t,-.12); ST['kn'].data.energy=80000+80000*(.6+.4*q(t*9)); ST['kn'].data.color=(.9,.66,.45)
    path(t,[(0,(150,-196,38),(164,10,38)),(1.6,(140,-200,38),(158,8,38)),(4.8,(-6,-254,39),(86,0,37)),(6,(-20,-264,39),(80,0,37))],26.5)
def main():
    M=sys.argv; n.build(); st=M[1]=='still'; w,spp=int(M[4 if st else 3]),int(M[5 if st else 4]); n.scene.cfg(l.sc,w,spp); y=l.sc.cycles; y.max_bounces=5; y.diffuse_bounces=2; y.glossy_bounces=3; y.transmission_bounces=3; R=l.sc.render; R.use_motion_blur=False; R.use_persistent_data=False
    if st: J=[(x.split(':')[0],float(x.split(':')[1]),os.path.abspath(f"{M[3]}_{x.replace(':','_')}.png")) for x in M[2].split(',')]
    else: os.makedirs(M[2],exist_ok=True); J=[(s,f/12,os.path.abspath(f'{M[2]}/{s}{f:04d}.png')) for s in 'ab' for f in range(int(T[s]*12))][int(M[6])::int(M[5])]
    for s,t,o in J:
        if not st and os.path.exists(o): continue
        globals()[s](t); R.filepath=o; os.environ.get('CLAY') and (n.clay(),n.clights()); n.bpy.ops.render.render(write_still=True)
if __name__=='__main__': main()
