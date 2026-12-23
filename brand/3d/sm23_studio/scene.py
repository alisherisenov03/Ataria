"""Тёмная студия, 9:16. python3 scene.py still OUT.png КАДР [W] [SPP]
python3 scene.py anim DIR A B STEP [W] [SPP]  (готовые кадры пропускаются)"""
import bpy, math, sys, os
from mathutils import Vector
D=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,D); import model
STYLE=os.environ.get('STYLE','room')   # room | gold | red | emerald
ROOM=STYLE=='room'
MONO={'red':((.060,.0025,.004),(.30,.020,.020)),'emerald':((.0015,.016,.011),(.010,.105,.070))}.get(STYLE)
FPS=24; SHOTS=[('logo',0,48),('dial',48,120),('set',120,240),('orbit',240,390)]; TOTAL=390
def ease(t): t=max(0,min(1,t)); return t*t*t*(t*(6*t-15)+10)
def lerp(a,b,t): return a+(b-a)*t
def look(o,p): o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
def backdrop():
    """цилиндр-задник: золотое свечение (идёт за камерой) + размытые огни (стоят на месте и плывут при облёте)"""
    bpy.ops.mesh.primitive_cylinder_add(vertices=256,radius=430,depth=1100 if MONO else 700,location=(0,0,100 if MONO else 350),end_fill_type='NOTHING'); o=bpy.context.object; o.name='backdrop'; bpy.ops.object.shade_smooth()
    m=bpy.data.materials.new('m_back'); m.use_nodes=True; N,L=m.node_tree.nodes,m.node_tree.links; N.clear(); o.data.materials.append(m)
    def V(x): return x
    def M(op,*a):
        q=N.new('ShaderNodeMath'); q.operation=op
        for i,v in enumerate(a):
            if isinstance(v,(int,float)): q.inputs[i].default_value=v
            else: L.new(v,q.inputs[i])
        return q.outputs[0]
    g=N.new('ShaderNodeNewGeometry'); s=N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Position'],s.inputs[0]); x,y,z=s.outputs
    ca=N.new('ShaderNodeValue'); ca.name='cam'; k=N.new('ShaderNodeValue'); k.name='gain'
    # косинус угла к точке за товаром
    c=M('DIVIDE',M('ADD',M('MULTIPLY',x,M('COSINE',ca.outputs[0])),M('MULTIPLY',y,M('SINE',ca.outputs[0]))),430.0)
    an=M('ARCCOSINE',M('MINIMUM',M('MAXIMUM',c,-1.0),1.0))
    def ga(sa,z0,sz): return M('EXPONENT',M('MULTIPLY',-1.0,M('ADD',M('POWER',M('DIVIDE',an,sa),2.0),M('POWER',M('ABSOLUTE',M('DIVIDE',M('SUBTRACT',z,z0),sz)),2.0))))
    halo=M('ADD',M('MULTIPLY',ga(.13,66.0,46.0),.15),M('MULTIPLY',ga(.28,72.0,88.0),.03))
    lo=N.new('ShaderNodeMapRange'); lo.interpolation_type='SMOOTHSTEP'; L.new(z,lo.inputs[0]); lo.inputs[1].default_value=-5; lo.inputs[2].default_value=62; halo=M('MULTIPLY',halo,lo.outputs[0])
    # огни
    th=M('ARCTAN2',y,x); co=N.new('ShaderNodeCombineXYZ'); L.new(M('MULTIPLY',th,430.0/62),co.inputs[0]); L.new(M('DIVIDE',z,62.0),co.inputs[1])
    tot=None
    for sc_,seed,r,br in ((1.0,0.0,.20,.17),(1.7,7.3,.17,.13)):
        v=N.new('ShaderNodeTexVoronoi'); v.voronoi_dimensions='3D'; v.inputs['Scale'].default_value=sc_; v.inputs['Randomness'].default_value=.85
        ad=N.new('ShaderNodeCombineXYZ'); sp=N.new('ShaderNodeSeparateXYZ'); L.new(co.outputs[0],sp.inputs[0]); L.new(M('ADD',sp.outputs[0],seed),ad.inputs[0]); L.new(sp.outputs[1],ad.inputs[1]); v.voronoi_dimensions='2D'; L.new(ad.outputs[0],v.inputs['Vector'])
        cs=N.new('ShaderNodeSeparateColor'); L.new(v.outputs['Color'],cs.inputs[0])
        rad=M('MULTIPLY',r,M('ADD',.55,M('MULTIPLY',cs.outputs[1],.7)))
        mr=N.new('ShaderNodeMapRange'); mr.interpolation_type='SMOOTHSTEP'; L.new(v.outputs['Distance'],mr.inputs[0]); L.new(rad,mr.inputs[1]); L.new(M('MULTIPLY',rad,.5),mr.inputs[2])
        d=M('MULTIPLY',mr.outputs[0],M('MULTIPLY',M('GREATER_THAN',cs.outputs[0],.6),M('MULTIPLY',br,M('ADD',.25,cs.outputs[2]))))
        tot=d if tot is None else M('ADD',tot,d)
    fade=M('MULTIPLY',lo.outputs[0],M('EXPONENT',M('MULTIPLY',-1.0,M('POWER',M('ABSOLUTE',M('DIVIDE',M('SUBTRACT',z,105.0),90.0)),2.0))))
    if MONO:   # единый цвет: мягкий градиент того же тона
        halo=M('ADD',.34,M('MULTIPLY',ga(.34,45.0,130.0),.66))
    e=N.new('ShaderNodeEmission'); mx=N.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.inputs[6].default_value=(*MONO[0],1) if MONO else (1,.40,.10,1); mx.inputs[7].default_value=(*MONO[1],1) if MONO else (1,.62,.27,1); L.new(M('MINIMUM',halo if MONO else M('MULTIPLY',halo,6.0),1.0),mx.inputs[0]); L.new(mx.outputs[2],e.inputs[0])
    L.new(M('MULTIPLY',k.outputs[0],halo),e.inputs[1]); ou=N.new('ShaderNodeOutputMaterial'); L.new(e.outputs[0],ou.inputs[0]); m.cycles.emission_sampling='NONE' if hasattr(m.cycles,'emission_sampling') else None
