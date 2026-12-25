"""Сцены с людьми для замены фигур на живых людей: 24 к/с, движение камеры и тела. python3 nyp.py still p1:F[,..] ПРЕФ W SPP | anim p1 DIR W SPP [A B]"""
import sys,os,math,numpy as np
import ny, nyliq as Q, nyf_look as K, live as l, scene, bpy
from mathutils import Vector, Matrix
V,lerp,ez,un=ny.V,ny.lerp,ny.ez,ny.un
LEN={'p1':97,'p2':97,'p3':97,'p4':97}
def base(f):
    ny.clear(); bpy.context.scene.view_settings.exposure=.5; l.show('mixer'); l.em('m_disp',1.5); l.em('m_glow',2.0); l.O['piv_knob'].rotation_euler[1]=math.radians(80); ny.snow(f/2)
CH=V(-22.6,-.8,28.9); DH=un(V(.76,.65,0))
def jugM(f):
    t=f/24; k=ez((t-.25)/1.0); up=ez((t-3.1)/.7); br=.35*math.sin(t*1.9); tilt=math.radians(lerp(lerp(5,48,ez((t-.55)/.9))+17*ez((t-1.4)/1.8),10,up))
    tgt=CH-DH*5.1+V(0,0,8.6+br)+(1-k)*V(-14,-15,-6)+up*V(-6,-7,4); R=Matrix.Rotation(math.atan2(DH[1],DH[0]),4,'Z')@Matrix.Rotation(tilt,4,'Y'); return Matrix.Translation(Vector(tgt)-(R@Vector(Q.LIP)))@R
FLOW=[]
def flow():
    """уровень и моменты начала и конца струи из объёма, кадр за кадром"""
    fill=.74; ton=toff=None
    for f in range(LEN['p1']):
        t=f/24; M=jugM(f); lz=(M@Vector(Q.LIP))[2]; lev=Q.fill_level(M,fill)
        if lev>lz+.22:
            ton=t if ton is None else ton; fill=max(Q.frac(M,lz+.22),fill-.0085); lev=min(Q.fill_level(M,fill),lz+.45); toff=None
        elif ton is not None and toff is None: toff=t
        FLOW.append((lev,ton,99 if toff is None else toff))
def p1(f):
    n=LEN['p1']; t=f/24; base(f); ny.kl(1.8,1.9); l.S('rimL',(-120,95,100),(0,-10,20),70000,(1,.72,.45),60,90,120); K.look(); ny.vis(True,'woman','jug'); ny.show_digit(10)
    c=f/n; at=lerp(V(-27,-20,25),V(-27,-20,26),c); a=math.radians(lerp(-74,-78,c)); r=lerp(268,243,c); cam=at+V(r*math.cos(a),r*math.sin(a),lerp(32,29,c)); l.cam(0,tuple(cam),tuple(at),50,(-26,-18,34),2.8,0)
    p=ny.SET['wpiv']; hd=ny.SET['head_w']; k=ez((t-.25)/1.0); up=ez((t-3.1)/.7); br=math.sin(t*1.9)
    p.location=(lerp(-54,-49,ez(t/1.1)),lerp(-62,-54,ez(t/1.1)),-90); p.rotation_euler=(math.radians(2+6*k-4.5*up+.4*br),math.radians(1.6*math.sin(t*1.1)),-.50+.12*k-.05*up)
    hd.rotation_euler=(math.radians(-14*k+10*up),math.radians(-5*k+7*up),-.20*k+.42*up); bpy.context.view_layer.update()
    M=jugM(f); J=ny.SET['jug']; J.matrix_world=M; bpy.context.view_layer.update(); lev,ton,toff=FLOW[f]; Q.milk(M,lev,t,0); lip=np.array(M@Vector(Q.LIP))
    hit=Q.stream(np.array(jugM(f)@Vector(Q.LIP)),DH,t,ton,toff,CH[2]) if ton is not None else None
    if hit is not None:   # молоко растекается по жёлобу к чаше
        g=un(V(-10.7,0,0)-V(*hit[:2],0)); w=.12*math.sin(t*39); ny.dyn(ny.blob('pool',[(hit,hit+g*(2.6+w)-V(0,0,.55),1.25,.75,V(0,0,1),.28),(hit+V(0,0,.12),hit+V(0,0,.1),.8+.6*abs(w),.7,V(0,0,1),.45)],ny.MT['milk'],.13,.5))
    sh=[ny.world(p,q) for q in ny.SET['wsh']]; c0=np.array(J.matrix_world@Vector((0,0,5.5)))
    R_=np.array(M)[:3,:3]; O_=np.array(M)[:3,3]; ex,ey,ez_=R_[:,0],R_[:,1],R_[:,2]; hs=.80
    def grip(sg,zh,back,fw,sl,pole):   # ладонь прижата к стеклу, пальцы огибают молочник
        out=un(sg*ey-ex*back); d=un(ex*fw+ez_*(1-fw)); d=un(d-out*(d@out)); W=O_+ez_*zh+out*6.55-d*4.4*hs; ny.MIR=-1 if sg<0 else 1; print('рука',round(float(np.linalg.norm(W-sl)),1)) if f%8==0 else None; W=W; ny.arm(sl,W,pole,d,-out,.36,ny.MT['silk'],ny.MT['skin'],33,30,hs/.80*.97); ny.MIR=1
    grip(-1,3.0,.95,.40,sh[1],V(.55,-.25,-1)); grip(1,3.4,.45,.40,sh[0],V(-.9,.1,-.8))
