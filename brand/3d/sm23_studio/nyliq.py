"""Настоящий стеклянный молочник и настоящая жидкость: уровень всегда горизонтален, объём убывает, струя падает по баллистике."""
import math,numpy as np,bpy,bmesh
import ny
from mathutils import Vector,Matrix
from scipy.interpolate import PchipInterpolator
V,un,ez,lerp=ny.V,ny.un,ny.ez,ny.lerp
G=981.0; H=15.0
_p=PchipInterpolator([0,.5,1.5,3.5,5.5,8,10.5,12.5,14,15],[3.9,4.55,4.95,5.25,5.3,4.85,4.15,3.95,4.15,4.45])
def shape(r,a,z,off=0):
    """носик: край вытянут вперёд (+x) и чуть опущен"""
    k=max(0,(z-10.5)/4.5)**2; w=math.exp(-(a/.42)**2); r2=r-off+1.75*k*w-.07*k*math.exp(-((abs(a)-.85)/.35)**2); return r2*math.cos(a),r2*math.sin(a),z-.55*k*w
LIP=V(*shape(float(_p(H)),0,H,.12))
def surf(off,zs,na=144,close=True):
    vs=[];fs=[]
    for z in zs:
        for i in range(na): a=-math.pi+2*math.pi*i/na; vs.append(shape(float(_p(z)),a,z,off))
    n=len(zs)
    for j in range(n-1):
        for i in range(na): b=(i+1)%na; fs.append((j*na+i,j*na+b,(j+1)*na+b,(j+1)*na+i))
    if close: vs.append((0,0,zs[0])); c=len(vs)-1; fs+=[(c,(i+1)%na,i) for i in range(na)]
    return vs,fs,na,n
def mats():
    m=bpy.data.materials.new('thinglass'); m.use_nodes=True; N,K=m.node_tree.nodes,m.node_tree.links; N.clear(); t=N.new('ShaderNodeBsdfTransparent'); t.inputs[0].default_value=(.965,.98,.975,1); g=N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.02; f=N.new('ShaderNodeFresnel'); f.inputs[0].default_value=1.52; a=N.new('ShaderNodeMath'); a.operation='MULTIPLY_ADD'; a.inputs[1].default_value=.55; a.inputs[2].default_value=.02; x=N.new('ShaderNodeMixShader'); o=N.new('ShaderNodeOutputMaterial'); K.new(f.outputs[0],a.inputs[0]); K.new(a.outputs[0],x.inputs[0]); K.new(t.outputs[0],x.inputs[1]); K.new(g.outputs[0],x.inputs[2]); K.new(x.outputs[0],o.inputs[0]); ny.MT['tglass']=m
    c,N,K,b=ny.model.P('milkreal',(.86,.80,.69),0,.22,Specular_IOR_Level=.45,Subsurface_Weight=.35,Subsurface_Scale=.6); ny.MT['milk']=c
PTS=None
def build():
    """заменяет старый кувшин"""
    global PTS
    mats(); J=ny.SET['jug']
    for o in list(J.children)+[J]:
        for k in ny.SET.values():
            if isinstance(k,list) and any(isinstance(q,bpy.types.Object) and q==o for q in k): k[:]=[q for q in k if q!=o]
        bpy.data.objects.remove(o)
    zs=np.concatenate([np.linspace(0,1.5,7),np.linspace(1.9,H,46)]); vo,fo,na,n=surf(0,zs); vi,fi,_,_=surf(.26,np.maximum(zs,.55)); k=len(vo); vs=vo+vi; fs=fo+[tuple(k+q for q in f[::-1]) for f in fi]; t=(n-1)*na
    # скруглённый край
    r0=len(vs)
    for i in range(na): a,b=np.array(vo[t+i]),np.array(vi[t+i]); vs.append(tuple((a+b)/2+V(0,0,.13)))
    for i in range(na): b=(i+1)%na; fs+=[(t+i,t+b,r0+b,r0+i),(r0+i,r0+b,k+t+b,k+t+i)]
    me=bpy.data.meshes.new('jug'); me.from_pydata(vs,[],fs); o=ny.model.add('jug',me,ny.MT['tglass']); ny.SET['jug']=o; ny.SET['_jug']=[o]
    g=np.random.default_rng(1); P=[]
    while len(P)<6000:
        x,y,z=g.uniform(-5.4,6.5),g.uniform(-5.4,5.4),g.uniform(.6,H); a=math.atan2(y,x); q=shape(float(_p(z)),a,z,.3)
        if math.hypot(x,y)<math.hypot(q[0],q[1]): P.append((x,y,z))
    PTS=np.array(P)