def setup():
    if os.path.exists(D+'/_model.blend') and os.path.getmtime(D+'/_model.blend')>max(os.path.getmtime(D+q) for q in ('/model.py','/nasadki.py','/tex/display.png')): bpy.ops.wm.open_mainfile(filepath=D+'/_model.blend')
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True); model.build()
        import nasadki; nasadki.build(); bpy.ops.wm.save_as_mainfile(filepath=D+'/_model.blend')
    sc=bpy.context.scene; w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0,0,0,1)
    # пол: чёрный полуглянец
    fl=model.P('floor',(.006,.006,.0065),0,.22,Specular_IOR_Level=.45)[0]
    n=fl.node_tree; t=n.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=.05; g=n.nodes.new('ShaderNodeNewGeometry'); n.links.new(g.outputs['Position'],t.inputs[0]); r=n.nodes.new('ShaderNodeMapRange'); r.inputs[3].default_value=.17; r.inputs[4].default_value=.30; n.links.new(t.outputs[0],r.inputs[0]); n.links.new(r.outputs[0],n.nodes['Principled BSDF'].inputs['Roughness'])
    bpy.ops.mesh.primitive_plane_add(size=6000,location=(0,0,0)); bpy.context.object.data.materials.append(fl)
    if ROOM: import room; bpy.data.objects.remove(bpy.context.object); room.build(); import real; real.apply()
    if MONO:
        bpy.data.objects.remove(bpy.context.object); pm=model.P('podium',tuple(v*.42 for v in MONO[1]),0,.42,Specular_IOR_Level=.35)[0]
        q=model.lathe('podium',model.fil([(0,0),(36,0),(36,-300)],1.2,8),pm,n=256); q.data.set_sharp_from_angle(angle=math.radians(40))
    L={}
    def area(name,loc,at,sx,sy,pw,col=(1,1,1),spread=180,soft=.22):
        l=bpy.data.lights.new(name,'AREA'); l.shape='RECTANGLE'; l.size=sx; l.size_y=sy; l.energy=pw; l.color=col; l.spread=math.radians(spread); o=bpy.data.objects.new(name,l); o.location=loc; look(o,at); o.visible_camera=False; sc.collection.objects.link(o); L[name]=o
        # мягкий спад к краям, как у софтбокса с рассеивателем
        l.use_nodes=True; T=l.node_tree; em=T.nodes['Emission'] if 'Emission' in T.nodes else [q for q in T.nodes if q.type=='EMISSION'][0]
        uv=T.nodes.new('ShaderNodeTexCoord'); xy=T.nodes.new('ShaderNodeSeparateXYZ'); T.links.new(uv.outputs['UV'],xy.inputs[0]); m=None
        for i in (0,1):
            a=T.nodes.new('ShaderNodeMath'); a.operation='SUBTRACT'; a.inputs[1].default_value=.5; T.links.new(xy.outputs[i],a.inputs[0])
            b=T.nodes.new('ShaderNodeMath'); b.operation='ABSOLUTE'; T.links.new(a.outputs[0],b.inputs[0])
            r=T.nodes.new('ShaderNodeMapRange'); r.interpolation_type='SMOOTHSTEP'; r.inputs[1].default_value=.5; r.inputs[2].default_value=soft; T.links.new(b.outputs[0],r.inputs[0])
            if m: q=T.nodes.new('ShaderNodeMath'); q.operation='MULTIPLY'; T.links.new(m.outputs[0],q.inputs[0]); T.links.new(r.outputs[0],q.inputs[1]); T.links.new(q.outputs[0],em.inputs['Strength'])
            m=r
        return o
    area('top',(0,10,120),(0,0,20),95,40,1,(1,.97,.93),120)
    area('rimL',(-95,45,42),(0,0,22),16,120,1,(1,.58,.22),110)
    area('rimR',(95,50,45),(0,0,22),16,120,1,(1,.58,.22),110)
    area('key',(-60,-95,60),(0,0,22),62,120,1,(1,.97,.94),110)
    area('fill',(85,-80,35),(5,0,20),34,110,1,(.9,.94,1),110)
    area('sweep',(0,-60,75),(0,0,30),10,60,1,(1,.98,.95),90)
    area('wall',(0,-200,45),(0,0,25),230,120,1,(.95,.97,1),180,0.1)
    if not ROOM: backdrop()
    gc=(1,.95,.90) if MONO else (1,.58,.22)
    for n in ('rimL','rimR'): L[n].data.color=gc
    L['sweep'].data.color=(1,.97,.93) if MONO else (1,.74,.45)
    c=bpy.data.cameras.new('cam'); c.sensor_fit='VERTICAL'; c.sensor_height=36; c.clip_end=9000; c.dof.use_dof=True; c.dof.aperture_blades=9; co=bpy.data.objects.new('cam',c); sc.collection.objects.link(co); sc.camera=co
    return sc,co,L
