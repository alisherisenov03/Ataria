"""«Лента»: одна красная атласная лента обходит комбайн и завязывается бантом. Единое действие, четыре плана, 24 к/с.
python3 lenta.py still ПЛАН:КАДР[,..] ПРЕФ W SPP | anim DIR W SPP N K [ПЛАН,..]"""
import sys,os,math,random,numpy as np
import live as l, scene, model, bpy
from mathutils import Vector
from skimage.measure import find_contours
from scipy.spatial import ConvexHull
from scipy.ndimage import gaussian_filter1d as gf
lerp,ez=l.lerp,l.ez; V=lambda *a:np.array(a,float)
SH=[('l1',92),('l2',80),('l3',84),('l4',132)]; X0=7.4; ZT=42.35; HW=1.25
R={}; DYN=[]
def path(pts,off,n=420):
    """натянутая линия вокруг корпуса, равный шаг"""
    pts=np.vstack([pts,pts[:1]]); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]; u=np.linspace(0,d[-1],n,endpoint=False); q=np.c_[np.interp(u,d,pts[:,0]),np.interp(u,d,pts[:,1])]; q=gf(q,2.2,axis=0,mode='wrap'); t=np.roll(q,-1,0)-np.roll(q,1,0); t/=np.linalg.norm(t,axis=1)[:,None]; nn=np.c_[t[:,1],-t[:,0]]
    if ((q-q.mean(0))*nn).sum()<0: nn=-nn
    return q+nn*off
def build():
    l.build(); m=model.P('satin',(.17,.0022,.007),0,.40,Specular_IOR_Level=.42)[0]; b=m.node_tree.nodes['Principled BSDF']
    for k,v in (('Sheen Weight',.12),('Sheen Roughness',.35),('Anisotropic',.65),('Coat Weight',.05),('Coat Roughness',.3)):
        if k in b.inputs: b.inputs[k].default_value=v
    N,K=m.node_tree.nodes,m.node_tree.links; w=N.new('ShaderNodeTexWave'); w.bands_direction='X'; w.inputs['Scale'].default_value=60; w.inputs['Distortion'].default_value=.6; uv=N.new('ShaderNodeUVMap'); K.new(uv.outputs[0],w.inputs[0]); bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.05; bp.inputs['Distance'].default_value=.02; K.new(w.outputs['Fac'],bp.inputs['Height']); K.new(bp.outputs[0],b.inputs['Normal']); R['m']=m
    h=.12; ys=np.arange(-13,13,h); zs=np.arange(-.5,45,h); yy,zz=np.meshgrid(ys,zs,indexing='ij'); f=model.sdf(np.full_like(yy,X0),yy,zz); c=max(find_contours(f,0),key=len)*h+[ys[0],zs[0]]; H=c[ConvexHull(c).vertices]; p=path(H,.26); i=np.argmin(np.abs(p[:,0]+8)+np.abs(p[:,1]-.6)*3); p=np.roll(p,-i,0); p=p if p[30,1]>p[0,1] else np.roll(p[::-1],1,0)
    R['a']=np.c_[np.full(len(p),X0),p]; k=np.argmax(p[:,1]-np.abs(p[:,0])*.05); R['ka']=k
    xs=np.arange(-24,24,h); xx,zz=np.meshgrid(xs,zs,indexing='ij'); f=model.sdf(xx,np.zeros_like(xx),zz); f=np.where(zz<19,f,f); c=max(find_contours(f,0),key=len)*h+[xs[0],zs[0]]; H=c[ConvexHull(c).vertices]; p=path(H,.34); i=np.argmin(np.abs(p[:,0]-20)+np.abs(p[:,1]-.8)*3); p=np.roll(p,-i,0); p=p if p[40,1]>p[0,1] else np.roll(p[::-1],1,0)
    e=np.where((p[:,0]<0)&(p[:,1]<37.6))[0][0]; p=p[:e]; tail=np.array([[p[-1,0]+.5*j*.5,37.6-1.1*math.sin(min(1,j/3)*1.5)] for j in range(1,7)]); p=np.vstack([p,tail]); R['b']=np.c_[p[:,0],np.zeros(len(p)),p[:,1]]
    R['len']=[float(np.linalg.norm(np.diff(R[k],axis=0),axis=1).sum()) for k in 'ab']; print('лента',R['len'],k)
    import room; R['bk']=[]; rg=random.Random(11)
    for j in range(3):   # гирлянда далеко за комбайном: мягкие тёплые огни
        g=room.glow(f'bok{j}',((1,.50,.17),(1,.66,.34),(1,.42,.12))[j],(8,6,9)[j]); vs=[V(rg.uniform(-190,190),rg.uniform(170,250),0) for _ in range(20)]
        for v in vs:
            bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=8,radius=rg.uniform(.7,1.25),location=(v[0],v[1],48+34*math.sin(v[0]*.028+j*1.9)+rg.uniform(-9,9)+j*22)); o=bpy.context.object; o.data.materials.append(g); o.name='bok'; o.visible_glossy=False; o.visible_diffuse=False; R['bk'].append(o)
    fl=model.P('flake',(.9,.92,.95),0,.8)[0]; e=fl.node_tree.nodes['Principled BSDF']; e.inputs['Emission Color'].default_value=(1,.93,.84,1); e.inputs['Emission Strength'].default_value=.25; R['fl']=fl
