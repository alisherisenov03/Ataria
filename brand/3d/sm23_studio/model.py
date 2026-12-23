"""AT-SM23 для студийной съёмки. 1 единица = 1 см. X: чаша слева (-), колонна справа (+). Перед = -Y. Z вверх.
Размеры сняты с brand/product/sm23/refs/02_front_angle.jpg, 05, 06."""
import bpy, bmesh, math, os, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
D=os.path.dirname(os.path.abspath(__file__)); BX=-10.7
GUARD=True
def smax(a,b,k):  # скругление пересечения
    h=np.maximum(k-np.abs(a-b),0)/k; return np.maximum(a,b)+h*h*k*.25
def smin(a,b,k): return -smax(-a,-b,k)
def rrect(x,y,x0,x1,hy,rl,rr):
    """план: прямоугольник с разными радиусами слева и справа"""
    r=np.where(x<(x0+x1)/2,rl,rr); cx=(x0+x1)/2; hx=(x1-x0)/2
    qx=np.abs(x-cx)-hx+r; qy=np.abs(y)-hy+r
    return np.minimum(np.maximum(qx,qy),0)+np.sqrt(np.maximum(qx,0)**2+np.maximum(qy,0)**2)-r
def slab(z,z0,z1): return np.abs(z-(z0+z1)/2)-(z1-z0)/2
def step(a,b,t): t=np.clip((t-a)/(b-a),0,1); return t*t*(3-2*t)
def sdf(x,y,z):
    w=step(24.5,30.5,z)          # колонна чуть уже головы
    pl=rrect(x,y,-20.8,19.75+.85*w,8.5+.3*w,7.4,6.4)
    bd=np.maximum(pl,z-40.5)
    # проём под чашу: прямоугольник со скруглёнными углами, вычитается с мягкой кромкой
    op=rrect(x+30,z-19.4,-30,34.1,11.6,5.2,5.2)
    bd=smax(bd,-op,3.4)
    rec=np.maximum(np.maximum(np.abs(y)-6.2,19.15-x),np.abs(z-18)-12.6)
    bd=smax(bd,-rec,1.6); bd=np.maximum(bd,4-z)
    c1=smax(rrect(x,y,-20.45,20.25,8.45,7.1,6.1),slab(z,38,41.45),.35)
    c2=smax(rrect(x,y,-19.9,19.7,7.9,6.7,5.7),slab(z,38,42.3),.7)
    bd=np.minimum(bd,np.minimum(c1,c2))
    lo=smax(smax(rrect(x,y,-21.2,21.2,10.4,9.4,9.0),z-6.6,3.6),.5-z,.5)
    up=smax(rrect(x,y,-18.9,20.0,8.7,8.0,7.2),z-8.3,2.4)
    k=np.maximum(step(3.5,8,z),.02)
    base=smin(lo,up,1.8*k)
    r=np.sqrt((x-BX)**2+y**2)
    res=smax(smin(bd,base,4.4*k),.5-z,.3)
    # гнездо чаши по refs/10, 11, 12, 19: прямая стенка, плоское дно, глубина 2,7 см, три байонетных замка через 120 градусов
    res=smax(res,-np.maximum(np.maximum(r-7.6,5.6-z),z-12),.16); an=np.degrees(np.arctan2(y,x-BX))
    for a0 in (66,186,306):
        d=(an-a0+180)%360-180; w=np.radians(np.abs(d)-10.5)*r; res=smax(res,-np.maximum(np.maximum(r-8.12,w),np.maximum(6.0-z,z-12)),.10)      # вход: вырез до верха
        d2=(an-a0-22+180)%360-180; w2=np.radians(np.abs(d2)-13)*r; res=smax(res,-np.maximum(np.maximum(r-8.12,w2),np.maximum(6.0-z,z-7.45)),.10)   # ход под кромкой
    return res
