"""Дисплей, ручка скоростей и краска корпуса по фото 07, 08, 24, 25 (заменяют упрощённые детали из model.py)."""
from kit import *
CX,CZ,KX,KZ=13.45,27.1,13.0,10.6
def nodes(name): m=bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes=True; return m,m.node_tree.nodes,m.node_tree.links
def nd(N,t,ins=None,**k):
    n=N.new('ShaderNode'+t)
    for a,v in k.items(): setattr(n,a,v)
    for a,v in (ins or {}).items(): n.inputs[a].default_value=v
    return n
def rng(N,L,src,a,b,lo,hi,smooth=False):
    r=nd(N,'MapRange',{1:a,2:b,3:lo,4:hi}); r.interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR'; L.new(src,r.inputs[0]); return r.outputs[0]
def paint():
    """матовая порошковая краска: мелкое зерно, металлическая искра, шагрень; вдали зерно гасится, чтобы не рябило"""
    m,N,L=nodes('graphite'); N.clear(); o=nd(N,'OutputMaterial'); b=nd(N,'BsdfPrincipled',{'Metallic':.48,'Specular IOR Level':.5}); L.new(b.outputs[0],o.inputs[0])
    g=nd(N,'NewGeometry').outputs['Position']; cd=nd(N,'CameraData').outputs['View Distance']; near=rng(N,L,cd,38,130,1,.0,True)
    n=nd(N,'TexNoise',{'Scale':30,'Detail':2.5,'Roughness':.62}); L.new(g,n.inputs[0]); pe=nd(N,'TexNoise',{'Scale':5.5,'Detail':1}); L.new(g,pe.inputs[0])
    s1=nd(N,'Math',operation='MULTIPLY'); L.new(near,s1.inputs[0]); s1.inputs[1].default_value=.55
    b1=nd(N,'Bump',{'Distance':.006}); L.new(pe.outputs[0],b1.inputs['Height']); b1.inputs['Strength'].default_value=.35
    b2=nd(N,'Bump',{'Distance':.0065}); L.new(s1.outputs[0],b2.inputs['Strength']); L.new(n.outputs[0],b2.inputs['Height']); L.new(b1.outputs[0],b2.inputs['Normal'])
    v=nd(N,'TexVoronoi',{'Scale':48}); L.new(g,v.inputs['Vector']); sp=nd(N,'SeparateColor'); L.new(v.outputs['Color'],sp.inputs[0])
    fl=rng(N,L,sp.outputs[0],.80,1,0,1); f2=nd(N,'Math',operation='MULTIPLY'); L.new(fl,f2.inputs[0]); L.new(near,f2.inputs[1])
    x=nd(N,'Mix',data_type='RGBA'); L.new(f2.outputs[0],x.inputs[0]); x.inputs[6].default_value=(.0300,.0292,.0284,1); x.inputs[7].default_value=(.066,.063,.060,1); 
    # зерно покрупнее для общих планов: на макро уступает мелкому, поэтому мат виден с любого расстояния
    far=rng(N,L,cd,45,125,.0,1,True); q=nd(N,'TexNoise',{'Scale':7.5,'Detail':3,'Roughness':.72}); L.new(g,q.inputs[0]); k=rng(N,L,q.outputs[0],.34,.66,.74,1.30); mk=nd(N,'Mix',data_type='FLOAT'); L.new(far,mk.inputs[0]); mk.inputs[2].default_value=1; L.new(k,mk.inputs[3]); vm=nd(N,'VectorMath',operation='SCALE'); L.new(x.outputs[2],vm.inputs[0]); L.new(mk.outputs[0],vm.inputs[3]); L.new(vm.outputs[0],b.inputs['Base Color'])
    s2=nd(N,'Math',operation='MULTIPLY'); L.new(far,s2.inputs[0]); s2.inputs[1].default_value=.42; b3=nd(N,'Bump',{'Distance':.022}); L.new(s2.outputs[0],b3.inputs['Strength']); L.new(q.outputs[0],b3.inputs['Height']); L.new(b2.outputs[0],b3.inputs['Normal']); L.new(b3.outputs[0],b.inputs['Normal'])
    r=nd(N,'TexNoise',{'Scale':.4,'Detail':4}); L.new(g,r.inputs[0]); L.new(rng(N,L,r.outputs[0],.3,.7,.43,.49),b.inputs['Roughness'])