def shot(f): return [q for q in SHOTS if q[1]<=f<q[2]][0]
def pose(f,co,L,s=None):
    s=s or shot(f); t=(f-s[1])/(s[2]-s[1]-1); c=co.data
    P=dict(top=0,rimL=0,rimR=0,key=0,fill=0,sweep=0,wall=0)
    if s[0]=='logo':       # свет скользит по логотипу
        co.location=(lerp(-13,-6,t),-62,lerp(33,35.5,t)); at=(lerp(-1.1,-.2,t),-8.8,36.0); c.lens=90; c.dof.focus_distance=(Vector((-.6,-8.8,36.2))-co.location).length; c.dof.aperture_fstop=1.4
        e=ease(t*1.05); L['sweep'].location=(lerp(-75,38,e),-52,66); look(L['sweep'],(0,-8,36)); P.update(sweep=40000,top=30000,rimL=60000,rimR=40000); L['rimL'].location=(-95,45,42); look(L['rimL'],(0,0,22))
    elif s[0]=='dial':     # хром ручки и рычага, дисплей загорелся
        co.location=(lerp(40,27,t),lerp(-60,-66,t),lerp(20,27,t)); at=(12.2,-10,lerp(17.2,19.4,t)); c.lens=66; c.dof.focus_distance=(Vector((13,-13.5,12))-co.location).length; c.dof.aperture_fstop=2.2
        L['sweep'].location=(lerp(18,78,ease(t)),-75,46); look(L['sweep'],(12,-10,14)); P.update(sweep=72000,top=55000,rimR=95000,key=55000,wall=60000); q=0; L['wall'].location=(60,-200,50); look(L['wall'],(10,0,15)); L['key'].location=(-60,-95,60); look(L['key'],(0,0,22)); L['rimR'].location=(95,50,45); look(L['rimR'],(0,0,22))
    elif s[0]=='set':      # проезд вдоль насадок: крюк, лопатка, венчик, барабаны, раскатка
        e=.75*t+.25*ease(t); x=lerp(-33,34,e)+10*ease((t-.72)/.28); co.location=(x+lerp(-16,14,e),-98-6*math.sin(math.pi*t),lerp(19,23,e)); at=(x,-33,lerp(14.5,11.5,e)); c.lens=52; c.dof.focus_distance=(Vector((x,-37,9))-co.location).length; c.dof.aperture_fstop=1.6
        P.update(key=70000,fill=38000,rimL=90000,rimR=90000,top=60000,wall=45000)
        L['key'].location=(x-55,-95,62); L['fill'].location=(x+70,-85,34); L['wall'].location=(x*.4,-215,60); L['rimL'].location=(-95,30,46); L['rimR'].location=(100,30,48); L['top'].location=(x*.6,-22,110)
        for q in ('key','fill','wall','rimL','rimR','top'): look(L[q],(x*.8,-30,8))
    else:                  # облёт
        e=.45*t+.55*ease(t); a=math.radians(lerp(-212,-76,e)); r=lerp(196,228,ease(t/.72))+20*ease((t-.66)/.34); z=lerp(34,84,ease(t))
        co.location=(r*math.cos(a),r*math.sin(a),z); at=(lerp(-1,3.2,t),lerp(0,-9,e),lerp(20,22,t)); c.lens=lerp(50,46,ease(t)); c.dof.focus_distance=r-16; c.dof.aperture_fstop=5
        i=ease(t*5+.06); L['sweep'].location=(0,-90,95); look(L['sweep'],(0,0,25)); P.update(wall=120000*i,top=165000*i,rimL=115000*lerp(.5,1,i),rimR=115000*lerp(.4,1,i),key=175000*i,fill=95000*i)
        # крупные боковые софтбоксы плавно идут за камерой: блики текут по чаше
        for n,da,rr,zz in (('key',-54,125,60),('fill',42,125,40),('wall',-14,205,48)): q=a+math.radians(da); L[n].location=(rr*math.cos(q),rr*math.sin(q),zz); look(L[n],(0,0,22))
        for n,da in (('rimL',-150,),('rimR',150,)): q=a+math.radians(da); L[n].location=(115*math.cos(q),115*math.sin(q),46); look(L[n],(0,0,22))
    L['sweep'].data.color=(1,.90,.78) if s[0]=='logo' else (1,.74,.45)
    look(co,at)
    # камера на стабилизаторе: еле заметное живое покачивание
    w=lambda k,p:math.sin(f*k+p)+.6*math.sin(f*k*2.3+p*1.7); g=.0009 if s[0]!='orbit' else .0006
    co.location+=Vector((w(.061,1.0),w(.047,2.3),w(.071,.4)))*(.07 if s[0]!='orbit' else .22); co.rotation_euler.x+=g*w(.083,.2); co.rotation_euler.y+=g*.6*w(.052,3.1); co.rotation_euler.z+=g*w(.067,1.4)
    if not ROOM: bn=bpy.data.materials['m_back'].node_tree.nodes; bn['cam'].outputs[0].default_value=math.atan2(-co.location.y,-co.location.x); bn['gain'].outputs[0].default_value=1.0 if s[0]!='orbit' else ease(t*4)*.75+.25
    # ручка 0 -> 1: щелчок, загораются синий дисплей и синее кольцо, венчик вращается
    on=0 if f<48 else ease((f-62)/16); lit=0 if f<48 else ease((f-68)/9)
    bpy.data.objects['piv_knob'].rotation_euler[1]=math.radians(40*on); bpy.data.objects['piv_whisk'].rotation_euler[2]=max(0,f-72-(24 if s[0]=='orbit' else 0))*math.radians(9)
    def st(m,v): [n for n in bpy.data.materials[m].node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0].inputs['Emission Strength'].default_value=v
    if ROOM:
        for q,g in (('rimL',.5),('rimR',.5),('key',1.0),('fill',.9),('wall',.7),('top',.8)): P[q]*=g
        if s[0]=='orbit': c.dof.aperture_fstop=2.6; L['top'].location=(0,10,120); look(L['top'],(0,0,20))
        elif s[0]!='set': L['top'].location=(0,10,120); look(L['top'],(0,0,20))
    if MONO:
        for q in ('rimL','rimR'): P[q]*=.55
        P['top']*=1.25
        bn['gain'].outputs[0].default_value=1.0
    for q in bpy.data.materials:   # в облёте софтбокс не должен засвечивать стекло дисплея
        if q.name in ('m_disp','glassblk'): [n for n in q.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0].inputs['Specular IOR Level'].default_value=.03 if s[0]!='dial' else .5
    # облёт, взгляд вдоль борта: скользящий блик красит графит в бежевый, на этом участке плавно гасим краевое отражение краски и контровой
    d=ease((f-243)/14)*(1-ease((f-300)/18)) if s[0]=='orbit' else 0
    b=[n for n in bpy.data.materials['graphite'].node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0]; k=lerp(1,.12,d)
    b.inputs['Metallic'].default_value=.55*(1-d); P['rimL']*=1-.8*d; P['rimR']*=1-.8*d; b.inputs['Specular Tint'].default_value=(k,k,k,1); b.inputs['Specular IOR Level'].links[0].from_node.inputs[0].default_value=.5*k
    st('m_disp',1.5*lit); st('m_glow',2.0*lit)
    for k,v in P.items(): L[k].data.energy=v; L[k].hide_render=v<=0