def body():
    from skimage.measure import marching_cubes
    h=.17; X=np.arange(-22.5,22.5,h,dtype=np.float32); Y=np.arange(-11.5,11.5,h,dtype=np.float32); Z=np.arange(-.3,43.4,h,dtype=np.float32)
    f=np.empty((len(X),len(Y),len(Z)),np.float32); yy,zz=np.meshgrid(Y,Z,indexing='ij')
    for i,x in enumerate(X): f[i]=sdf(np.full_like(yy,x),yy,zz)
    v,fa,_,_=marching_cubes(f,0,spacing=(h,)*3); v=v+np.array([X[0],Y[0],Z[0]])
    e=.08; p=v.astype(np.float64); n=np.empty_like(p)
    for a in range(3):
        q=p.copy(); q[:,a]+=e; w=p.copy(); w[:,a]-=e
        n[:,a]=sdf(*q.T)-sdf(*w.T)
    n/=np.linalg.norm(n,axis=1)[:,None]+1e-9
    # склейка вырожденных треугольников сетки
    from scipy.spatial import cKDTree
    pr=cKDTree(p).query_pairs(.028,output_type='ndarray'); rep=np.arange(len(p))
    if len(pr):
        from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
        k,lab=connected_components(coo_matrix((np.ones(len(pr)),(pr[:,0],pr[:,1])),shape=(len(p),)*2),directed=False); _,fi=np.unique(lab,return_index=True); rep=fi[lab]
    fa=rep[fa]; fa=fa[(fa[:,0]!=fa[:,1])&(fa[:,1]!=fa[:,2])&(fa[:,0]!=fa[:,2])]
    us,inv=np.unique(fa,return_inverse=True); p,n,fa=p[us],n[us],inv.reshape(-1,3)
    c=p[fa]; 
    if ((np.cross(c[:,1]-c[:,0],c[:,2]-c[:,0])*n[fa[:,0]]).sum(1)).mean()<0: fa=fa[:,::-1]
    me=bpy.data.meshes.new('body'); me.from_pydata(p.tolist(),[],fa.tolist()); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    me.normals_split_custom_set_from_vertices(n.tolist())
    o=bpy.data.objects.new('body',me); bpy.context.scene.collection.objects.link(o); return o
# ---------- материалы
def P(name,col,metal=0,rough=.5,**k):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Metallic'].default_value=metal; b.inputs['Roughness'].default_value=rough
    for a,v in k.items(): b.inputs[a.replace('_',' ')].default_value=v
    return m,m.node_tree.nodes,m.node_tree.links,b
def graphite():
    """матовый графит с мелкой искрой краски + швы, нарисованные в шейдере"""
    m,N,L,b=P('graphite',(.021,.0205,.020),.55,.40,Specular_IOR_Level=.5)
    g=N.new('ShaderNodeNewGeometry'); s=N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Position'],s.inputs[0])
    n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=15; n.inputs['Detail'].default_value=2.5; n.inputs['Roughness'].default_value=.62; L.new(g.outputs['Position'],n.inputs[0])
    fl=N.new('ShaderNodeTexVoronoi'); fl.inputs['Scale'].default_value=34; L.new(g.outputs['Position'],fl.inputs['Vector']); fc=N.new('ShaderNodeSeparateColor'); L.new(fl.outputs['Color'],fc.inputs[0]); fr=N.new('ShaderNodeMapRange'); fr.inputs[1].default_value=.90; fr.inputs[2].default_value=1; fr.inputs[3].default_value=1; fr.inputs[4].default_value=3.0; L.new(fc.outputs[0],fr.inputs[0])
    bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=1; bp.inputs['Distance'].default_value=.0062; L.new(n.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],b.inputs['Normal'])
    def M(op,a,c=None,d=None):
        q=N.new('ShaderNodeMath'); q.operation=op
        for i,v in enumerate((a,c,d)):
            if v is None: continue
            if hasattr(v,'links') or not isinstance(v,(int,float)): L.new(v,q.inputs[i])
            else: q.inputs[i].default_value=v
        return q.outputs[0]
    x,y,z=s.outputs
    # шов откидной головы: сзади чуть провисает
    zs=M('SUBTRACT',20.0,M('MULTIPLY',M('SMOOTH_MIN',M('MAXIMUM',M('SUBTRACT',x,14.5),0),5,1),.16))
    a=M('MULTIPLY',M('LESS_THAN',M('ABSOLUTE',M('SUBTRACT',z,zs)),.055),M('GREATER_THAN',x,2.5))
    c=M('LESS_THAN',M('ABSOLUTE',M('SUBTRACT',z,40.52)),.05)
    # поперечный стык крышки сверху
    e_=M('MULTIPLY',M('LESS_THAN',M('ABSOLUTE',M('SUBTRACT',x,5.6)),.05),M('GREATER_THAN',z,41.0)); seam=M('MAXIMUM',M('MAXIMUM',a,c),e_)
    mix=N.new('ShaderNodeMix'); mix.data_type='RGBA'; L.new(seam,mix.inputs[0]); mix.inputs[6].default_value=(.021,.0205,.020,1); mix.inputs[7].default_value=(.0015,.0015,.0015,1); fm=N.new('ShaderNodeVectorMath'); fm.operation='SCALE'; L.new(mix.outputs[2],fm.inputs[0]); L.new(fr.outputs[0],fm.inputs['Scale']); L.new(fm.outputs[0],b.inputs['Base Color'])
    L.new(M('SUBTRACT',.55,M('MULTIPLY',seam,.55)),b.inputs['Metallic']); L.new(M('ADD',.43,M('MULTIPLY',seam,.55)),b.inputs['Roughness'])
    L.new(M('SUBTRACT',.5,M('MULTIPLY',seam,.5)),b.inputs['Specular IOR Level'])
    return m