def loft(name,prof,m,loc,n=14):
    """рамка: контуры со скруглением (ширина,высота,радиус,вынос) -> гладкая поверхность"""
    R=[[(x,-z,y) for x,y in rr2(0,0,w,h,r,n)] for w,h,r,z in prof]; k=len(R[0]); vs=[(p[0]+loc[0],p[1]+loc[1],p[2]+loc[2]) for q in R for p in q]
    me=bpy.data.meshes.new(name); me.from_pydata(vs,[],[(j*k+i,j*k+(i+1)%k,(j+1)*k+(i+1)%k,(j+1)*k+i) for j in range(len(R)-1) for i in range(k)]); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); o=M.add(name,me,m); me.set_sharp_from_angle(angle=math.radians(40)); return o
def display():
    D=bpy.data.objects; q=D['disp_back']; y0=min((q.matrix_world@v.co).y for v in q.data.vertices)+.62
    for a in ('disp_back','disp_glass','disp'): D.remove(D[a])
    # рамка: серебристая краска с искрой, фаска наружу и скос внутрь
    m,N,L=nodes('bezel'); b=N['Principled BSDF']; b.inputs['Metallic'].default_value=.85; b.inputs['Base Color'].default_value=(.56,.57,.585,1); g=nd(N,'NewGeometry').outputs['Position']; v=nd(N,'TexVoronoi',{'Scale':30}); L.new(g,v.inputs['Vector']); sp=nd(N,'SeparateColor'); L.new(v.outputs['Color'],sp.inputs[0]); L.new(rng(N,L,sp.outputs[0],0,1,.36,.50),b.inputs['Roughness'])
    n=nd(N,'TexNoise',{'Scale':24,'Detail':2}); L.new(g,n.inputs[0]); bp=nd(N,'Bump',{'Strength':.35,'Distance':.006}); L.new(n.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],b.inputs['Normal'])
    pr=[(0,-.6),(0,.30),(.015,.40),(.06,.49),(.13,.555),(.22,.595),(.32,.61),(.40,.605),(.455,.585),(.50,.54),(.525,.47),(.535,.38),(.54,-.35)]
    loft('disp_back',[(7.15-2*d,5.5-2*d,max(1.15-d*.95,.6),h) for d,h in pr],m,(CX,y0,CZ))
    # стекло: дымчатое, глянцевое, чуть утоплено; следы касаний видны только в блике
    m,N,L=nodes('glassblk'); N.clear(); o=nd(N,'OutputMaterial'); x=nd(N,'MixShader'); t=nd(N,'BsdfTransparent',{0:(.80,.81,.84,1)}); gl=nd(N,'BsdfGlossy',{0:(1,1,1,1)}); fr=nd(N,'Fresnel',{0:1.5}); sc=nd(N,'Math',operation='MULTIPLY',name='near'); sc.name='near'; sc.inputs[1].default_value=1; L.new(fr.outputs[0],sc.inputs[0]); L.new(sc.outputs[0],x.inputs[0]); L.new(t.outputs[0],x.inputs[1]); L.new(gl.outputs[0],x.inputs[2]); L.new(x.outputs[0],o.inputs[0])
    g=nd(N,'NewGeometry').outputs['Position']; n=nd(N,'TexNoise',{'Scale':1.1,'Detail':5,'Distortion':.8}); L.new(g,n.inputs[0]); L.new(rng(N,L,n.outputs[0],.45,.70,.015,.13,True),gl.inputs['Roughness'])
    place(ext('disp_glass',[rr2(0,0,6.02,4.38,.58,12)],.10,m,.03,3),(CX,y0-.36,CZ),'-Y')
    # матрица под стеклом: печать + свечение, цифры ярче фона
    m,N,L=nodes('m_disp'); N.clear(); o=nd(N,'OutputMaterial'); b=nd(N,'BsdfPrincipled',{'Roughness':.35,'Specular IOR Level':.25}); L.new(b.outputs[0],o.inputs[0]); T=[]
    for f in ('disp_emit','disp_mask','disp_print'):
        i=nd(N,'TexImage'); i.image=bpy.data.images.load(M.D+f'/tex/{f}.png'); i.extension='EXTEND'; i.interpolation='Cubic'; T.append(i)
    T[1].image.colorspace_settings.name='Non-Color'; L.new(T[0].outputs[0],b.inputs['Emission Color']); L.new(T[2].outputs[0],b.inputs['Base Color'])
    lit=nd(N,'Value'); lit.name='lit'; k=rng(N,L,T[1].outputs[0],0,1,1,5.2); mu=nd(N,'Math',operation='MULTIPLY'); L.new(lit.outputs[0],mu.inputs[0]); L.new(k,mu.inputs[1]); L.new(mu.outputs[0],b.inputs['Emission Strength'])
    w,h,yy=6.0,4.394,y0-.27; me=bpy.data.meshes.new('disp'); me.from_pydata([(CX-w/2,yy,CZ-h/2),(CX+w/2,yy,CZ-h/2),(CX+w/2,yy,CZ+h/2),(CX-w/2,yy,CZ+h/2)],[],[(0,1,2,3)]); l=me.uv_layers.new()
    for i,q in enumerate(((0,0),(1,0),(1,1),(0,1))): l.data[i].uv=q
    M.add('disp',me,m,False)
    place(ext('disp_glass',[rr2(0,0,6.0,4.36,.5,8)],.5,bpy.data.materials['dark'],.02,1),(CX,y0+.25,CZ),'-Y')     # корпус модуля