import nyp2; from nyp2 import p2,p3,p4
def clay():
    """серый макет: задаёт только кадр и движение, материалы и снег в ИИ не попадают"""
    m=bpy.data.materials.get('clay')
    if not m:
        m=bpy.data.materials.new('clay'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(.32,.32,.32,1); b.inputs['Roughness'].default_value=.9
    hid=set(q.name for k,q in ny.MT.items() if k in('snow','ntree','tsnow','bulb','spark','flame'))
    for o in bpy.data.objects:
        if o.type not in('MESH','CURVE') or not o.material_slots: continue
        ns=[s.material.name if s.material else '' for s in o.material_slots]
        if any(n in hid for n in ns) or o.name.startswith(('needle','garl','night')): o.hide_render=True; continue
        for s in o.material_slots:
            if s.material and not s.material.name.startswith('m_') and s.material!=m: SEEN.add(s.material.name); s.link='OBJECT'; s.material=m
SEEN=set()
def deep():
    """полночь: мрамор до нижнего края кадра"""
    for o in ny.RM:
        if o.name.split('.')[0] in('top','island') and o.type=='MESH':
            for v in o.data.vertices:
                if v.co.y<-50: v.co.y-=75
def shallow():
    """столешница мельче: до комбайна можно дотянуться рукой"""
    for o in ny.RM:
        if o.name.split('.')[0] in('top','island') and o.type=='MESH':
            for v in o.data.vertices:
                if v.co.y<-50: v.co.y+=25
def setup(s):
    if s=='p4': deep()
    elif s!='p2': shallow()
    Q.build(); flow() if s=='p1' else nyp2.prep(s)
def main():
    A=sys.argv; ny.build(); SC=A[2].split(':')[0]; setup(SC);  R=l.sc.render
    if A[1]=='still': J=[(*q.split(':'),os.path.abspath(f'{A[3]}_{q.replace(":","_")}.png')) for q in A[2].split(',')]; w,spp=int(A[4]),int(A[5])
    else: os.makedirs(A[3],exist_ok=True); w,spp=int(A[4]),int(A[5]); a,b=(int(A[6]),int(A[7])) if len(A)>7 else (0,LEN[A[2]]); J=[(A[2],f,os.path.abspath(f'{A[3]}/f{f:04d}.png')) for f in range(a,b,int(os.environ.get("STEP","1")))]
    scene.cfg(l.sc,w,spp); y=l.sc.cycles; y.max_bounces=6; y.diffuse_bounces=2; y.transmission_bounces=5; R.use_motion_blur=False; R.use_persistent_data=False
    for s,f,o in J:
        if A[1]=='anim' and os.path.exists(o): continue
        globals()[s](int(f)); R.filepath=o
        if os.environ.get('CLAY'): clay()
        if os.environ.get('CROP'): c=[float(q) for q in os.environ['CROP'].split(',')]; R.use_border=R.use_crop_to_border=True; R.border_min_x,R.border_max_x,R.border_min_y,R.border_max_y=c
        bpy.ops.render.render(write_still=True)
main()
print('SEEN',sorted(SEEN))