def fill_level(M,fill):
    R=np.array(M); z=PTS@R[2,:3]+R[2,3]; return float(np.quantile(z,min(.999,max(.001,fill))))
def frac(M,lev): R=np.array(M); return float((PTS@R[2,:3]+R[2,3]<lev).mean())
def milk(M,lev,t,flow):
    """объём молока в кувшине, срезанный горизонтальной поверхностью с лёгкой волной"""
    zs=np.linspace(.62,H-.1,60); vs,fs,na,n=surf(.275,zs); bm=bmesh.new(); vv=[bm.verts.new(M@Vector(v)) for v in vs]; [bm.faces.new([vv[i] for i in f]) for f in fs]; top=(n-1)*na; bm.faces.new([vv[top+i] for i in range(na)])
    r=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,lev),plane_no=(0,0,1),clear_outer=True); ed=[e for e in r['geom_cut'] if isinstance(e,bmesh.types.BMEdge)]
    if ed: bmesh.ops.triangle_fill(bm,edges=ed,use_beauty=True)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces); me=bpy.data.meshes.new('milk'); bm.to_mesh(me); bm.free(); o=ny.dyn(ny.model.add('milk',me,ny.MT['milk'])); me.set_sharp_from_angle(angle=math.radians(40)); return o
def stream(lip,dh,t,ton,toff,land,q=.62,v0=36.):
    """частицы, вышедшие между ton и toff; land = высота приёмника"""
    drop=lip[2]-land; vz0=10.; T=(-vz0+math.sqrt(vz0**2+2*G*drop))/G; a,b=max(0,t-toff),min(T,t-ton)
    if b<=a+.004: return None
    ss=np.linspace(a,b,54); side=V(-dh[1],dh[0],0); na=28; vs=[];fs=[]
    for i,s in enumerate(ss):
        c=lip+dh*v0*s-V(0,0,vz0*s+.5*G*s*s); vel=dh*v0-V(0,0,vz0+G*s); sp=np.linalg.norm(vel); d=vel/sp; nn=un(np.cross(side,d)); e=t-s   # e = время вылета: рябь едет вместе с жидкостью
        r=q*math.sqrt(37.4/sp); fl=math.exp(-s/.022); wob=1+.07*math.sin(e*71)+.05*math.sin(e*113+1)+.04*math.sin(e*41+2); end=1.0
        if a>0: end=min(1,((s-a)/.018+.03)**.5)
        if b<T-1e-6: end*=min(1,((b-s)/.012+.03)**.5)*(1+.35*math.exp(-((b-s-.012)/.012)**2))
        ra,rb=r*(1+.95*fl)*wob*end,r*(1-.42*fl)*(2-wob)*end; c=c+side*(.05*math.sin(e*37))*(s/T)
        for k in range(na): w=2*math.pi*k/na; vs.append(tuple(c+side*ra*math.cos(w)+nn*rb*math.sin(w)))
    n=len(ss)
    for j in range(n-1):
        for k in range(na): m=(k+1)%na; fs.append((j*na+k,j*na+m,(j+1)*na+m,(j+1)*na+k))
    fs+=[tuple(range(na))[::-1],tuple((n-1)*na+k for k in range(na))]; me=bpy.data.meshes.new('stream'); me.from_pydata(vs,[],fs); ny.dyn(ny.model.add('stream',me,ny.MT['milk'])); return lip+dh*v0*T-V(0,0,drop) if b>=T-1e-6 else None