def dish(r): return .55+.44*max(0,(r-3.12)/.76)**1.7
def knob():
    [setattr(n,'image',bpy.data.images.load(M.D+'/tex/dial_b.png')) for n in bpy.data.materials['m_scale'].node_tree.nodes if n.type=='TEX_IMAGE']; [n for n in bpy.data.materials['m_glow'].node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0].inputs['Emission Color'].default_value=(.022,.030,1,1)
    D=bpy.data.objects; y0=D['knob_cap'].location.y+4.42
    for a in ('dial','scale','glow','knob','knob_cap','mark'): D.remove(D[a])
    m,N,L=nodes('hchrome'); b=N['Principled BSDF']; b.inputs['Metallic'].default_value=1; b.inputs['Base Color'].default_value=(.90,.905,.915,1); c=nd(N,'TexCoord'); n=nd(N,'TexNoise',{'Scale':1.6,'Detail':4}); L.new(c.outputs['Object'],n.inputs[0]); L.new(rng(N,L,n.outputs[0],.45,.75,.035,.085,True),b.inputs['Roughness'])
    at=(KX,y0,KZ)
    # чаша шкалы: наружный борт, посадка бисера, зеркальная вогнутая поверхность
    lz('dial',[(4.30,-3.2),(4.60,-3.2),(4.52,.02),(4.50,.16),(4.44,.24),(4.30,.24)],bpy.data.materials['graphite'],at,'-Y',256,.0,35)   # прилив корпуса под шкалой
    pr=[(4.36,.1),(4.36,.72),(4.345,.80),(4.30,.87),(4.235,.90),(4.225,.86),(4.02,.86),(4.01,.99),(3.985,1.02),(3.93,1.02),(3.90,1.01)]+[(r,dish(r)) for r in np.linspace(3.88,3.13,22)]+[(3.125,.53),(3.125,.20),(0,.20)]
    lz('dial',pr,m,at,'-Y',320,0,35)
    # бисерный ободок
    bm=bmesh.new(); k=138
    for i in range(k):
        a=T*i/k; q=bmesh.ops.create_uvsphere(bm,u_segments=14,v_segments=9,radius=1)['verts']; mt=Matrix.Translation((4.122*math.cos(a),4.122*math.sin(a),.885))@Matrix.Rotation(a,4,'Z')@Matrix.Diagonal((.098,.086,.095,1)); bmesh.ops.transform(bm,matrix=mt,verts=q)
    me=bpy.data.meshes.new('dial'); bm.to_mesh(me); bm.free(); place(M.add('dial',me,m),at,'-Y')
    # шкала: печать прямо по вогнутому хрому
    rs=np.linspace(3.20,3.99,12); n_=192; vs=[];fs=[];uv=[]
    for i in range(n_):
        a=T*i/n_
        for r in rs: r=float(r); vs.append((r*math.cos(a),r*math.sin(a),(dish(r) if r<3.89 else 1.02)+.006)); uv.append((.5+r*.985*math.cos(a)/8.8,.5+r*.985*math.sin(a)/8.8))
    q=len(rs)
    for i in range(n_):
        j=(i+1)%n_
        for t in range(q-1): fs.append((i*q+t,i*q+t+1,j*q+t+1,j*q+t))
    me=bpy.data.meshes.new('scale'); me.from_pydata(vs,[],fs); l=me.uv_layers.new()
    for lp in me.loops: l.data[lp.index].uv=uv[lp.vertex_index]
    place(M.add('scale',me,bpy.data.materials['m_scale']),at,'-Y')
    lz('glow',[(2.985,.25),(3.115,.25),(3.115,.535),(3.09,.56),(3.01,.56),(2.985,.535),(2.985,.25)],bpy.data.materials['m_glow'],at,'-Y',192)
    # ручка: треугольная накатка, полированные пояски
    Z=146; S=8; n_=Z*S; pf=[(2.70,.40,0),(2.80,.40,0),(2.83,.43,0),(2.83,.60,0),(2.80,.64,0),(2.795,.68,.0),(2.795,.76,1),(2.795,2.4,1),(2.795,4.02,1),(2.795,4.09,.0),(2.80,4.12,0),(2.85,4.14,0),(2.875,4.18,0),(2.875,4.27,0),(2.85,4.335,0),(2.80,4.375,0),(2.745,4.385,0),(2.715,4.37,0),(2.70,4.33,0),(2.66,4.33,0)]; vs=[];fs=[]; q=len(pf)
    for i in range(n_):
        a=T*i/n_; u=(i%S)/S; h=1-abs(2*u-1); h=.095*(h-.09*max(0,h-.8)/.2)
        for r,z,am in pf: r+=h*am; vs.append((r*math.cos(a),r*math.sin(a),z))
    for i in range(n_):
        j=(i+1)%n_
        for t in range(q-1): fs.append((i*q+t,j*q+t,j*q+t+1,i*q+t+1))
    me=bpy.data.meshes.new('knob'); me.from_pydata(vs,[],fs); o=M.add('knob',me,m); me.set_sharp_from_angle(angle=math.radians(42)); place(o,at,'-Y')
    # торец: проточка от центра, веер бликов
    m2,N,L=nodes('spun'); b=N['Principled BSDF']; b.inputs['Metallic'].default_value=1; b.inputs['Base Color'].default_value=(.74,.735,.73,1); b.inputs['Anisotropic'].default_value=.93; tg=nd(N,'Tangent'); tg.direction_type='RADIAL'; tg.axis='Z'; L.new(tg.outputs[0],b.inputs['Tangent'])
    c=nd(N,'TexCoord'); sp=nd(N,'SeparateXYZ'); L.new(c.outputs['Object'],sp.inputs[0]); cb=nd(N,'CombineXYZ'); L.new(sp.outputs[0],cb.inputs[0]); L.new(sp.outputs[1],cb.inputs[1]); ln=nd(N,'VectorMath',operation='LENGTH'); L.new(cb.outputs[0],ln.inputs[0])
    w=nd(N,'TexNoise',{'Scale':95,'Detail':3}); w.noise_dimensions='1D'; L.new(ln.outputs['Value'],w.inputs['W']); L.new(rng(N,L,w.outputs[0],.3,.7,.20,.36),b.inputs['Roughness']); bp=nd(N,'Bump',{'Strength':.10,'Distance':.003}); L.new(w.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],b.inputs['Normal'])
    o=M.lathe('knob_cap',[(0,4.36)]+[(r,4.36) for r in np.linspace(.03,2.62,24)]+[(2.655,4.335)],m2,n=256); place(o,at,'-Y')
    # гравированный ромб: тёмное дно, хромированная кромка
    dm=lambda s:[(0,1.98-.50*s),(.20*s,1.98),(0,1.98+.50*s),(-.20*s,1.98)]
    place(ext('mark',[rpoly(dm(1.0),.02,3)],.006,P('mk',(.012,.012,.013),.2,.22)[0],.001,1),(KX,y0-4.358,KZ),'-Y'); place(ext('mark',[rpoly(dm(1.16),.03,3),rpoly(dm(.92),.02,3)[::-1]],.02,m,.006,2),(KX,y0-4.352,KZ),'-Y')