def strip(P,W,name='lt',nx=10,th=.05,curl=0.):
    """полоса ткани вдоль P с шириной W[i] (вектор полуширины)"""
    P,W=np.asarray(P,float),np.asarray(W,float); n=len(P)
    if n<3: return
    T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]+1e-9; Nn=np.cross(T,W); Nn/=np.linalg.norm(Nn,axis=1)[:,None]+1e-9; u=np.linspace(-1,1,nx); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; vs=[];uv=[]
    for sd in (1,):
        for j in range(n): vs+= [tuple(P[j]+W[j]*a+Nn[j]*(sd*th/2*(1-a**8)+curl*(1-a*a)+.03*math.sin(a*2.3+s[j]*.35))) for a in u]; uv+=[((a+1)/2,s[j]*.4) for a in u]
    F=[]
    for q in (0,):
        o=q*n*nx
        for j in range(n-1):
            for i in range(nx-1): a=o+j*nx+i; F.append((a,a+1,a+nx+1,a+nx) if q==0 else (a,a+nx,a+nx+1,a+1))
    me=bpy.data.meshes.new(name); me.from_pydata(vs,[],F); U=me.uv_layers.new(); idx=np.empty(len(me.loops),int); me.loops.foreach_get('vertex_index',idx); U.data.foreach_set('uv',np.array(uv)[idx].ravel()); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.update(); ob=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(ob); me.materials.append(R['m']); DYN.append(ob); return ob
