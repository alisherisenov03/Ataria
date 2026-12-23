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
    M['satin2']=brushed('satin2',(.60,.61,.62),.34,(7,7,7),.05)
    M['chr2']=P('chr2',(.72,.72,.735),1,.15)[0]
    M['sheet']=P('sheet',(.74,.735,.73),1,.13)[0]
    M['chrome3']=P('chrome3',(.80,.80,.81),1,.09)[0]
    M['clear']=bpy.data.materials['clear']; M['edge']=bpy.data.materials['clear_edge']
    # стекло кувшина
    m=bpy.data.materials.new('jar'); m.use_nodes=True; N,L=m.node_tree.nodes,m.node_tree.links; N.clear(); t=N.new('ShaderNodeBsdfTransparent'); t.inputs[0].default_value=(.93,.95,.95,1); g=N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.02; f=N.new('ShaderNodeLayerWeight'); f.inputs[0].default_value=.32; x=N.new('ShaderNodeMixShader'); o=N.new('ShaderNodeOutputMaterial'); L.new(f.outputs['Fresnel'],x.inputs[0]); L.new(t.outputs[0],x.inputs[1]); L.new(g.outputs[0],x.inputs[2]); L.new(x.outputs[0],o.inputs[0]); M['jar']=m
    m=m.copy(); m.name='plast'; [setattr(n.inputs[0],'default_value',(.91,.92,.94,1)) for n in m.node_tree.nodes if n.type=='BSDF_TRANSPARENT']; M['plast']=m
def put(fn,x,y,z=0,rz=0,sc=1,**k):
    a=set(bpy.data.objects); fn(**k); e=bpy.data.objects.new(fn.__name__,None); bpy.context.scene.collection.objects.link(e)
    for o in set(bpy.data.objects)-a-{e}:
        if o.parent is None: o.parent=e
    e.location=(x,y,z); e.rotation_euler[2]=math.radians(rz); e.scale=(sc,sc,sc); return e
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
    """обведена по refs/16: рамка шире, чем выше (14,2 x 12,4 см). Ставится с масштабом .8"""
    coupling(4.4); c=M['cast']; q=lambda L:[((x-392)/44,0,(895-y)/44) for x,y in L]
    l=[(392,672),(250,664),(135,634),(66,575),(38,490),(60,370),(108,255),(180,145),(272,64),(392,34)]; o=q(l+[(784-x,y) for x,y in l[-2::-1]])
    sweep('bt_frame',bez(o,12),lambda t:ell(.62,.5,28,.8),c)
    lathe('bt_boss',fil([(1.55,4.6),(1.72,5.0),(1.6,5.7),(.95,6.5),(0,6.7)],.4),c,n=96)
    sweep('bt_stem',bez(q([(392,660),(391,520),(372,420),(330,310),(262,232),(158,172)]),14),lambda t:ell(.46-.08*t,.46-.06*t,24,.85),c)
    for a in ([(330,300),(420,198),(552,96)],[(398,500),(520,405),(712,330)]): sweep('bt_rib',bez(q(a),12),lambda t:ell(.33,.38,20,.85),c)
def hook():
    coupling(5.2); c=M['cast']
    lathe('hk_boss',[(0,0)]+[(1.62*math.cos(a),4.9+1.62*math.sin(a)) for a in np.linspace(0,math.pi/2,14)],c,n=72)
    p=bez([(.2,0,5.0),(2.6,0,5.5),(5.0,0,6.2),(5.75,0,7.2),(5.1,0,9.2),(3.4,0,11.8),(2.2,0,14.4),(1.9,0,17.2),(1.75,0,19.5),(1.2,0,20.5),(-.3,-.35,20.6),(-2.3,-.9,20.2),(-4.0,-1.4,19.7)],12)
    def sec(t):
        k=max(0,min(1,(t-.80)/.12)); w=1.35-.72*min(1,t/.42); return ell(max(.16,w*(1-k)*.92+.16),.95-.35*min(1,t/.4)+.55*k,28,.85)
    sweep('hk',p,sec,c)