def decal(name,img,emit=0,rough=.5,col=(.80,.82,.84)):
    m,N,L,b=P(name,col,0,rough); t=N.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(D+'/tex/'+img); t.extension='CLIP'
    if emit: b.inputs['Base Color'].default_value=(.002,.002,.003,1); L.new(t.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=emit
    else: L.new(t.outputs[1],b.inputs['Alpha'])
    return m
# ---------- геометрия
def add(name,me,m,smooth=True):
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); me.materials.append(m)
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    return o
def lathe(name,prof,m,loc=(0,0,0),axis='Z',n=192,knurl=None):
    vs=[];fs=[]
    for i in range(n):
        a=2*math.pi*i/n
        for j,(r,h) in enumerate(prof):
            rr=r+(knurl[1] if knurl and j in knurl[0] and i%2 else 0); x,y=rr*math.cos(a),rr*math.sin(a)
            vs.append((x+loc[0],y+loc[1],h+loc[2]) if axis=='Z' else (x+loc[0],-h+loc[1],y+loc[2]))
    k=len(prof)
    for i in range(n):
        for j in range(k-1): 
            q=(i*k+j,((i+1)%n)*k+j,((i+1)%n)*k+j+1,i*k+j+1); fs.append(q)
    me=bpy.data.meshes.new(name); me.from_pydata(vs,[],fs); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    return add(name,me,m)
def fil(prof,rad,seg=6):
    """скругляет углы профиля"""
    out=[prof[0]]
    for i in range(1,len(prof)-1):
        a,b,c=(np.array(prof[j],float) for j in (i-1,i,i+1)); u,v=a-b,c-b; lu,lv=np.linalg.norm(u),np.linalg.norm(v); d=min(rad,lu*.45,lv*.45); p,q=b+u/lu*d,b+v/lv*d
        for t in np.linspace(0,1,seg): out.append(tuple((1-t)**2*p+2*t*(1-t)*b+t*t*q))
    return out+[prof[-1]]
def tube(name,pts,r,m,cyc=False,res=8):
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=r; cu.bevel_resolution=res; cu.use_fill_caps=True
    s=cu.splines.new('POLY'); s.points.add(len(pts)-1)
    for p,q in zip(s.points,pts): p.co=(*q,1)
    s.use_cyclic_u=cyc; s.use_smooth=True; o=bpy.data.objects.new(name,cu); bpy.context.scene.collection.objects.link(o); cu.materials.append(m); return o
def bez(P,n=40):
    P=np.array(P,float);pts=[]; k=len(P); 
    for i in range(k-1):
        p0,p1,p2,p3=P[max(i-1,0)],P[i],P[i+1],P[min(i+2,k-1)]
        for t in np.linspace(0,1,n,endpoint=False): pts.append(.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t**3))
    return [tuple(p) for p in pts]+[tuple(P[-1])]
