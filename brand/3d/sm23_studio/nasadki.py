"""Насадки AT-SM23 по фото brand/product/sm23/refs/10–16 и q1_contents. Каждая функция строит предмет в (0,0,0) на столе; put() ставит на место."""
import bpy, bmesh, math, numpy as np
from mathutils import Vector, Matrix
from model import P, add, lathe, fil, tube, bez, rr2
M={}
def mats():
    def brushed(name,col,rough,sc,st):   # сатиновая сталь с тонкой шлифовкой
        m,N,L,b=P(name,col,1,rough); g=N.new('ShaderNodeTexCoord'); mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=sc; n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1; n.inputs['Detail'].default_value=3; L.new(g.outputs['Object'],mp.inputs[0]); L.new(mp.outputs[0],n.inputs[0])
        r=N.new('ShaderNodeMapRange'); r.inputs[3].default_value=rough*.6; r.inputs[4].default_value=rough*1.45; L.new(n.outputs[0],r.inputs[0]); L.new(r.outputs[0],b.inputs['Roughness']); bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=st; bp.inputs['Distance'].default_value=.01; L.new(n.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],b.inputs['Normal']); return m
    M['cast']=brushed('cast',(.72,.72,.73),.24,(9,9,1.6),.05); M['brush']=brushed('brush',(.76,.76,.77),.21,(.8,.8,30),.16)
    M['pol']=P('pol',(.90,.90,.91),1,.07)[0]; M['wire']=P('wire2',(.82,.82,.83),1,.13)[0]; M['hole']=P('hole',(.002,.002,.002),0,.7)[0]; M['black']=P('blackpl',(.008,.008,.009),0,.22)[0]; M['white']=P('whitepl',(.62,.62,.60),0,.35)[0]; M['grey']=P('greypl',(.22,.23,.24),0,.4)[0]
    M['chr2']=P('chr2',(.72,.72,.735),1,.15)[0]
    M['clear']=bpy.data.materials['clear']; M['edge']=bpy.data.materials['clear_edge']
    # стекло кувшина
    m=bpy.data.materials.new('jar'); m.use_nodes=True; N,L=m.node_tree.nodes,m.node_tree.links; N.clear(); t=N.new('ShaderNodeBsdfTransparent'); t.inputs[0].default_value=(.93,.95,.95,1); g=N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.02; f=N.new('ShaderNodeLayerWeight'); f.inputs[0].default_value=.32; x=N.new('ShaderNodeMixShader'); o=N.new('ShaderNodeOutputMaterial'); L.new(f.outputs['Fresnel'],x.inputs[0]); L.new(t.outputs[0],x.inputs[1]); L.new(g.outputs[0],x.inputs[2]); L.new(x.outputs[0],o.inputs[0]); M['jar']=m
def put(fn,x,y,z=0,rz=0,**k):
    a=set(bpy.data.objects); fn(**k); e=bpy.data.objects.new(fn.__name__,None); bpy.context.scene.collection.objects.link(e)
    for o in set(bpy.data.objects)-a-{e}:
        if o.parent is None: o.parent=e
    e.location=(x,y,z); e.rotation_euler[2]=math.radians(rz); return e
def loft(name,rings,m,cap=(True,True),smooth=True,closed=True):
    n=len(rings[0]); vs=[p for r in rings for p in r]; fs=[]
    for i in range(len(rings)-1):
        for j in range(n if closed else n-1): a,b=i*n+j,i*n+(j+1)%n; fs.append((a,b,b+n,a+n))
    if cap[0]: fs.append(tuple(range(n))[::-1])
    if cap[1]: fs.append(tuple(range((len(rings)-1)*n,len(rings)*n)))
    me=bpy.data.meshes.new(name); me.from_pydata(vs,[],fs); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); o=add(name,me,m,smooth); me.set_sharp_from_angle(angle=math.radians(38)); return o
