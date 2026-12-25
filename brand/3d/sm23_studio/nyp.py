"""Сцены с людьми для замены фигур на живых людей: 24 к/с, движение камеры и тела. python3 nyp.py still p1:F[,..] ПРЕФ W SPP | anim p1 DIR W SPP [A B]"""
import sys,os,math,numpy as np
import ny, nyf_look as K, live as l, scene, bpy
from mathutils import Vector, Matrix
V,lerp,ez,un=ny.V,ny.lerp,ny.ez,ny.un
LEN={'p1':102}
def base(f):
    ny.clear(); bpy.context.scene.view_settings.exposure=.5; l.show('mixer'); l.em('m_disp',1.5); l.em('m_glow',2.0); l.O['piv_knob'].rotation_euler[1]=math.radians(80); ny.snow(f/2)
def p1(f):
    n=LEN['p1']; t=f/24; base(f); ny.kl(1.8,1.9); l.S('rimL',(-120,95,100),(0,-10,20),70000,(1,.72,.45),60,90,120); K.look(); ny.vis(True,'woman','jug'); ny.show_digit(10)
    c=ez(f/(n*.92)); at=V(lerp(-11,-38,ez(f/(n*.75))),lerp(-14,-20,c),lerp(33,25,c)); a=math.radians(lerp(-64,-83,c)); r=lerp(132,246,c); cam=at+V(r*math.cos(a),r*math.sin(a),lerp(13,40,c)); l.cam(0,tuple(cam),tuple(at),lerp(46,40,c),(-14,-14,30),lerp(3.6,3.4,c),0)
    p=ny.SET['wpiv']; hd=ny.SET['head_w']; k=ez((t-.25)/1.0); up=ez((t-3.1)/.7); br=math.sin(t*1.9)
    p.location=(lerp(-60,-57,ez(t/1.2)),lerp(-88,-82,ez(t/1.2)),-90); p.rotation_euler=(math.radians(1+5*k-4*up+.4*br),math.radians(1.6*math.sin(t*1.1)),-.50+.12*k-.05*up)
    hd.rotation_euler=(math.radians(-14*k+10*up),math.radians(-5*k+7*up),-.20*k+.42*up); bpy.context.view_layer.update()
    J=ny.SET['jug']; jc=V(lerp(-40,-31,k),lerp(-37,-24,k),lerp(32,41,k)+.5*br)+up*V(-5,-7,3); tilt=math.radians(lerp(lerp(4,74,ez((t-.6)/.9)),12,up)); ax=un(V(.35,1,0)); M=Matrix.Translation(Vector(jc))@Matrix.Rotation(tilt,4,Vector(ax))@Matrix.Translation(Vector((0,0,-7))); J.matrix_world=M; bpy.context.view_layer.update(); lip=np.array(M@Vector((4.6,0,14.5)))
    g=ez((t-1.25)/.35); off=ez((t-3.05)/.3)
    if g>0 and off<1:
        end=V(-17.5,-7,31.5); q=[lerp(lip,end,1)*0+lip+(end-lip)*u*V(1,1,0)+V(0,0,1)*((end-lip)[2]*u**2) for u in np.linspace(off,g,14)]; ny.dyn(ny.model.tube('stream',[tuple(x) for x in q],.62,ny.MT['cream']))
    sh=[ny.world(p,q) for q in ny.SET['wsh']]; c0=np.array(J.matrix_world@Vector((0,0,6)))
    ny.arm(sh[1],c0+V(1,-10,-3),V(.6,-.3,-1),V(-.1,1,.25),V(-.3,0,1),.75,ny.MT['silk'],ny.MT['skin'],31,29); ny.arm(sh[0],c0+V(-10,-5,5),V(-1,-.2,-.8),V(1,.5,.1),V(0,.3,-1),.75,ny.MT['silk'],ny.MT['skin'],31,29)
def main():
    A=sys.argv; ny.build(); R=l.sc.render
    if A[1]=='still': J=[(*q.split(':'),os.path.abspath(f'{A[3]}_{q.replace(":","_")}.png')) for q in A[2].split(',')]; w,spp=int(A[4]),int(A[5])
    else: os.makedirs(A[3],exist_ok=True); w,spp=int(A[4]),int(A[5]); a,b=(int(A[6]),int(A[7])) if len(A)>7 else (0,LEN[A[2]]); J=[(A[2],f,os.path.abspath(f'{A[3]}/f{f:04d}.png')) for f in range(a,b)]
    scene.cfg(l.sc,w,spp); y=l.sc.cycles; y.max_bounces=6; y.diffuse_bounces=2; y.transmission_bounces=5; R.use_motion_blur=False; R.use_persistent_data=False
    for s,f,o in J:
        if A[1]=='anim' and os.path.exists(o): continue
        globals()[s](int(f)); R.filepath=o; bpy.ops.render.render(write_still=True)
main()