def whisk():
    """обведён по refs/17: проволока выходит вбок из втулки, ломается вверх, самое широкое место ниже середины, 3 высоких петли и 3 низких"""
    c=M['satin2']; lathe('wh_hub',fil([(.78,0),(1.03,0),(1.05,1.95),(1.45,2.6),(1.45,2.92),(1.2,2.96),(1.2,3.2),(1.5,3.24),(1.5,3.6),(1.1,3.78),(.6,3.8),(.5,3.7),(0,3.7)],.12),c,n=96); lathe('wh_in',[(.78,0),(.78,1.5),(0,1.5)],M['hole'],n=32)
    bpy.ops.mesh.primitive_cube_add(size=1,location=(0,-1.0,.55)); o=bpy.context.object; o.scale=(.42,.3,1.1); o.data.materials.append(M['hole'])
    for i in range(6):
        a=math.pi*i/6+.13; lo=i%2; k=(.94 if lo else 1)*(1+.012*(i%3)); d=1.45 if lo else 0; H=(16.1-d)+.1*(i//2)
        half=[(1.1,3.08),(2.7,3.08),(3.5,3.22),(4.05,3.8),(6.55,7.0),(6.95,7.75),(6.85,8.6),(5.95,11.0),(4.4,13.5),(2.5,15.3),(1.0,16.0)]
        z=lambda v:v if v<7 else 7+(v-7)*(H-7)/(16.1-7)
        L=[(x*(k if x>3 else 1),z(y)) for x,y in half]; q=bez([(x,0,y) for x,y in L]+[(0,0,H)]+[(-x,0,y) for x,y in L[::-1]],9)
        tube('wh_w',[(p[0]*math.cos(a),p[0]*math.sin(a),p[2]) for p in q],.092,M['wire'],res=5)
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
    """мясорубка по refs/11: длинная сторона лотка идёт вдоль корпуса, назад от гайки; дно лотка поднимается к заднему краю"""
    c=M['cast']; z0=4.35; m=M['pol']; L=lambda n,p,f,k,**q:lathe(n,fil(p,f),k,(0,0,z0),'Y',128)
    L('mg_body',[(0,-6.6),(2.2,-6.6),(2.25,-5.0),(2.6,-4.9),(2.6,-3.6),(2.75,-3.5),(2.75,3.6),(3.2,4.0),(3.2,4.4)],.2,c)
    R=[]   # гайка: 6 крупных выступов с плавными впадинами
    for y,d in ((-3.95,-.25),(-4.05,0),(-6.55,0),(-6.8,-.22)):
        g=[]
        for t in np.linspace(0,2*math.pi,241)[:-1]:
            w=max(0,min(1,(math.cos(6*t)+.15)/.75)); w=w*w*(3-2*w); r=3.55+.62*w+d; g.append((r*math.cos(t),y,z0+r*math.sin(t)))
        R.append(g)
    R.append([(2.85*math.cos(t),-6.8,z0+2.85*math.sin(t)) for t in np.linspace(0,2*math.pi,241)[:-1]]); R.append([(2.8*math.cos(t),-6.3,z0+2.8*math.sin(t)) for t in np.linspace(0,2*math.pi,241)[:-1]]); loft('mg_nut',R,m,(True,False))
    lathe('mg_plate',[(0,6.45),(2.85,6.45)],M['brush'],(0,0,z0),'Y',96); lathe('mg_axis',fil([(0,6.95),(.42,6.95),(.5,6.4)],.05),m,(0,0,z0),'Y',32)
    for k in range(2,6):
        for i in range(6*k):
            a=2*math.pi*i/(6*k); r=.5*k; bpy.ops.mesh.primitive_circle_add(vertices=20,radius=.18,fill_type='NGON',location=(r*math.cos(a),-6.465,z0+r*math.sin(a)),rotation=(math.pi/2,0,0)); bpy.context.object.data.materials.append(M['hole'])
    lathe('mg_neck',fil([(2.95,z0+1.2),(2.5,z0+2.9),(2.5,z0+4),(2.7,z0+10.8),(2.7,z0+12.7),(3.15,z0+12.85),(3.2,z0+15.3),(3.0,z0+15.5),(3.0,z0+16)],.18),c,n=128)
    def ring(w,y0,y1,z,r,s=0): return [(x,y,z+s*(y-0)) for x,y in rr2(0,(y0+y1)/2,w,y1-y0,r,10)]
    zb=z0+15.5; zt=z0+19.7
    loft('mg_tray',[ring(5.6,-2.8,2.8,zb,2.7),ring(9.6,-6.0,15.2,zb+.35,3.4,.065),ring(11.8,-7.6,17.0,zb+.95,4.0,.06),ring(12.7,-8.3,17.8,zb+2.0,4.2,.035),ring(13.2,-8.7,18.2,zt,4.4),ring(13.5,-8.85,18.35,zt+.05,4.5),ring(13.5,-8.85,18.35,zt+.2,4.5),ring(12.9,-8.55,18.05,zt+.18,4.2),ring(12.3,-8.0,17.5,zb+2.1,4.0,.035),ring(11.2,-7.2,16.6,zb+1.2,3.8,.06),ring(4.6,-2.3,2.3,zb+.7,2.2)],M['brush'],(False,False))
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
    """кувшин блендера 1,5 л по refs/10: широкий почти прямой стакан 13 см, скруглённый низ, чёрное основание, плоская крышка, квадратная ручка. Высота 27 см"""
    k,g,e=M['black'],M['jar'],M['edge']
    lathe('jr_base',fil([(0,0),(6.05,0),(6.2,.25),(6.12,1.5),(5.75,3.6),(5.5,4.9),(5.2,5.15),(0,5.15)],.22),k,n=160); lathe('jr_groove',fil([(6.0,1.28),(6.17,1.32),(6.16,1.42),(6.0,1.46)],.02),M['hole'],n=160)
    n=288; Q=np.linspace(0,2*math.pi,n+1)[:-1]
    prof=[(4.75,5.0),(4.95,5.4),(5.35,6.2),(5.8,7.2),(6.12,8.3),(6.28,9.5),(6.34,11),(6.38,13),(6.42,15),(6.46,17),(6.5,19),(6.53,20.5),(6.56,22),(6.6,23.6),(6.75,24.6),(7.0,25.3),(7.15,25.8),(7.1,26.0)]
    prof=[(np.interp(z,[a[1] for a in prof],[a[0] for a in prof]),z) for z in np.unique(np.r_[np.linspace(5,26,64),[a[1] for a in prof]])]
    spout=lambda q,z: 1.05*max(0,(z-23.4)/2.6)**1.6*math.exp(-((abs(q-math.pi))/.30)**2)   # носик напротив ручки
    def fl(q,z):   # 8 вертикальных граней-желобков со скруглёнными концами
        w=((q/(math.pi/4)+.5)%1-.5)*2; h=max(0,min(1,(z-7.4)/1.8))*max(0,min(1,(21.6-z)/1.8)); h=math.sqrt(max(0,1-(1-h)**2)); return -.30*h*math.exp(-(abs(w)/.34)**4)
    for off,nm in ((0,'jr_out'),(-.42,'jr_in')):
        R=[]
        for r,z in prof:
            if off and z<6.0: continue
            R.append([((r+off+(1 if off==0 else 1.25)*fl(q,z)+spout(q,z))*math.cos(q),(r+off+(1 if off==0 else 1.25)*fl(q,z)+spout(q,z))*math.sin(q),z) for q in Q])
        loft(nm,R,g,(False,False))
    tube('jr_rim',[((6.92+spout(q,26))*math.cos(q),(6.92+spout(q,26))*math.sin(q),26.0) for q in Q],.17,e,True); tube('jr_foot',[(5.05*math.cos(q),5.05*math.sin(q),5.3) for q in Q],.2,e,True)
    # ручка: толстый стеклянный пруток, верх почти горизонтальный, низ наклонён к стакану
    hp=bez([(6.3,0,21.9),(7.3,0,21.95),(8.6,0,21.8),(10.1,0,21.4),(10.95,0,20.2),(11.05,0,18.0),(11.0,0,15.0),(10.95,0,12.4),(10.6,0,11.2),(9.6,0,10.4),(8.0,0,9.7),(6.1,0,9.0)],12)
    sec=lambda t: ell(.82+.45*max(0,1-min(t,1-t)/.07)**2,.98+.45*max(0,1-min(t,1-t)/.07)**2,32,.8)
    sweep('jr_handle',hp,sec,g); sweep('jr_handle_in',hp,lambda t:ell(.5,.62,24,.8),g)
    for v in (-.8,.8): tube('jr_he',[(p[0],p[1]+v,p[2]) for p in hp[4:-4]],.07,e)
    # крышка: плоский диск с тонким краем и пробка внутри стакана
    lathe('jr_lid',fil([(0,27.0),(2.75,27.0),(2.85,26.86),(4.6,26.86),(6.4,26.55),(7.3,26.2),(7.35,26.05),(6.35,26.02),(6.12,25.8),(6.12,24.9),(5.98,24.8),(5.98,24.5),(6.1,24.4),(6.1,23.7),(5.95,23.5),(5.6,23.5),(5.6,25.5),(0,25.5)],.08),k,n=192)
    lathe('jr_cap',fil([(0,27.32),(2.35,27.32),(2.55,27.2),(2.6,26.9)],.1),k,n=96)
    # мерные риски
    for z,w in ((21.2,.75),(19.4,.45),(16.6,.45),(13.6,.45),(10.8,.45)):
        a0=math.radians(-112); r=np.interp(z,[6,24],[6.42,6.64])-.0; tube('jr_mark',[((r)*math.cos(a0+d),(r)*math.sin(a0+d),z) for d in np.linspace(-w/r*.7,w/r*.7,9)],.028,M['edge'],res=2)
    # дно и нож: стальная шайба, гайка, четыре лопасти вверх и две вниз
    lathe('jr_floor',fil([(0,5.9),(3.5,5.9),(4.0,5.75),(4.0,5.2)],.12),k,n=96); lathe('jr_wash',fil([(1.3,6.1),(2.0,6.1),(2.15,5.9)],.05),M['pol'],n=64); lathe('jr_hub',fil([(0,7.5),(.45,7.5),(.6,7.2),(.6,6.7),(1.15,6.7),(1.25,5.9)],.08),M['pol'],n=48)
    for i in range(6):
        a=math.pi/3*i+.35; c,s=math.cos(a),math.sin(a); up=i%3!=2; L=[(.25,7.05,.42),(1.3,7.05,.55),(2.0,7.35 if up else 6.85,.55),(2.5,8.4 if up else 6.6,.45),(2.75,9.6 if up else 6.45,.12)]
        R=[]
        for x,z,w in L:
            nx,nz=(-.05,.05); R.append([(c*(x+u)-s*y,s*(x+u)+c*y,z+v) for y,u,v in ((-w,0,0),(w,0,0),(w,nx,nz),(-w,nx,nz))])
        loft('jr_bl',R,M['pol'],smooth=False)
def roller(cut=False):
    """по refs/14, 19, 20: длинный низкий хромированный корпус, торцы из двух пластин, справа толстая втулка со штырями. Раскатка: гладкие валы и ручка толщины 1-8. Лапшерезка: ножевые валы, левый торец глухой"""
    c=M['chrome3']; L=17.4; W,H,Z=10.8,6.5,3.25   # размеры сняты с refs/19 (раскатка надета на комбайн): корпус широкий и невысокий
    def turn(o,x,y=0,z=Z): o.rotation_euler[1]=math.pi/2; o.location=(x,y,z); return o
    last=lambda: bpy.context.scene.collection.objects[-1]
    def plate(x,t,g=0,n='rl_side'):
        r=lambda d: rr2(0,Z,W-2*g-2*d,H-2*g-2*d,1.75-d,18); b=.2
        loft(n,[[(x,y,z) for y,z in r(b)],[(x+b*.35,y,z) for y,z in r(b*.35)],[(x+b,y,z) for y,z in r(0)],[(x+t-b,y,z) for y,z in r(0)],[(x+t-b*.35,y,z) for y,z in r(b*.35)],[(x+t,y,z) for y,z in r(b)]],c)
    for s in (-1,1):   # у каждого торца внутренняя тонкая и наружная толстая пластина, между ними тёмный шов
        a=s*L/2; plate(a if s>0 else a-.5,.5,.12); plate(a+.56 if s>0 else a-1.36,.8)
        k=rr2(0,Z,W-.5,H-.5,1.6,12); loft('rl_seam',[[(a-.02*s,y,z) for y,z in k],[(a+s*.9,y,z) for y,z in k]],M['hole'])
    # борта: плоская, чуть выпуклая грань, верх скруглён внутрь, дальше наклонная стенка воронки к валам
    q=[(1.75,.55),(3.6,.42)]+[(4.38-.6*(1-math.sin(a)),1.02-.6*math.cos(a)) for a in np.linspace(.2,math.pi/2,9)]+[(4.38+.13*math.sin(math.pi*u),1.02+3.98*u) for u in np.linspace(.05,.95,12)]+[(4.38-.78*(1-math.cos(a)),5.0+.78*math.sin(a)) for a in np.linspace(0,math.pi*.60,16)]+[(3.25,5.55),(1.62,4.5),(1.68,4.38),(3.4,4.9),(4.1,4.4),(4.15,1.2),(3.5,.75),(1.75,.78)]
    q=[(y+(W-9.4)/2*min(1,max(0,(y-1.75)/1.4)),z+.05) for y,z in q]   # борта разведены на полную ширину, щель у валов прежняя
    for s in (-1,1): loft('rl_shell',[[(-L/2,s*y,z) for y,z in q],[(L/2,s*y,z) for y,z in q]],M['sheet'])
    n=26; w=(L-.1)/n
    for s in (-1,1):
        if not cut: lathe('rl_roll',[(0,-L/2),(1.46,-L/2),(1.46,L/2),(0,L/2)],M['chr2'],n=128); turn(last(),0,s*1.485,3.3)
        else:
            lathe('rl_core',[(0,-L/2),(.98,-L/2),(.98,L/2),(0,L/2)],M['black'],n=96); turn(last(),0,s*1.16,3.3)
            for i in range(n):   # диски-ножи одного вала входят в просветы другого, кромка с зубцами
                if (i+(s>0))%2==0: continue
                x=-L/2+.05+w*(i+.5); N=20; R=[]
                for u,d in ((-w/2+.02,.03),(-w/2+.05,0),(w/2-.05,0),(w/2-.02,.03)): R.append([(x+u,s*1.16+(1.3-d-(.10 if m%4>1 else 0))*math.cos(2*math.pi*(m+.5*(m%2))/(4*N)),3.3+(1.3-d-(.10 if m%4>1 else 0))*math.sin(2*math.pi*(m+.5*(m%2))/(4*N))) for m in range(4*N)])
                loft('rl_ring',R,M['chr2'])
    # втулка привода: плавно вырастает из торца, снизу спереди уступ, внутри венец штырей
    x0=L/2+1.36; A=np.linspace(0,2*math.pi,145)[:-1]; R=[]
    def hub(x,r,t):   # t=1: скруглённый прямоугольник у торца, t=0: круг
        O=[]
        for a in A:
            C,S_=math.cos(a),math.sin(a); e=(abs(C)**5/2.98**5+abs(S_)**5/2.86**5)**-.2; v=r*(1-t)+e*t; d=math.degrees(a); st=.24 if 183<d<262 and t<.6 else 0; O.append((x,(v-st)*C,Z+(v-st)*S_))
        return O
    loft('rl_hub',[hub(x0-.05,2.75,1),hub(x0+.25,2.75,.75),hub(x0+.6,2.74,.35),hub(x0+1.0,2.73,.1),hub(x0+1.4,2.72,0),hub(x0+4.2,2.7,0),hub(x0+4.32,2.64,0)],c,(True,False))
    lathe('rl_hubin',[(2.40,4.32),(2.33,4.2),(2.33,1.6),(0,1.6)],M['chr2'],n=128); turn(last(),x0)
    loft('rl_lip',[hub(x0+4.32,2.64,0),[(x0+4.32,2.40*math.cos(a),Z+2.40*math.sin(a)) for a in A]],c,(False,False))
    lathe('rl_hubbk',[(0,1.65),(2.3,1.65)],M['hole'],n=64); turn(last(),x0)
    lathe('rl_pin0',fil([(0,3.2),(.75,3.2),(.8,3.1),(.8,1.6)],.05),M['chr2'],n=48); turn(last(),x0)
    for i in range(18): a=2*math.pi*i/18; tube('rl_t',[(x0+1.6,1.45*math.cos(a),Z+1.45*math.sin(a)),(x0+3.9,1.45*math.cos(a),Z+1.45*math.sin(a))],.13,c,res=4)
    for y,z in ((-4.4,Z+2.2),(4.4,Z-2.2)): lathe('rl_scr',fil([(0,.04),(.24,.04),(.28,-.05)],.02),M['hole'],n=24); turn(last(),x0+.0,y,z)
    if not cut:        # ручка толщины: перехват у торца, широкая головка с цифрами, матовый торец
        x1=-L/2-1.36; lathe('rl_knob',[(2.1,.05)]+[(2.38-.36*(.5+.5*math.cos(2*math.pi*(u-.42)))*(1 if u>.42 else 1-.5*(1-u/.42)),-.12-1.75*u) for u in np.linspace(0,.92,40)]+[(2.38,-2.0),(2.38,-3.45),(2.36,-3.54),(2.30,-3.6),(2.2,-3.62),(0,-3.62)],c,n=160); turn(last(),x1)
        lathe('rl_kface',[(0,-3.63),(2.02,-3.63)],M['wire'],n=96); turn(last(),x1)
        for i in range(8):
            a=2*math.pi*i/8+.3; cu=bpy.data.curves.new('rl_num','FONT'); cu.body=str(i+1); cu.size=1.0; cu.offset=.012; cu.align_x='CENTER'; cu.align_y='CENTER'; o=bpy.data.objects.new('rl_num',cu); bpy.context.scene.collection.objects.link(o); cu.materials.append(M['hole'])
            nr=Vector((0,math.cos(a),math.sin(a))); up=Vector((-1,0,0)); rt=up.cross(nr); o.matrix_world=Matrix((rt,up,nr)).transposed().to_4x4(); o.location=(x1-2.75,2.40*math.cos(a),Z+2.40*math.sin(a))
def slicer():
    """прозрачная овощерезка по refs/12 и 13: барабан лежит, спереди широкий ворот с козырьком сбоку, вверх высокая шахта, сверху толкатель с двойным ободом"""
    k,e=M['plast'],M['edge']; z0=5.95; A=np.linspace(0,2*math.pi,121)[:-1]
    ring=lambda y,r:[(r*math.cos(a),y,z0+r*math.sin(a)) for a in A]
    loft('sl_out',[ring(-8,5.9),ring(-4.4,5.75),ring(-4.2,5.2),ring(4.2,4.95),ring(4.9,4.5),ring(5.1,3.6),ring(8,3.5)],k,(False,False)); loft('sl_in',[ring(-7.9,5.6),ring(-4.5,5.45),ring(-4.4,4.9),ring(4.0,4.65)],k,(False,False))
    for y,r,t in ((-8,5.75,.15),(-4.3,5.6,.13),(-4.4,4.85,.12),(4.5,4.75,.1),(5.1,3.6,.1),(8,3.45,.15)): tube('sl_e',ring(y,r),t,e,True)
    B=np.linspace(math.radians(105),math.radians(228),50); ext=lambda i:2.7*min(1,i/3,(49-i)/9)   # козырёк
    for r in (5.9,5.62): loft('sl_lip',[[(r*math.cos(a),-8-(ext(i) if q else 0),z0+r*math.sin(a)) for i,a in enumerate(B)] for q in (0,1)],k,(False,False),closed=False)
    tube('sl_le',[(5.76*math.cos(a),-8-ext(i),z0+5.76*math.sin(a)) for i,a in enumerate(B)],.14,e)
    W,Dp=8.4,6.6; top=z0+19.5
    def ch(d,z=None,r=5.1): return [(x,.1+y,(z if z else z0+math.sqrt(max(.1,r*r-x*x))-.05)) for x,y in rr2(0,0,W-2*d,Dp-2*d,2.3-d,12)]
    loft('sl_ch',[ch(0),ch(-.08,top)],k,(False,False)); loft('sl_chi',[ch(.28),ch(.2,top)],k,(False,False)); tube('sl_cs',ch(.12),.15,e,True); tube('sl_ct',ch(.06,top),.17,e,True)
    loft('sl_push',[ch(.6,z0+7),ch(.45,top+.2)],k,(True,False)); tube('sl_pb',ch(.6,z0+7),.12,e,True)
    loft('sl_lid',[ch(-.75,top+.25),ch(-.9,top+.5),ch(-.9,top+1.0),ch(-.6,top+1.15),ch(-.85,top+1.3),ch(-.85,top+1.7),ch(-.4,top+1.95)],k,(True,True))
    for d,z in ((-.88,.45),(-.88,.95),(-.84,1.6)): tube('sl_lt',ch(d,top+z),.13,e,True)
    lathe('sl_hub',fil([(0,-3.6),(1.1,-3.6),(1.3,-4.2),(1.9,-4.4),(2.1,-7.0),(2.9,-7.2),(2.9,-7.7),(0,-7.7)],.12),M['white'],(0,0,z0),'Y',64); lathe('sl_ax',fil([(0,-2.6),(.6,-2.6),(.7,-3.7)],.08),M['pol'],(0,0,z0),'Y',48)
    for i in range(6): a=math.pi/3*i; tube('sl_g',[(1.75*math.cos(a),4.0,z0+1.75*math.sin(a)),(1.75*math.cos(a),6.6,z0+1.75*math.sin(a))],.3,M['white'],res=4)
def build():
    mats()
    for o in list(bpy.data.objects):   # венчик в комплекте один: он стоит на столе, на валу остаётся только хвостовик
        if o.name.split('.')[0]=='w': bpy.data.objects.remove(o)
    put(hook,-24,-35,rz=20,sc=.82); put(beater,-9.5,-38,rz=-10,sc=.8); put(whisk,6,-36)
    put(drum,19.5,-38,kind=0); put(drum,31.5,-34,kind=1); put(drum,26,-47.5,kind=2)
    put(grinder,-38,10,rz=10); put(disc,-34,-42.5,h=.225,n=4); put(disc,-39.5,-39.5,h=.115,n=7); put(knife,-27.5,-45,rz=15)
    put(roller,47.2,-31.5,rz=68)   # раскатка справа перед блендером, ручкой к камере
    e=put(roller,-36.86,-20.80,5.4,rz=10,cut=True); e.rotation_euler[0]=math.pi/2   # лапшерезка лежит на борту, ножами к камере
    put(jar,41.5,-9,rz=-30); put(slicer,27.5,-13,rz=8)