def sweep(name,pts,sec,m,up=(0,1,0)):
    """протяжка сечения sec(t)->[(u,v)] вдоль кривой; v направлено по up"""
    P_=[Vector(p) for p in pts]; R=[]; up=Vector(up)
    for i,p in enumerate(P_):
        t=(P_[min(i+1,len(P_)-1)]-P_[max(i-1,0)]).normalized(); v=(up-t*up.dot(t)).normalized(); u=t.cross(v); R.append([tuple(p+u*a+v*b) for a,b in sec(i/(len(P_)-1))])
    return loft(name,R,m)
def ell(a,b,n=28,e=1.0): return [(a*math.copysign(abs(math.cos(q))**e,math.cos(q)),b*math.copysign(abs(math.sin(q))**e,math.sin(q))) for q in np.linspace(0,2*math.pi,n+1)[:-1]]
def coupling(disc=None):
    """хвостовик: втулка с пазом-байонетом, винтом и (у крюка и K-лопатки) защитным диском"""
    c=M['cast']; lathe('sleeve',fil([(1.15,0),(1.55,0),(1.55,2.2),(1.55,5.2),(1.2,6.0),(0,6.2)],.18),c,n=96); lathe('sleeve_in',[(1.15,0),(1.15,2.2),(0,2.2)],M['hole'],n=48)
    for s in (0,math.pi):
        bpy.ops.mesh.primitive_cube_add(size=1,location=(1.5*math.cos(s),1.5*math.sin(s),.75)); o=bpy.context.object; o.scale=(.2,.55,1.5); o.rotation_euler[2]=s; o.data.materials.append(M['hole'])
    lathe('screw',fil([(0,1.72),(.42,1.72),(.5,1.5)],.05),c,(0,0,4.2),'Y',32); bpy.ops.mesh.primitive_cube_add(size=1,location=(0,-1.72,4.2)); o=bpy.context.object; o.scale=(.75,.04,.11); o.rotation_euler[1]=.7; o.data.materials.append(M['hole'])
    if disc: lathe('disc',fil([(1.5,2.35),(disc,2.05),(disc+.08,2.14),(disc,2.23),(1.5,2.65)],.05),c,n=160)
def beater():
    coupling(4.6); c=M['cast']
    out=bez([(0,0,6.0),(-3.6,0,6.1),(-5.9,0,7.0),(-6.9,0,9.4),(-6.3,0,13.2),(-4.3,0,17.4),(-1.6,0,20.0),(0,0,20.5),(1.6,0,20.0),(4.3,0,17.4),(6.3,0,13.2),(6.9,0,9.4),(5.9,0,7.0),(3.6,0,6.1),(0,0,6.0)],12)
    sweep('bt_frame',out,lambda t:ell(.36,.62,24,.8),c)
    st=bez([(0,0,5.6),(.05,0,8.5),(-.7,0,11.8),(-2.3,0,14.8),(-4.75,0,16.9)],14); sweep('bt_stem',st,lambda t:ell(.52-.2*t,.6-.12*t,24,.85),c)
    for a in ([(-1.35,0,13.2),(.4,0,15.8),(2.75,0,18.6)],[(.0,0,9.6),(2.6,0,11.7),(5.95,0,13.2)]): sweep('bt_rib',bez(a,12),lambda t:ell(.27,.46,20,.85),c)
def hook():
    coupling(5.2); c=M['cast']
    lathe('hk_boss',[(0,0)]+[(1.62*math.cos(a),4.9+1.62*math.sin(a)) for a in np.linspace(0,math.pi/2,14)],c,n=72)
    p=bez([(.2,0,5.0),(2.6,0,5.5),(5.0,0,6.2),(5.75,0,7.2),(5.1,0,9.2),(3.4,0,11.8),(2.2,0,14.4),(1.9,0,17.2),(1.75,0,19.5),(1.2,0,20.5),(-.3,-.35,20.6),(-2.3,-.9,20.2),(-4.0,-1.4,19.7)],12)
    def sec(t):
        k=max(0,min(1,(t-.80)/.12)); w=1.35-.72*min(1,t/.42); return ell(max(.16,w*(1-k)*.92+.16),.95-.35*min(1,t/.4)+.55*k,28,.85)
    sweep('hk',p,sec,c)
