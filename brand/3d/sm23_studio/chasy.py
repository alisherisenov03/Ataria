"""Настенные часы 12:00 под стиль каждой комнаты (прозрачный фон, радиус обода = 460 из 1000). python3 chasy.py СТИЛЬ OUT.png [W SPP]; стили: grafit emal krem mult voilok"""
import bpy,sys,math,random,os
st,out=sys.argv[1:3]; W=int(sys.argv[3]) if len(sys.argv)>3 else 900; SPP=int(sys.argv[4]) if len(sys.argv)>4 else 90
FONT=os.environ.get('FONT'); bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; D=bpy.data
sR=lambda h:[(lambda c:c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4)(int(h[i:i+2],16)/255) for i in(0,2,4)]
def mat(h,r=.5,m=0,bump=0,sc_=80,coat=0,wood=None):
    a=D.materials.new('m'); a.use_nodes=True; n=a.node_tree; b=n.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*sR(h),1); b.inputs['Roughness'].default_value=r; b.inputs['Metallic'].default_value=m; b.inputs['Coat Weight'].default_value=coat
    if bump or wood:
        x=n.nodes.new('ShaderNodeTexNoise'); x.inputs['Scale'].default_value=sc_; x.inputs['Detail'].default_value=6; co=n.nodes.new('ShaderNodeTexCoord'); mp=n.nodes.new('ShaderNodeMapping'); n.links.new(co.outputs['Object'],mp.inputs[0]); n.links.new(mp.outputs[0],x.inputs['Vector'])
        if wood: mp.inputs['Scale'].default_value=(1,9,1); cr=n.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color=(*sR(wood),1); cr.color_ramp.elements[1].color=(*sR(h),1); cr.color_ramp.elements[0].position=.35; cr.color_ramp.elements[1].position=.65; n.links.new(x.outputs[0],cr.inputs[0]); n.links.new(cr.outputs[0],b.inputs['Base Color'])
        if bump: k=n.nodes.new('ShaderNodeBump'); k.inputs['Strength'].default_value=bump; k.inputs['Distance'].default_value=.02; n.links.new(x.outputs[0],k.inputs['Height']); n.links.new(k.outputs[0],b.inputs['Normal'])
    return a
def lathe(pr,m,N=192):
    v=[];f=[];P=len(pr)
    for i in range(N):
        a=2*math.pi*i/N; v+=[(r*math.cos(a),r*math.sin(a),z) for r,z in pr]
    for i in range(N):
        for j in range(P-1): a,b=i*P+j,((i+1)%N)*P+j; f.append((a,b,b+1,a+1))
    me=D.meshes.new('l'); me.from_pydata(v,[],f); me.polygons.foreach_set('use_smooth',[True]*len(f)); o=D.objects.new('l',me); me.materials.append(m); sc.collection.objects.link(o); return o
def bar(r0,r1,w0,w1,a,z,h,m,bev=.004):
    d=[(-w0/2,r0),(w0/2,r0),(w1/2,r1),(-w1/2,r1)]; v=[(x,y,z) for x,y in d]+[(x,y,z+h) for x,y in d]; me=D.meshes.new('b'); me.from_pydata(v,[],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]); o=D.objects.new('b',me); me.materials.append(m); o.rotation_euler[2]=-a; sc.collection.objects.link(o)
    q=o.modifiers.new('b','BEVEL'); q.width=bev; q.segments=4; return o
def num(R,s,m,z,ex=.003,off=0,only=None):
    for i in range(1,13):
        if only and i not in only: continue
        a=2*math.pi*i/12; c=D.curves.new('t','FONT'); c.body=str(i); c.size=s; c.align_x='CENTER'; c.align_y='CENTER'; c.extrude=ex; c.offset=off; c.bevel_depth=ex*.6
        if FONT: c.font=D.fonts.load(FONT)
        o=D.objects.new('t',c); c.materials.append(m); o.location=(R*math.sin(a),R*math.cos(a),z); sc.collection.objects.link(o)