def lever():
    """рычаг замка головы по фото 02/03: хромированная стойка, толстый литой флажок, втулка с утопленной крышкой"""
    D=bpy.data.objects; q=D['lever_ring']; y0=min((q.matrix_world@v.co).y for v in q.data.vertices)+.95; at=(9.9,y0,17.45); m=bpy.data.materials['hchrome'].copy(); m.name='lchrome'; G_=bpy.data.materials['graphite']
    for a in ('lever','lever_ring','lever_hole'): D.remove(D[a])
    N,L=m.node_tree.nodes,m.node_tree.links; g=nd(N,'TexCoord').outputs['Object']; n=nd(N,'TexNoise',{'Scale':.55,'Detail':0}); L.new(g,n.inputs[0]); bp=nd(N,'Bump',{'Strength':1,'Distance':.30}); L.new(n.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],N['Principled BSDF'].inputs['Normal'])      # литьё чуть выпуклое: отражения живые
    lz('lever',[(0,-1.2),(1.62,-1.2),(1.58,.02),(1.52,.10),(1.40,.12),(1.36,.06),(1.36,-.4)],G_,at,'-Y',128,0,35)                                     # гнездо в корпусе
    lz('lever',[(1.17,-.6),(1.17,.92),(1.13,.98),(.4,.98)],m,at,'-Y',128,0,35)                                                                       # стойка
    ar=[(1.32*math.cos(math.radians(a)),1.32*math.sin(math.radians(a))) for a in np.linspace(62,318,48)]
    ar+=bez([(1.0,-.85),(1.62,-.69),(2.34,-.87),(2.79,-1.30),(3.02,-1.58)],8)[1:]+[(3.35+.42*math.cos(math.radians(a)),-1.29+.42*math.sin(math.radians(a))) for a in np.linspace(230,380,16)]+bez([(3.74,-1.10),(3.35,-.55),(2.54,.24),(1.62,.88),(.95,1.12)],8)[:-1]
    place(ext('lever',[ar],.66,m,.17,6,z0=.98),at,'-Y')
    lz('lever_ring',[(1.06,1.60),(1.06,1.70),(1.03,1.75),(.96,1.77),(.86,1.76),(.80,1.71),(.78,1.62),(.77,1.50),(0,1.50)],m,at,'-Y',128,0,35)
    lz('lever_hole',[(.70,1.50),(.70,1.575),(.66,1.61),(0,1.625)],m,at,'-Y',96,0,35)