def whisk():
    lathe('wh_hub',fil([(1.0,0),(1.35,0),(1.35,3.4),(1.75,4.2),(1.75,5.0),(1.2,5.5),(0,5.6)],.2),M['grey'],n=72); lathe('wh_in',[(1.0,0),(1.0,1.8),(0,1.8)],M['hole'],n=32); lathe('wh_ring',fil([(1.38,.9),(1.46,.9),(1.46,1.5),(1.38,1.5)],.05),M['wire'],n=64)
    for i in range(6):
        a=math.pi*i/6+.1; r=6.3-.12*(i%3); h=20.3+.22*i
        q=bez([(1.35,4.7),(3.0,6.2),(r-.3,9.3),(r,11.0),(r-1.2,14.4),(3.1,h-2.0),(1.2,h-.25),(0,h),(-1.2,h-.25),(-3.1,h-2.0),(-r+1.2,14.4),(-r,11.0),(-r+.3,9.3),(-3.0,6.2),(-1.35,4.7)],9)
        tube('wh_w',[(x*math.cos(a),x*math.sin(a),z) for x,z in [(p[0],p[1]) for p in q]],.095,M['wire'],res=5)
def drum(kind=0):
    """барабаны тёрки/шинковки"""
    H=9.6; r0,r1=4.15,5.05; rad=lambda z:r0+(r1-r0)*z/H; b=M['brush']
    lathe('dr',fil([(r0-.5,0),(r0,.05),(r0+.02,.5),(rad(H-.4),H-.4),(r1+.55,H-.25),(r1+.62,H-.1),(r1+.5,H+.02),(r1-.1,H-.1)],.12),b,n=160); lathe('dr_in',[(r0-.12,.1),(r1-.12,H-.1)],b,n=96)
    if kind<2:
        cols,rows,w,h=((12,6,.52,.36),(18,9,.33,.24))[kind]
        for i in range(cols):
            for j in range(rows):
                z=1.3+(H-2.7)*(j+(.5 if i%2 else 0))/(rows-.5); a=2*math.pi*i/cols; r=rad(z)
                me=bpy.data.meshes.new('bump'); bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=16,v_segments=10,radius=1); bm.to_mesh(me); bm.free(); o=add('bump',me,b); T=Matrix.Rotation(a,4,'Z')@Matrix.Translation((r,0,z)); o.matrix_world=T@Matrix.Diagonal((.27 if kind==0 else .2,w,h,1))
                me=bpy.data.meshes.new('bh'); bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=14,v_segments=8,radius=1); bm.to_mesh(me); bm.free(); o=add('bh',me,M['hole']); o.matrix_world=T@Matrix.Translation((.10,w*.62,0))@Matrix.Diagonal((.17,w*.52,h*.78,1))
    else:
        for i in range(5):
            a=2*math.pi*i/5+.3; R=lambda s,z,d:((rad(z)+d)*math.cos(a+s),(rad(z)+d)*math.sin(a+s),z)
            zs=np.linspace(1.4,8.2,14); me=bpy.data.meshes.new('slot'); me.from_pydata([R(0+.012*(z-1.4),z,.02) for z in zs]+[R(.12+.012*(z-1.4),z,.02) for z in zs],[],[(k,k+1,k+15,k+14) for k in range(13)]); add('slot',me,M['hole'])
            tube('blade',[R(.125+.012*(z-1.4),z,.16) for z in zs],.05,M['pol'],res=3); me=bpy.data.meshes.new('lip'); me.from_pydata([R(.125+.012*(z-1.4),z,.18) for z in zs]+[R(.36+.012*(z-1.4),z,.0) for z in zs],[],[(k,k+1,k+15,k+14) for k in range(13)]); add('lip',me,b)