def plate(name,poly,t,m,yb,bev=.1,seg=3):
    """пластина, контур в XZ, толщина вперёд (-Y) от yb"""
    bm=bmesh.new(); f=bm.faces.new([bm.verts.new((x,yb,z)) for x,z in poly]); r=bmesh.ops.extrude_face_region(bm,geom=[f]); vv=[g for g in r['geom'] if isinstance(g,bmesh.types.BMVert)]
    for v in vv: v.co.y-=t
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces); ed=[e for e in bm.edges if all(v in vv for v in e.verts)]
    bmesh.ops.bevel(bm,geom=ed,offset=bev,segments=seg,profile=.5,affect='EDGES'); me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o=add(name,me,m); mo=o.modifiers.new('w','WEIGHTED_NORMAL'); me.set_sharp_from_angle(angle=math.radians(35)); return o
def rr2(cx,cz,w,h,r,n=10):
    o=[]
    for sx,sz,a0 in ((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
        for i in range(n+1):
            a=math.radians(a0+90*i/n); o.append((cx+sx*(w/2-r)+r*math.cos(a),cz+sz*(h/2-r)+r*math.sin(a)))
    return o
def build():
    G=graphite(); dark=P('dark',(.006,.006,.007),0,.35)[0]; chrome=P('chrome',(.93,.93,.94),1,.05)[0]
    satin,N,L,b=P('satin',(.62,.63,.65),1,.30); g=N.new('ShaderNodeNewGeometry'); n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=26; n.inputs['Detail'].default_value=2; L.new(g.outputs['Position'],n.inputs[0]); bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=1; bp.inputs['Distance'].default_value=.007; L.new(n.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],b.inputs['Normal']); wire=P('wire',(.8,.8,.81),1,.12)[0]
    # полированная сталь: зеркало с едва заметной вертикальной неровностью
    steel,N,L,b=P('steel',(.86,.86,.865),1,.045); g=N.new('ShaderNodeNewGeometry'); mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.05,.05,7); n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1; n.inputs['Detail'].default_value=4; L.new(g.outputs['Position'],mp.inputs[0]); L.new(mp.outputs[0],n.inputs[0]); q=N.new('ShaderNodeMapRange'); q.inputs[3].default_value=.02; q.inputs[4].default_value=.085; L.new(n.outputs[0],q.inputs[0]); L.new(q.outputs[0],b.inputs['Roughness'])
    inner=P('steel_in',(.75,.75,.76),1,.28)[0]
    clear=bpy.data.materials.new('clear'); clear.use_nodes=True; N,L=clear.node_tree.nodes,clear.node_tree.links; N.clear()   # тонкий прозрачный пластик: пропускает свет, блестит под углом
    t=N.new('ShaderNodeBsdfTransparent'); t.inputs[0].default_value=(.94,.95,.965,1); g=N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.03; f=N.new('ShaderNodeFresnel'); f.inputs[0].default_value=1.5; x=N.new('ShaderNodeMixShader'); o=N.new('ShaderNodeOutputMaterial')
    hf=N.new('ShaderNodeMath'); hf.operation='MULTIPLY'; hf.inputs[1].default_value=.26; L.new(f.outputs[0],hf.inputs[0]); L.new(hf.outputs[0],x.inputs[0]); L.new(t.outputs[0],x.inputs[1]); L.new(g.outputs[0],x.inputs[2]); L.new(x.outputs[0],o.inputs[0])
    clip=P('clip',(.75,.76,.78),0,.25)[0]
    B=body(); B.data.materials.append(G); bvh=BVHTree.FromPolygons([v.co for v in B.data.vertices],[p.vertices for p in B.data.polygons])
    def fy(x,z):
        h=bvh.ray_cast(Vector((x,-40,z)),Vector((0,1,0))); return h[0].y if h[0] else -8.8
    def sheet(name,cx,cz,w,h,m,off=.012,nx=24,nz=12):
        vs=[];fs=[];uv=[]
        for j in range(nz+1):
            for i in range(nx+1):
                u,v=i/nx,j/nz; x=cx+(u-.5)*w; z=cz+(v-.5)*h; vs.append((x,fy(x,z)-off,z)); uv.append((u,v))
        for j in range(nz):
            for i in range(nx): a=j*(nx+1)+i; fs.append((a,a+1,a+nx+2,a+nx+1))
        me=bpy.data.meshes.new(name); me.from_pydata(vs,[],fs); l=me.uv_layers.new()
        for lp in me.loops: l.data[lp.index].uv=uv[lp.vertex_index]
        return add(name,me,m)
    # логотип, таблички, замок
    sheet('logo',-.6,36.25,7.9,7.9*291/2234,decal('m_logo','logo.png',rough=.4))
    im=bpy.data.images.load(D+'/tex/icons.png'); r=im.size[1]/im.size[0]; sheet('icons',13.65,34.3,5.05,5.05*r,decal('m_icons','icons.png',rough=.4))
    sheet('lock',11.2,15.45,2.6,1.5,decal('m_lock','lock.png',rough=.4))
    # дисплей
    cx,cz=13.45,27.1; y0=fy(cx,cz); plate('disp_back',rr2(cx,cz,7.15,5.5,1.15),.62+.6,satin,y0+.6,.16,4)
    plate('disp_glass',rr2(cx,cz,6.0,4.4,.6),.1,P('glassblk',(.002,.002,.0025),0,.04)[0],y0-.56,.05,2)
    me=bpy.data.meshes.new('disp'); w,h=5.6,4.04; yy=y0-.663; me.from_pydata([(cx-w/2,yy,cz-h/2),(cx+w/2,yy,cz-h/2),(cx+w/2,yy,cz+h/2),(cx-w/2,yy,cz+h/2)],[],[(0,1,2,3)]); l=me.uv_layers.new()
    for i,q in enumerate(((0,0),(1,0),(1,1),(0,1))): l.data[i].uv=q
    add('disp',me,decal('m_disp','display.png',emit=2.2,rough=.05))
    # рычаг-полумесяц
    px,pz=9.9,17.45; y0=fy(11,17); out=[]
    for a in np.linspace(75,290,28): out.append((px+1.32*math.cos(math.radians(a)),pz+1.32*math.sin(math.radians(a))))
    out+= bez([(px+.75,pz-1.05),(px+1.7,pz-.72),(px+2.7,pz-1.1),(px+3.45,pz-1.75)],8)
    for a in np.linspace(-120,40,8): out.append((px+3.75+.33*math.cos(math.radians(a)),pz-1.62+.33*math.sin(math.radians(a))))
    out+= bez([(px+3.85,pz-1.0),(px+3.1,pz+.35),(px+1.9,pz+1.1),(px+.7,pz+1.27)],8)
    # рычаг подъёма головы: по refs/02, 10, 19 выступает на 2,5 см, борт по всему контуру хромированный, под ним тёмная ось
    plate('lever',out,2.3,P('skirt',(.86,.86,.87),1,.24)[0],y0-.18,.05,2); cxm,czm=px+1.35,pz-.15; plate('lever_f',[(cxm+(x-cxm)*.965,czm+(z-czm)*.955) for x,z in out],.22,chrome,y0-2.46,.12,6); lathe('lever_axis',[(0,-.4),(.95,-.4),(.95,.3)],dark,(px,y0,pz),'Y',64)
    lathe('lever_ring',fil([(0,2.4),(.62,2.4),(.7,2.84),(1.0,2.84),(1.08,2.4)],.1),chrome,(px,y0,pz),'Y',96)
    lathe('lever_hole',[(0,2.55),(.62,2.55)],satin,(px,y0,pz),'Y',48)
    # ручка скоростей
    kx,kz=13.0,10.6; y0=fy(kx,kz)
    ringc=P('ringchrome',(.95,.95,.96),1,.13)[0]
    lathe('dial',fil([(4.35,-1.5),(4.35,.80),(4.22,.98),(4.02,.98),(3.92,1.16),(3.1,1.02),(3.0,.5),(0,.5)],.07),ringc,(kx,y0,kz),'Y',256)
    for i in range(116):   # «верёвочка» по краю
        a=2*math.pi*i/116; bpy.ops.mesh.primitive_uv_sphere_add(segments=14,ring_count=9,radius=1,location=(kx+4.12*math.cos(a),y0-1.0,kz+4.12*math.sin(a))); o=bpy.context.object; o.name='bead'; o.scale=(.175,.12,.088); o.rotation_euler=(0,-a+.55,0); o.data.materials.append(ringc); bpy.ops.object.shade_smooth()
    me=bpy.data.meshes.new('scale'); vs=[];fs=[];uv=[]; n=128
    for i in range(n):
        a=2*math.pi*i/n
        for rr in (3.12,3.90): vs.append((kx+rr*math.cos(a),y0-(1.02+(rr-3.1)/.82*.14)-.045,kz+rr*math.sin(a))); uv.append((.5+rr*math.cos(a)/8.46,.5+rr*math.sin(a)/8.46))
    for i in range(n): j=(i+1)%n; fs.append((2*i,2*i+1,2*j+1,2*j))
    me.from_pydata(vs,[],fs); l=me.uv_layers.new()
    for lp in me.loops: l.data[lp.index].uv=uv[lp.vertex_index]
    add('scale',me,decal('m_scale','dial.png',rough=.4,col=(.004,.004,.004)))
    # синее кольцо подсветки вокруг ручки
    gl_=P('m_glow',(.01,.01,.02),0,.3)[3]; gl_.inputs['Emission Color'].default_value=(.045,.06,1,1); gl_.inputs['Emission Strength'].default_value=0
    lathe('glow',fil([(2.95,.52),(2.95,1.10),(3.08,1.12),(3.12,1.0)],.04),bpy.data.materials['m_glow'],(kx,y0,kz),'Y',192)
    lathe('collar',fil([(2.93,.5),(2.93,1.30),(2.62,1.42)],.06),ringc,(kx,y0,kz),'Y',192)
    T=108; ns=8; hs=[(1.30,.0),(1.42,1),(4.12,1),(4.30,.55),(4.40,.0)]; R=[]   # 108 трапециевидных зубцов
    for h,k in hs:
        q=[]
        for i in range(T*ns):
            f=(i%ns)/ns; t=max(0,min(1,(abs(f-.5)-.12)/.22)); rr=2.60+.27*(1-t)*k; a=2*math.pi*i/(T*ns); q.append((kx+rr*math.cos(a),y0-h,kz+rr*math.sin(a)))
        R.append(q)
    n=T*ns; fs=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(hs)-1) for j in range(n)]
    me=bpy.data.meshes.new('knob'); me.from_pydata([p for q in R for p in q],[],fs); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); kn=add('knob',me,chrome); me.set_sharp_from_angle(angle=math.radians(22))
    # торец: круговая шлифовка (веер бликов)
    cap,N,L,b=P('cap',(.80,.80,.81),1,.24,Anisotropic=.92); g=N.new('ShaderNodeTexCoord'); v=N.new('ShaderNodeVectorMath'); v.operation='LENGTH'; L.new(g.outputs['Object'],v.inputs[0]); n=N.new('ShaderNodeTexNoise'); n.noise_dimensions='1D'; n.inputs['Scale'].default_value=55; n.inputs['Detail'].default_value=2; L.new(v.outputs['Value'],n.inputs['W']); q=N.new('ShaderNodeMapRange'); q.inputs[3].default_value=.13; q.inputs[4].default_value=.36; L.new(n.outputs[0],q.inputs[0]); L.new(q.outputs[0],b.inputs['Roughness']); tg=N.new('ShaderNodeTangent'); tg.direction_type='RADIAL'; tg.axis='Y'; L.new(tg.outputs[0],b.inputs['Tangent'])
    co=lathe('knob_cap',[(0,0),(.4,0),(1.4,0),(2.3,0),(2.52,0),(2.6,-.06)],cap,(0,0,0),'Y',256); co.location=(kx,y0-4.42,kz)
    plate('mark',[(kx-.17,kz+2.1),(kx,kz+1.62),(kx+.17,kz+2.1),(kx,kz+2.58)],.012,P('mk',(.03,.03,.03),0,.4)[0],y0-4.42,.004,1)
    piv=bpy.data.objects.new('piv_knob',None); bpy.context.scene.collection.objects.link(piv); piv.location=(kx,y0,kz)
    # узел под головой
    lathe('hub',fil([(0,28.6),(6.6,28.6),(6.9,29.0),(7.1,31.6)],.3),G,(BX,0,0))
    lathe('hub_ring',fil([(5,27.7),(6.7,27.7),(6.75,28.7),(5,28.7)],.12),dark,(BX,0,0))
    # чаша
    R=13.0; pr=[]
    for t in np.linspace(0,1,60):
        a=t*math.pi/2; e=2.25; pr.append((6.3+(R-6.3)*math.sin(a)**(2/e),8.4+12.6*(1-math.cos(a)**(2/e))))
    pr=[(0,8.35),(6.0,8.35)]+pr+[(R+.03,24),(R+.05,27.1)]
    lathe('bowl',pr,steel,(BX,0,0),n=256); lathe('bowl_in',[(max(r-.12,0),h+.12) for r,h in pr],inner,(BX,0,0),n=256)
    tube('rim',[(BX+(R+.1)*math.cos(a),(R+.1)*math.sin(a),27.15) for a in np.linspace(0,2*math.pi,257)[:-1]],.2,steel,True)
    lathe('foot',fil([(6.9,5.75),(6.9,8.1),(6.3,8.6)],.2),dark,(BX,0,0))
    for s in (-1,1):   # две горизонтальные ручки под ободом
        hw=math.radians(36); zc=24.0; ax=s*math.pi/2; q=[]
        for u in np.linspace(-1,1,41):
            a=ax+hw*u*.97; rr=R+.45+3.1*(1-abs(u)**3.2)**.62; q.append((BX+rr*math.cos(a),rr*math.sin(a),zc))
        tube('handle',q,.46,steel,res=12)
        for e in (-1,1):   # пластина с 4 заклёпками
            a=ax+e*(hw+.035); vs=[];fs=[]; na=8; hz=.85; ha=.075
            ring=rr2(0,0,2*ha*R,2*hz,.25,5); bm=bmesh.new()
            f=bm.faces.new([bm.verts.new((BX+(R+.07)*math.cos(a+p/R),(R+.07)*math.sin(a+p/R),zc+z)) for p,z in ring]); r=bmesh.ops.extrude_face_region(bm,geom=[f]); c=Vector((math.cos(a),math.sin(a),0))
            for v in r['geom']:
                if isinstance(v,bmesh.types.BMVert): v.co+=c*.16
            bmesh.ops.recalc_face_normals(bm,faces=bm.faces); me=bpy.data.meshes.new('br'); bm.to_mesh(me); bm.free(); add('bracket',me,steel,False)
            for i in (-1,1):
                for j in (-1,1):
                    aa=a+i*.045; bpy.ops.mesh.primitive_uv_sphere_add(radius=.14,segments=20,ring_count=12,location=(BX+(R+.22)*math.cos(aa),(R+.22)*math.sin(aa),zc+j*.5)); o=bpy.context.object; o.data.materials.append(wire); bpy.ops.object.shade_smooth()
    # прозрачный экран с воронкой слева (фото 02, 03, 06)
    if GUARD:
        edge=bpy.data.materials.new('clear_edge'); edge.use_nodes=True; N,L=edge.node_tree.nodes,edge.node_tree.links; N.clear()   # торцы пластика ловят свет
        t=N.new('ShaderNodeBsdfTransparent'); t.inputs[0].default_value=(.80,.83,.88,1); g=N.new('ShaderNodeBsdfGlossy'); g.inputs[0].default_value=(.95,.97,1,1); g.inputs['Roughness'].default_value=.10; x=N.new('ShaderNodeMixShader'); x.inputs[0].default_value=.22; o=N.new('ShaderNodeOutputMaterial'); L.new(t.outputs[0],x.inputs[1]); L.new(g.outputs[0],x.inputs[2]); L.new(x.outputs[0],o.inputs[0])
        lathe('lid',fil([(6.95,29.0),(7.0,28.1),(7.7,28.0),(12.8,27.62),(13.15,27.5)],.3),clear,(BX,0,0),n=256)
        ring=lambda r,z:[(BX+r*math.cos(a),r*math.sin(a),z) for a in np.linspace(0,2*math.pi,257)[:-1]]
        tube('lid_edge',ring(13.2,27.55),.16,edge,True); tube('lid_ring',ring(7.15,28.95),.13,edge,True); tube('lid_ring',ring(7.45,28.05),.09,edge,True)
        # воронка: раструб со скруглёнными углами
        def loop(d,z,k):
            P=[(BX-8.9,4.4-k*.2),(BX-12.6,5.4+d*.5),(BX-15.0-d,6.6+d*.6),(BX-15.7-d,5.2+d*.5),(BX-15.9-d,0),(BX-15.7-d,-5.2-d*.5),(BX-15.0-d,-6.6-d*.6),(BX-12.6,-5.4-d*.5),(BX-8.9,-4.4+k*.2)]
            return [(x,y,z(x)) for x,y,_ in bez([(p[0],p[1],0) for p in P],10)]
        lo=loop(0,lambda x:27.9+max(0,(BX-11.5-x))*.12,0); hi=loop(1.3,lambda x:28.7+min(1,max(0,(BX-8.9-x))/3.2)*2.4,1); n=len(lo)
        me=bpy.data.meshes.new('chute'); me.from_pydata(lo+hi,[],[(i,i+1,n+i+1,n+i) for i in range(n-1)]); add('chute',me,clear)
        me=bpy.data.meshes.new('chute_floor'); me.from_pydata(lo,[],[tuple(range(n))]); add('chute_floor',me,clear,False)
        tube('chute_edge',hi,.13,edge); tube('chute_edge',lo,.09,edge)
        for s in (-1,1):   # белые полупрозрачные защёлки
            a=s*math.pi/2+.35*-s; bpy.ops.mesh.primitive_cube_add(size=1,location=(BX+7.2*math.cos(a),7.2*math.sin(a),28.5)); o=bpy.context.object; o.scale=(2.2,.45,.75); o.rotation_euler[2]=a+math.pi/2; o.data.materials.append(clip); q=o.modifiers.new('b','BEVEL'); q.width=.12; q.segments=3
    # венчик внутри чаши
    lathe('hubw',fil([(0,24.6),(1.1,24.6),(1.1,25.4),(.75,25.8),(.75,28.6)],.1),wire,(BX,0,0),n=64)
    for i in range(6):
        a=math.pi*i/6; pr=bez([(.8,24.7),(3.4,22.4),(4.3,19.6),(3.3,15.5),(1.6,12.2),(0,10.9),(-1.6,12.2),(-3.3,15.5),(-4.3,19.6),(-3.4,22.4),(-.8,24.7)],10)
        tube('w',[(BX+r*math.cos(a),r*math.sin(a),z+.05*i) for r,z in [(p[0],p[1]) for p in pr]],.1,wire,res=4)
    piv=bpy.data.objects.new('piv_whisk',None); bpy.context.scene.collection.objects.link(piv); piv.location=(BX,0,0)
    # панель-защёлка на торце головы: контур, три черты, треугольник
    gr=P('groove',(.001,.001,.001),0,.9,Specular_IOR_Level=0)[0]
    def fx(y,z):
        h=bvh.ray_cast(Vector((-40,y,z)),Vector((1,0,0))); return h[0].x if h[0] else -20.8
    def gl(P,cyc=False,r=.045,n=16): tube('g',[(fx(y,z)+.01,y,z) for y,z in bez(P,n)],r,gr,cyc,3)
    gl([(4.3,40.5),(4.3,35.6),(3.7,34.0),(2.2,33.4),(0,33.35),(-2.2,33.4),(-3.7,34.0),(-4.3,35.6),(-4.3,40.5)])
    for z,w in ((39.4,2.0),(38.7,1.5)): gl([(-w,z),(w,z)],r=.05)
    for a,b_ in (((-.95,37.4),(.95,37.4)),((.95,37.4),(0,35.6)),((0,35.6),(-.95,37.4))): gl([a,b_],r=.05,n=6)
    # резиновые ножки и шнур
    for x,y in ((-14,-5.5),(-14,5.5),(14,-5.5),(14,5.5)): lathe('foot_r',[(0,0),(1.3,0),(1.3,.6)],dark,(x,y,0),n=32)
    tube('cord',bez([(19.5,7.6,3.4),(22,10,2.6),(25,15,.45),(20,26,.38),(4,33,.38),(-12,37,.38),(-16,48,.38),(-15,52,-1),(-15,53,-12)],16),.36,dark)
    bpy.context.view_layer.update()
    for o in list(bpy.data.objects):
        p='piv_knob' if o.name in ('knob','knob_cap','mark') else 'piv_whisk' if o.name=='hubw' or o.name.split('.')[0]=='w' else None
        if p: o.parent=bpy.data.objects[p]; o.matrix_parent_inverse=bpy.data.objects[p].matrix_world.inverted()
    return B