arc=lambda c0,c1,r,a0,a1,n=14:[(c0+r*math.cos(math.radians(a0+(a1-a0)*k/n)),c1+r*math.sin(math.radians(a0+(a1-a0)*k/n))) for k in range(n+1)]
def fuzz(n,rmin,rmax,z,h,seed,L=.05,th=.0011,up=.012,tone=.12):
    """настоящие волокна шерсти: короткие кривые, лежащие на поверхности"""
    random.seed(seed); c=D.curves.new('w','CURVE'); c.dimensions='3D'; c.bevel_depth=th; c.bevel_resolution=1; c.resolution_u=2
    for _ in range(n):
        r=math.sqrt(random.uniform(rmin**2,rmax**2)); a=random.uniform(0,2*math.pi); x,y=r*math.cos(a),r*math.sin(a); zz=z(r) if callable(z) else z; d=random.uniform(0,2*math.pi); s=c.splines.new('POLY'); s.points.add(4); l=random.uniform(.4,1.2)*L; cu=random.uniform(-2.2,2.2); e=random.uniform(.1,1)*up
        for k in range(5): u=k/4; s.points[k].co=(x,y,zz+e*math.sin(math.pi*u),1); x+=math.cos(d+cu*u)*l/4; y+=math.sin(d+cu*u)*l/4
    c.materials.append(mat(h,.95)); o=D.objects.new('w',c); sc.collection.objects.link(o)
if st in('grafit','krem','emal'):
    rim,face,ink={'grafit':(mat('2b2d30',.38,.55,coat=.3),mat('d9d6cf',.6),mat('1c1d1f',.5)),'krem':(mat('26282a',.42,.2,coat=.2),mat('e6dcc6',.65),mat('20201f',.5)),'emal':(mat('8a5a34',.45,wood='5f3a1f',sc_=5,coat=.35),mat('ece4d2',.55),mat('2a2623',.5))}[st]
    t=.062 if st!='emal' else .085
    lathe([(0,.0),(1-t,.0)],face); lathe([(1-t-.012,.0),(1-t-.004,.05)]+arc(1-t/2,.062,t/2,180,0)+[(1,0)],rim)
    if st=='emal': lathe([(1-t-.022,.001),(1-t-.018,.03),(1-t-.008,.036),(1-t-.002,.03)],mat('b08d57',.3,1))
    for i in range(60):
        a=2*math.pi*i/60; b=i%5==0; bar(.835 if b else .865,.895,.018 if b else .006,.018 if b else .006,a,.001,.003,ink,.0008)
    num(.72,.155 if st!='emal' else .175,ink,.002)
    bar(-.12,.42,.040,.030,0,.02,.008,ink); bar(-.14,.60,.026,.017,0,.032,.008,ink); lathe([(0,.055),(.028,.055),(.034,.048),(.034,.01)],ink)
elif st=='mult':
    rim=mat('a8622c',.4,wood='7c421b',sc_=3,coat=.5); go=mat('f0b84a',.28,.9); face=mat('fff1d2',.5); ink=mat('4a2616',.4,coat=.5)
    lathe([(0,.0),(.84,.0)],face); lathe([(.80,.0),(.81,.06)]+arc(.90,.09,.10,175,-10)+[(1,0)],rim); lathe([(.775,.0)]+arc(.80,.03,.026,190,0)+[(.83,0)],go)
    num(.60,.235,ink,.004,.004); [lathe([(0,.02),(.012,.02),(.017,.012),(.018,0)],go).__setattr__('location',(.735*math.sin(a),.735*math.cos(a),0)) for a in [2*math.pi*i/12 for i in range(12)]]
    bar(-.10,.33,.085,.055,0,.03,.03,ink,.014); bar(-.12,.47,.06,.035,0,.065,.03,mat('c0392b',.35,coat=.6),.012); lathe([(0,.14),(.03,.135),(.055,.12),(.065,.095),(.065,.03)],go)