def grinder():
    """мясорубка: лоток, горловина, корпус, гайка с выступами, решётка (вперёд, -Y)"""
    c=M['cast']; z0=4.3; m=M['pol']
    lathe('mg_body',fil([(0,-9.5),(2.3,-9.5),(2.3,-7.5),(2.9,-7.0),(3.1,1.6),(3.9,2.2),(3.9,2.6)],.35),c,(0,0,z0),'Y',128)
    lathe('mg_nut',fil([(3.1,2.4),(4.15,2.4),(4.25,2.6),(4.25,4.9),(4.05,5.15),(3.15,5.15),(3.1,4.7)],.14),m,(0,0,z0),'Y',160)
    for i in range(12):   # выступы гайки
        a=2*math.pi*i/12; bpy.ops.mesh.primitive_cube_add(size=1,location=(4.27*math.cos(a),-3.75,z0+4.27*math.sin(a))); o=bpy.context.object; o.scale=(.34,2.3,.75); o.rotation_euler[1]=-a; o.data.materials.append(m); q=o.modifiers.new('b','BEVEL'); q.width=.1; q.segments=3
    lathe('mg_plate',[(0,4.78),(3.2,4.78)],M['brush'],(0,0,z0),'Y',96); lathe('mg_axis',fil([(0,5.05),(.5,5.05),(.55,4.7)],.05),m,(0,0,z0),'Y',32)
    for k in range(1,6):
        for i in range(6*k):
            a=2*math.pi*i/(6*k); r=.55*k+.12
            if r<.62: continue
            bpy.ops.mesh.primitive_circle_add(vertices=20,radius=.205,fill_type='NGON',location=(r*math.cos(a),-4.795,z0+r*math.sin(a)),rotation=(math.pi/2,0,0)); bpy.context.object.data.materials.append(M['hole'])
    lathe('mg_neck',fil([(2.35,z0+1.5),(2.35,z0+4),(2.45,16.2),(2.75,16.4),(2.75,17.6),(2.6,17.8),(2.6,20.5)],.2),c,(0,-1.2,0),n=128)
    def ring(w,d,z,r,cx=2.2): return [(cx+x,-1.2+y,z) for x,y in rr2(0,0,w,d,r,8)]
    loft('mg_tray',[ring(5.4,5.4,20.3,2.6,0),ring(12,8.6,20.9,3.4,1.4),ring(18.6,11.2,21.4,3.6),ring(20.0,12.4,22.2,4.0),ring(20.6,13.0,24.2,4.2),ring(21.2,13.6,24.35,4.4),ring(21.2,13.6,24.5,4.4),ring(20.3,12.7,24.45,4.0),ring(19.6,12.0,22.4,3.8),ring(18.0,10.6,21.7,3.4),ring(4.2,4.2,21.0,2.0,0)],M['brush'],(False,False))
def disc(h=.23,n=5):
    """сменная решётка, лежит на столе"""
    lathe('gd',fil([(0,0),(3.0,0),(3.0,.55),(0,.55)],.08),M['brush'],n=96); s=2.55/n
    for k in range(1,n+1):
        for i in range(6*k):
            a=2*math.pi*i/(6*k); bpy.ops.mesh.primitive_circle_add(vertices=18,radius=h,fill_type='NGON',location=(s*k*math.cos(a),s*k*math.sin(a),.557)); bpy.context.object.data.materials.append(M['hole'])
    bpy.ops.mesh.primitive_circle_add(vertices=24,radius=.36,fill_type='NGON',location=(0,0,.558)); bpy.context.object.data.materials.append(M['hole'])
def knife():
    for i in range(4):
        a=math.pi/2*i; c,s=math.cos(a),math.sin(a); f=lambda x,y,z:(c*x-s*y,s*x+c*y,z); pr=[(0.4,-.45),(2.4,-.62),(2.55,-.3),(2.2,.15),(.4,.45)]
        loft('kn',[[f(x,y,0) for x,y in pr],[f(x,y,.42) for x,y in pr],[f(x*.985,y*.8,.5) for x,y in pr]],M['pol'])
    lathe('kn_hub',fil([(.38,0),(.85,0),(.85,.75),(.38,.75)],.08),M['pol'],n=48); bpy.ops.mesh.primitive_plane_add(size=.62,location=(0,0,.72)); bpy.context.object.data.materials.append(M['hole'])