def bowl():
    """чаша: шлифованная нержавейка — круговые риски, штрихи разной матовости, лёгкая волна штамповки"""
    for name,ro,st in (('bowl',(.060,.100),.022),('bowl_in',(.20,.30),.10)):
        m,N,L=nodes('brushed_'+name); b=N['Principled BSDF']; b.inputs['Metallic'].default_value=1; b.inputs['Base Color'].default_value=(.77,.77,.765,1); b.inputs['Anisotropic'].default_value=.30; t=nd(N,'Tangent'); t.direction_type='RADIAL'; t.axis='Z'; L.new(t.outputs[0],b.inputs['Tangent'])
        g=nd(N,'NewGeometry').outputs['Position']; sb=nd(N,'VectorMath',operation='SUBTRACT'); sb.inputs[1].default_value=(M.BX,0,0); L.new(g,sb.inputs[0]); sp=nd(N,'SeparateXYZ'); L.new(sb.outputs[0],sp.inputs[0]); a=nd(N,'Math',operation='ARCTAN2'); L.new(sp.outputs[1],a.inputs[0]); L.new(sp.outputs[0],a.inputs[1])
        def streak(sa,sz,det):
            c=nd(N,'CombineXYZ'); z=nd(N,'Math',operation='MULTIPLY'); z.inputs[1].default_value=sz; L.new(sp.outputs[2],z.inputs[0]); L.new(z.outputs[0],c.inputs[2])
            for i,f in enumerate(('COSINE','SINE')): q=nd(N,'Math',operation=f); L.new(a.outputs[0],q.inputs[0]); w=nd(N,'Math',operation='MULTIPLY'); w.inputs[1].default_value=sa; L.new(q.outputs[0],w.inputs[0]); L.new(w.outputs[0],c.inputs[i])
            n=nd(N,'TexNoise',{'Scale':1,'Detail':det,'Roughness':.7}); L.new(c.outputs[0],n.inputs[0]); return n.outputs[0]
        s1,s2=streak(1.6,17,4),streak(1.6,1.5,2); L.new(rng(N,L,s1,.35,.65,*ro),b.inputs['Roughness'])
        v=rng(N,L,s1,.33,.67,.955,1.02); vm=nd(N,'VectorMath',operation='SCALE'); vm.inputs[0].default_value=(.77,.77,.765); L.new(v,vm.inputs[3]); L.new(vm.outputs[0],b.inputs['Base Color'])
        b1=nd(N,'Bump',{'Strength':st,'Distance':.012}); L.new(s1,b1.inputs['Height']); b2=nd(N,'Bump',{'Strength':.4,'Distance':.03}); L.new(s2,b2.inputs['Height']); L.new(b2.outputs[0],b1.inputs['Normal']); L.new(b1.outputs[0],b.inputs['Normal'])
        bpy.data.objects[name].data.materials[0]=m
def apply(): paint(); bowl(); display(); knob(); lever()