def band(k,d,t):
    """лента k пройдена на d см; свободный кончик отходит от корпуса и колышется"""
    P=R[k]; s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; L=s[-1]; d=min(d,L)
    if d<.6: return
    u=np.linspace(max(0,0),d,max(6,int(d/.22))); q=np.c_[[np.interp(u,s,P[:,i]) for i in range(3)]].T; W=np.tile(V(1,0,0) if k=='a' else V(0,1,0),(len(q),1))*HW; T=np.gradient(q,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; N=np.cross(W/HW,T); c=V(X0,0,21) if k=='a' else V(0,0,21); N*=np.sign(((q-c)*N).sum(1))[:,None]
    fr=1-ez((d-L+6)/6); a=np.clip((u-d+9)/9,0,1)*fr; q=q+N*(a**2*3.2*(1+.25*math.sin(t*3.1))+a*.5*np.sin(u*.9-t*9))[:,None]+W*(a**2*.35*np.sin(t*2.3+u*.3))[:,None]
    tw=(a**2*.55*np.sin(t*2.7+u*.25))[:,None]; W=W*np.cos(tw)+N*HW*np.sin(tw); strip(q,W,'band'+k,curl=.05)
def bow(k,t):
    """бант: две петли и два хвоста раскрываются из узла, k 0..1"""
    if k<=0: return
    c=V(X0,0,ZT+.35); K=ez(k)
    for sg,sz,yw,up in ((-1,1,.10,0),(1,1,.10,0),(-1,.72,.95,1.0),(1,.72,-.80,1.0)):
        ps=[];ws=[]; cy,sy=math.cos(yw),math.sin(yw)*sg
        for u in np.linspace(0,1,72):   # петля-капля: вышла из узла, поднялась дугой, вернулась
            a=2*math.pi*u; m_=math.sin(math.pi*u); x=10.6*sz*K*m_**1.15; z=(3.3*sz*math.sin(a)*m_**.35+(2.9+up)*m_)*K**.7; g=.34+.70*m_**.55; ps.append(c+V(sg*x*cy,x*sy*sg-.4*sg*m_,.35+z)); ws.append(V(-sy*.9,cy,.10*sg*math.cos(a))*HW*1.62*g)
        strip(ps,ws,'loop',12,.05,.16)
    for sg in (-1,1):
        E=ez((k-.25)/.75); n=40; ps=[];ws=[]
        for u in np.linspace(0,1,n):
            L=13.5*E*u; x=sg*(L*.62); y=-(L*.50)-.0*sg; z=.5+1.3*math.sin(u*3.0+sg)*E*(1-u*.4)
            yb=y; drop=max(0,-yb-7.6); z-=drop*drop*.23+ .0; ps.append(c+V(x*.75,yb*.98,z)); ws.append(V(.62,sg*.78,.22*math.sin(u*5+sg))*HW*1.15*(.35+.65*min(1,u*3.5)))
        strip(ps,ws,'tail',10,.05,.06)
    kn=[];kw=[]
    for u in np.linspace(0,2*math.pi,40): kn.append(c+V(1.25*math.cos(u)*.9,.0,.75+1.05*math.sin(u))); kw.append(V(0,1,0)*HW*.82)
    strip(kn,kw,'knot',10,.05,.12)
SN=[(random.Random(i).uniform(-62,62),random.Random(i+900).uniform(-95,60),random.Random(i+1800).uniform(0,1),random.Random(i+2700).uniform(.12,.34)) for i in range(230)]
def snow(t,a=1.0):
    if a<=0: return
    vs=[];F=[]; ph=(1+5**.5)/2; ic=[(-1,ph,0),(1,ph,0),(-1,-ph,0),(1,-ph,0),(0,-1,ph),(0,1,ph),(0,-1,-ph),(0,1,-ph),(ph,0,-1),(ph,0,1),(-ph,0,-1),(-ph,0,1)]; fc=[(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
    for i,(x,y,z,r) in enumerate(SN):
        if i/len(SN)>a: continue
        zz=(z*95-t*(7+30*r))%95-3; xx=x+1.8*math.sin(t*.8+i); yy=y+1.2*math.cos(t*.6+i*1.7)
        if abs(xx+.5)<23 and abs(yy)<14 and zz<46: continue
        o=len(vs); vs+=[(xx+a_*r*.5,yy+b_*r*.5,zz+c_*r*.5) for a_,b_,c_ in ic]; F+=[(p+o,q+o,s+o) for p,q,s in fc]
    me=bpy.data.meshes.new('sn'); me.from_pydata(vs,[],F); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.materials.append(R['fl']); o=bpy.data.objects.new('sn',me); bpy.context.scene.collection.objects.link(o); DYN.append(o)
def pose(s,f):
    for o in DYN:
        me=o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    DYN.clear(); [setattr(o,'hide_render',s=='l1') for o in R['bk']]; n=dict(SH)[s]; t=f/(n-1); e=.6*t+.4*ez(t); T=f/24; LA,LB=R['len']; S=l.S
    if s=='l1':   # ручка: лента поднимается мимо, загораются кольцо и экран
        l.LEN['dial']=n; l.pose('dial',f); at=(lerp(11.4,11.0,e),-11,lerp(10.6,19.5,e)); h=math.radians(lerp(-60,-72,e)); r=lerp(50,68,e); l.cam(f,(at[0]+r*math.cos(h),at[1]+r*math.sin(h),at[2]+lerp(5,7,e)),at,85,(lerp(12.6,11.5,e),-12.4,lerp(11,17,e)),lerp(5,7,e),.6); band('a',lerp(3,37,ez((f-6)/(n-10))*.6+.4*max(0,min(1,(f-6)/(n-10)))),T)
        S('rimR',(95,50,45),(5,0,20),130000,l.GOLD,16,120)
    elif s=='l2':   # имя: лента проходит рядом и уходит наверх
        l.LEN['logo']=n; l.pose('logo',f); at=(lerp(1.6,2.6,e),-8.8,lerp(34.6,37.6,e)); h=math.radians(lerp(-112,-97,e)); r=lerp(62,68,e); l.cam(f,(at[0]+r*math.cos(h),at[1]+r*math.sin(h),at[2]+lerp(3,13,e)),at,85,(1.2,-8.8,36.4),lerp(5.5,7,e),.6); band('a',lerp(33,64,.5*t+.5*ez(t)),T+4); l.glow(at,(at[0],-r,40),(-.10,.30),.40,.40); l.em('m_disp',1.5); l.em('m_glow',2.0)
        S('top',(-6,12,120),(-2,0,38),76000,(1,.92,.80),90,40,120); S('sweep',(lerp(-60,45,t),-80,72),(2,-8.8,37),62000,(1,.94,.86),10,90,95); S('rimR',(80,60,60),(4,0,38),60000,l.WARM,16,90)
        S('rimL',(-95,40,60),(-6,0,36),90000,l.GOLD,16,110); S('key',(-60,-95,52),(-1,-8,36),50000,(1,.96,.92),40,110)
    elif s=='l3':   # сверху: вторая лента навстречу и бант
        l.show('mixer'); at=(lerp(4.5,7.2,e),-1,lerp(40.5,42.4,e)); h=math.radians(lerp(-104,-80,e)); r=lerp(120,106,e); el=math.radians(lerp(33,27,e)); l.cam(f,(at[0]+r*math.cos(el)*math.cos(h),at[1]+r*math.cos(el)*math.sin(h),at[2]+r*math.sin(el)),at,85,(X0,-3,43.5),6.5,.6); l.glow(at,(at[0]-.2*r,-r,75),(-.05,.10),.42,.34)
        S('rimL',(-95,60,72),(0,0,38),170000,(1,.80,.56),18,100); S('rimR',(98,62,70),(0,0,38),170000,l.WARM,18,100); S('top',(0,6,135),(0,0,40),90000,(1,.93,.84),100,40,120); S('key',(-95,-100,92),(0,-6,38),110000,(1,.96,.92),40,120); S('fill',(105,-90,60),(6,0,36),52000,(.90,.95,1),30,120); S('sweep',(lerp(-95,95,t),-95,94),(4,-4,40),80000,(1,.95,.88),10,120,100); S('wall',(0,0,-500),at,0)
        band('a',LA,T); band('b',lerp(26,LB,ez((f-2)/40)),T+7); bow(max(0,min(1,(f-36)/34)),T); l.em('m_disp',1.5); l.em('m_glow',2.0); snow(T+7,.6)
    else:   # весь комбайн с бантом, снег, имя
        l.LEN['hero']=n; l.pose('hero',f); u=ez(t*1.05); h=math.radians(lerp(-72,-95,u)); r=lerp(212,240,u); at=(lerp(2,-.3,u),-1,lerp(34,35,u)); l.cam(f,(r*math.cos(h),r*math.sin(h),lerp(60,50,u)),at,85,(5,-10,30),2.7,.6); l.glow(at,(at[0]+r*math.cos(h),r*math.sin(h),44),(0,.02),.30,.25); band('a',LA,T); band('b',LB,T); bow(1,T); snow(T+10,1); l.BN['tent'].inputs[1].default_value=3.2*l.TENT; l.BN['rx'].inputs[1].default_value=900; l.O['piv_whisk'].rotation_euler[2]=0
        for q in l.O:
            if q.name.split('.')[0]=='w': q.rotation_euler[2]=0
    l.O['piv_knob'].rotation_euler[1]=math.radians(80) if s!='l1' else l.O['piv_knob'].rotation_euler[1]
def main():
    M=sys.argv; st=M[1]=='still'; build(); w,spp=int(M[4 if st else 3]),int(M[5 if st else 4]); scene.cfg(l.sc,w,spp); Y=l.sc.cycles; Y.max_bounces=6; Y.diffuse_bounces=1; RR=l.sc.render; RR.use_motion_blur=False; RR.use_persistent_data=False
    J=[]
    if st: J=[(s,int(f),os.path.abspath(f'{M[3]}_{s}_{f}.png')) for s,f in (q.split(':') for q in M[2].split(','))]
    else:
        os.makedirs(M[2],exist_ok=True); N,k=int(M[5]),int(M[6]); on=M[7].split(',') if len(M)>7 else None; J=[(s,f,os.path.abspath(f'{M[2]}/{s}_{f:04d}.png')) for s,n in SH if not on or s in on for f in range(0,n,int(os.environ.get('STEP','1')))][k::N]
    for s,f,o in J:
        if not st and os.path.exists(o): continue
        pose(s,f); RR.filepath=o; bpy.ops.render.render(write_still=True)
if __name__=='__main__': main()