def jar():
    """стеклянный кувшин блендера 1,5 л"""
    lathe('jr_base',fil([(0,0),(5.3,0),(5.5,.3),(5.3,2.4),(4.9,3.0),(4.9,3.9),(0,3.9)],.2),M['black'],n=160); lathe('jr_rib',fil([(5.35,.9),(5.5,.95),(5.5,1.1),(5.33,1.15)],.03),M['wire'],n=160)
    n=240; prof=[(4.2,3.9),(4.55,4.6),(4.75,6),(5.05,10),(5.35,15),(5.6,19.5),(5.75,21.2),(6.0,21.7),(6.0,22.3),(5.8,22.5)]
    for off,nm in ((0,'jr_out'),(-.42,'jr_in')):
        R=[]
        for r,z in prof:
            k=max(0,min(1,(z-5)/2))*max(0,min(1,(20.5-z)/2)); R.append([((r+off+(.17 if off==0 else .24)*k*abs(math.cos(4*q))**.35-.12*k)*math.cos(q),(r+off+(.17 if off==0 else .24)*k*abs(math.cos(4*q))**.35-.12*k)*math.sin(q),z+(.35 if off else 0)) for q in np.linspace(0,2*math.pi,n+1)[:-1]])
        loft(nm,R,M['jar'],(off!=0,False))
    tube('jr_rim',[(5.8*math.cos(a),5.8*math.sin(a),22.4) for a in np.linspace(0,2*math.pi,129)[:-1]],.2,M['edge'],True)
    hp=bez([(5.3,0,19.6),(7.0,0,20.1),(8.9,0,19.6),(9.6,0,17.6),(9.5,0,13.0),(8.9,0,9.2),(7.3,0,8.0),(4.9,0,8.3)],14); sweep('jr_handle',hp,lambda t:ell(.62,.95,24,.8),M['jar']); 
    lathe('jr_lid',fil([(0,24.6),(2.3,24.6),(2.5,24.2),(5.6,24.0),(6.35,23.7),(6.4,22.6),(5.9,22.4)],.25),M['black'],n=160); lathe('jr_cap',fil([(0,25.5),(1.9,25.5),(2.05,25.3),(2.1,24.4)],.15),M['grey'],n=96)
    lathe('jr_hub',fil([(0,5.4),(.6,5.4),(.8,4.9),(1.5,4.4),(1.6,4.2)],.1),M['pol'],n=48)
    for i in range(4):
        a=math.pi/2*i+.4; c,s=math.cos(a),math.sin(a); u=1.1 if i%2 else -.3; loft('jr_bl',[[(c*x-s*y,s*x+c*y,5.15+u*x/3+dz) for x,y in ((.3,-.4),(2.4,-.35),(2.9,.05),(2.3,.35),(.3,.4))] for dz in (0,.1)],M['pol'])