else:
    rz=lambda r:.02+.12*math.sqrt(max(0,1-((r-.90)/.10)**2)); br='8c2428'
    lathe([(0,.0),(.84,.0)],mat('efe6d2',.95,bump=.6)); lathe([(.80,0)]+[(.80+.20*k/20,rz(.80+.20*k/20)) for k in range(21)],mat(br,.95,bump=.6))
    fuzz(9000,0,.80,.004,'f4ecda',1); fuzz(5000,0,.80,.006,'e2d6bd',2); fuzz(16000,.805,.985,rz,'b8383a',3,.035); fuzz(8000,.805,.98,rz,'8c2226',4,.035)
    k=mat('7a1f22',.9,bump=.5); y=mat('3a2a22',.9,bump=.5)
    def yarn(p,m,r=.016):
        c=D.curves.new('y','CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=4; s=c.splines.new('POLY'); s.points.add(len(p)-1)
        for i,q in enumerate(p): s.points[i].co=(*q,1)
        c.use_fill_caps=True; c.materials.append(m); o=D.objects.new('y',c); sc.collection.objects.link(o)
    for i in range(12):
        a=2*math.pi*i/12+random.uniform(-.02,.02); b=i%3==0; yarn([(r*math.sin(a)+random.uniform(-.004,.004),r*math.cos(a),.02+.014*math.sin(math.pi*(r-.62)/.14)) for r in ([.62,.66,.70,.74] if b else [.68,.71,.735])],k if b else y,.018 if b else .013)
    for l,m,z,r in((.36,y,.05,.028),(.55,k,.09,.021)):
        for q in (0,1): yarn([(.010*math.sin(j*.9+q*math.pi)*1.4,-.08+(l+.08)*j/40,z+.010*math.cos(j*.9+q*math.pi)) for j in range(41)],m,r*.72)
    lathe([(0,.16),(.03,.157),(.055,.14),(.065,.11),(.055,.03)],mat('d8a13c',.35,.1,coat=.4))
def area(p,e,s,c):
    l=D.lights.new('a','AREA'); l.energy=e; l.size=s; l.color=c; o=D.objects.new('a',l); o.location=p; sc.collection.objects.link(o); import mathutils; o.rotation_euler=(-mathutils.Vector(p)).to_track_quat('-Z','Y').to_euler()
K={'grafit':(((-2.4,2.2,2.6),70,1.6,(.80,.88,1)),((2.5,-2.2,2.0),34,1.0,(1,.74,.48))),'krem':(((-2.2,2.4,2.6),85,1.6,(1,.86,.68)),((-3,-1,1.6),20,1.2,(.7,.82,1))),'emal':(((2.6,.6,2.2),95,.8,(1,.88,.72)),((-2,2,3),18,2,(.8,.87,1))),'mult':(((-2.0,-2.4,2.6),80,1.6,(1,.74,.48)),((2,2.6,2.4),50,1.4,(1,.86,.66))),'voilok':(((-2.2,2.2,2.4),95,1.2,(1,.88,.72)),((2.6,-1.5,2),30,1.2,(.72,.82,1)))}[st]
for q in K: area(*q)
w=D.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.5,.52,.56,1); w.node_tree.nodes['Background'].inputs[1].default_value=.28
c=D.cameras.new('c'); c.type='ORTHO'; c.ortho_scale=1/.46; o=D.objects.new('c',c); o.location=(0,0,6); sc.collection.objects.link(o); sc.camera=o
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=SPP; sc.cycles.use_denoising=st!='voilok'; sc.render.film_transparent=True; sc.render.resolution_x=sc.render.resolution_y=W; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.render.image_settings.color_mode='RGBA'; sc.render.filepath=os.path.abspath(out); bpy.ops.render.render(write_still=True)