def cfg(sc,W,spp):
    r=sc.render; r.engine='CYCLES'; r.resolution_x=W; r.resolution_y=W*16//9; r.resolution_percentage=100; r.fps=FPS; r.use_persistent_data=True; y=sc.cycles
    y.samples=spp; y.use_adaptive_sampling=True; y.adaptive_threshold=.04; y.use_denoising=True; y.denoiser='OPENIMAGEDENOISE'; y.max_bounces=8; y.glossy_bounces=5; y.light_sampling_threshold=.03; y.transmission_bounces=6; y.transparent_max_bounces=10; y.diffuse_bounces=2; y.caustics_reflective=False; y.caustics_refractive=False; y.sample_clamp_indirect=6; y.blur_glossy=.4
    sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=.3 if ROOM else 0
if __name__=='__main__':
    m=sys.argv[1]; sc,co,L=setup(); A=sys.argv
    if m=='still':
        cfg(sc,int(A[4]) if len(A)>4 else 540,int(A[5]) if len(A)>5 else 48)
        for f,out in zip(A[3].split(','),A[2].split(',')): pose(int(f),co,L); sc.render.filepath=os.path.abspath(out); bpy.ops.render.render(write_still=True)
    else:
        cfg(sc,int(A[6]) if len(A)>6 else 1080,int(A[7]) if len(A)>7 else 64); os.makedirs(A[2],exist_ok=True)
        for f in range(int(A[3]),int(A[4]),int(A[5])):
            p=os.path.abspath(f'{A[2]}/f{f:04d}.png')
            if os.path.exists(p): continue
            s=shot(f); sc.render.use_motion_blur=s[0]=='set'
            if s[0]=='set':    # быстрый проезд: настоящая смазка движения камеры, выдержка 90 градусов: табло остаётся читаемым
                sc.render.motion_blur_shutter=.25; sc.render.motion_blur_position='START'; co.animation_data_clear()
                for k in (f+1,f):
                    pose(k,co,L,s); co.keyframe_insert('location',frame=k); co.keyframe_insert('rotation_euler',frame=k)
                sc.frame_set(f)
            else: co.animation_data_clear(); pose(f,co,L)
            sc.render.filepath=p; bpy.ops.render.render(write_still=True)