def roller(cut=False):
    """приставка для теста: два вала между хромированными боковинами"""
    c=M['chr2']; L=17.0
    def side(x,t,n='rl_side'):
        q=[(y,z) for y,z in rr2(0,3.75,7.6,7.5,1.3,8)]; k=[(y*.965,3.75+(z-3.75)*.965) for y,z in q]; loft(n,[[(x,y,z) for y,z in k],[(x+t*.12,y,z) for y,z in q],[(x+t*.88,y,z) for y,z in q],[(x+t,y,z) for y,z in k]],c)
    side(-L/2-1.5,1.5); side(L/2,1.5)
    for s in (-1,1):
        q=[(s*3.35,.7),(s*3.45,4.6),(s*3.2,5.4),(s*2.5,6.5),(s*2.35,6.45),(s*3.0,5.2),(s*3.2,4.5),(s*3.1,.7)]; loft('rl_shell',[[(-L/2,y,z) for y,z in q],[(L/2,y,z) for y,z in q]],c)
        lathe('rl_roll',[(0,-L/2),(1.38,-L/2),(1.38,L/2),(0,L/2)],c if not cut else M['hole'],n=96); o=bpy.context.scene.collection.objects[-1]; o.rotation_euler[1]=math.pi/2; o.location=(0,s*1.42,4.7)
        if cut:
            for i in range(26):
                x=-L/2+.33+i*(L-.66)/25
                if (i+(s>0))%2: lathe('rl_ring',fil([(1.2,-.24),(1.5,-.24),(1.5,.24),(1.2,.24)],.05),c,n=72); o=bpy.context.scene.collection.objects[-1]; o.rotation_euler[1]=math.pi/2; o.location=(x,s*1.42,4.7)
    lathe('rl_floor',[(0,0),(.01,0)],M['hole'],n=8)
    lathe('rl_hub',fil([(1.9,0),(2.6,0),(2.6,4.4),(2.45,4.6),(1.9,4.6),(1.9,1)],.14),c,n=128); o=bpy.context.scene.collection.objects[-1]; o.rotation_euler[1]=math.pi/2; o.location=(L/2+1.4,0,3.4)
    lathe('rl_gear',[(0,0),(1.75,0),(1.75,.1)],M['hole'],n=64); o=bpy.context.scene.collection.objects[-1]; o.rotation_euler[1]=math.pi/2; o.location=(L/2+3,0,3.4)
    for i in range(16):
        a=2*math.pi*i/16; tube('rl_t',[(L/2+3,1.78*math.cos(a),3.4+1.78*math.sin(a)),(L/2+5.7,1.78*math.cos(a),3.4+1.78*math.sin(a))],.13,c,res=3)
def slicer():
    """прозрачный корпус овощерезки с толкателем"""
    k,e=M['clear'],M['edge']; z0=5.9
    ring=lambda y,r,z=z0:[(r*math.cos(a),y,z+r*math.sin(a)) for a in np.linspace(0,2*math.pi,97)[:-1]]
    loft('sl_body',[ring(-6.2,5.75),ring(-1,5.6),ring(3.6,5.4),ring(4.8,3.4),ring(7.4,3.3)],k,(False,False)); loft('sl_in',[ring(-6.2,5.45),ring(3.4,5.1)],k,(False,False))
    for y,r,t in ((-6.2,5.75,.17),(-4.7,5.8,.1),(3.6,5.4,.12),(7.4,3.3,.14)): tube('sl_e',ring(y,r),t,e,True)
    ch=lambda w,z:[(x,-.6+y,z) for x,y in rr2(0,0,8.2*w,6.2*w,2.2*w,8)]
    loft('sl_ch',[ch(.96,z0+4.2),ch(1,22)],k,(False,False)); tube('sl_ce',ch(1.0,22),.17,e,True); loft('sl_push',[ch(.9,12),ch(.92,23.2),ch(1.12,23.3),ch(1.12,23.9)],k,(True,True)); tube('sl_pe',ch(1.12,23.6),.16,e,True); tube('sl_pe',ch(.9,12),.1,e,True)
    lathe('sl_sh',fil([(0,-3.2),(1.2,-3.2),(1.4,-6.8),(2.9,-7.2),(2.9,-7.9)],.15),M['white'],(0,0,z0),'Y',64)
def build():
    mats()
    for o in list(bpy.data.objects):   # венчик в комплекте один: он стоит на столе, на валу остаётся только хвостовик
        if o.name.split('.')[0]=='w': bpy.data.objects.remove(o)
    put(hook,-25,-35,rz=20); put(beater,-9.5,-38,rz=-14); put(whisk,5.5,-36)
    put(drum,19.5,-38,kind=0); put(drum,31.5,-34,kind=1); put(drum,26,-47.5,kind=2)
    put(grinder,-39,-6,rz=-28); put(disc,-39,-26,h=.33,n=4); put(disc,-33.2,-22.2,h=.17,n=7); put(knife,-34,-46,rz=15)
    put(roller,36.5,-9,rz=78); put(roller,45.5,-22,rz=78,cut=True)
    put(jar,31,20,rz=-20); put(slicer,-32,22,rz=-20)
