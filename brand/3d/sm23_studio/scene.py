"""Тёмная студия, 9:16. python3 scene.py still OUT.png КАДР [W] [SPP]
python3 scene.py anim DIR A B STEP [W] [SPP]  (готовые кадры пропускаются)"""
import bpy, math, sys, os
from mathutils import Vector
D=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,D); import model
FPS=24; SHOTS=[('logo',0,48),('dial',48,108),('orbit',108,288)]; TOTAL=288
def ease(t): t=max(0,min(1,t)); return t*t*t*(t*(6*t-15)+10)
def lerp(a,b,t): return a+(b-a)*t
def look(o,p): o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
def setup():
    if os.path.exists(D+'/_model.blend') and os.path.getmtime(D+'/_model.blend')>os.path.getmtime(D+'/model.py'): bpy.ops.wm.open_mainfile(filepath=D+'/_model.blend')
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True); model.build(); bpy.ops.wm.save_as_mainfile(filepath=D+'/_model.blend')
    sc=bpy.context.scene; w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0,0,0,1)
    # пол: чёрный полуглянец
    fl=model.P('floor',(.006,.006,.0065),0,.22,Specular_IOR_Level=.45)[0]
    n=fl.node_tree; t=n.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=.05; g=n.nodes.new('ShaderNodeNewGeometry'); n.links.new(g.outputs['Position'],t.inputs[0]); r=n.nodes.new('ShaderNodeMapRange'); r.inputs[3].default_value=.17; r.inputs[4].default_value=.30; n.links.new(t.outputs[0],r.inputs[0]); n.links.new(r.outputs[0],n.nodes['Principled BSDF'].inputs['Roughness'])
    bpy.ops.mesh.primitive_plane_add(size=6000,location=(0,0,0)); bpy.context.object.data.materials.append(fl)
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
    area('rimL',(-95,45,42),(0,0,22),16,120,1,(.86,.92,1),110)
    area('rimR',(95,50,45),(0,0,22),16,120,1,(1,.95,.88),110)
    area('key',(-60,-95,60),(0,0,22),62,120,1,(1,.97,.94),110)
    area('fill',(85,-80,35),(5,0,20),34,110,1,(.9,.94,1),110)
    area('sweep',(0,-60,75),(0,0,30),10,60,1,(1,.98,.95),90)
    area('wall',(0,-200,45),(0,0,25),230,120,1,(.95,.97,1),180,0.1)
    c=bpy.data.cameras.new('cam'); c.sensor_fit='VERTICAL'; c.sensor_height=36; c.clip_end=9000; c.dof.use_dof=True; c.dof.aperture_blades=9; co=bpy.data.objects.new('cam',c); sc.collection.objects.link(co); sc.camera=co
    return sc,co,L
def pose(f,co,L):
    s=[q for q in SHOTS if q[1]<=f<q[2]][0]; t=(f-s[1])/(s[2]-s[1]-1); c=co.data
    P=dict(top=0,rimL=0,rimR=0,key=0,fill=0,sweep=0,wall=0)
    if s[0]=='logo':       # свет скользит по логотипу
        co.location=(lerp(-13,-6,t),-62,lerp(33,35.5,t)); at=(lerp(-1.1,-.2,t),-8.8,36.0); c.lens=90; c.dof.focus_distance=(Vector((-.6,-8.8,36.2))-co.location).length; c.dof.aperture_fstop=1.4
        e=ease(t*1.05); L['sweep'].location=(lerp(-75,38,e),-52,66); look(L['sweep'],(0,-8,36)); P.update(sweep=62000,top=28000,rimL=22000); L['rimL'].location=(-95,45,42); look(L['rimL'],(0,0,22))
    elif s[0]=='dial':     # хром ручки и рычага, дисплей загорелся
        co.location=(lerp(40,27,t),lerp(-60,-66,t),lerp(20,27,t)); at=(12.2,-10,lerp(17.2,19.4,t)); c.lens=66; c.dof.focus_distance=(Vector((13,-13.5,12))-co.location).length; c.dof.aperture_fstop=2.2
        L['sweep'].location=(lerp(18,78,ease(t)),-75,46); look(L['sweep'],(12,-10,14)); P.update(sweep=72000,top=55000,rimR=42000,key=55000,wall=60000); q=0; L['wall'].location=(60,-200,50); look(L['wall'],(10,0,15)); L['key'].location=(-60,-95,60); look(L['key'],(0,0,22)); L['rimR'].location=(95,50,45); look(L['rimR'],(0,0,22))
    else:                  # облёт
        e=.45*t+.55*ease(t); a=math.radians(lerp(-296,-73,e)); r=lerp(166,172,ease(t)); z=lerp(17,44,ease(t))
        co.location=(r*math.cos(a),r*math.sin(a),z); at=(-1.8,0,lerp(21,20.5,t)); c.lens=lerp(63,58,ease(t)); c.dof.focus_distance=r-9; c.dof.aperture_fstop=5
        i=ease(t*4); L['sweep'].location=(0,-90,95); look(L['sweep'],(0,0,25)); P.update(wall=120000*i,top=165000*i,rimL=135000*lerp(.5,1,i),rimR=135000*lerp(.35,1,i),key=175000*i,fill=95000*i)
        # крупные боковые софтбоксы плавно идут за камерой: блики текут по чаше
        for n,da,rr,zz in (('key',-54,125,60),('fill',42,125,40),('wall',-14,205,48)): q=a+math.radians(da); L[n].location=(rr*math.cos(q),rr*math.sin(q),zz); look(L[n],(0,0,22))
        for n,da in (('rimL',-128,),('rimR',128,)): q=a+math.radians(da); L[n].location=(115*math.cos(q),115*math.sin(q),46); look(L[n],(0,0,22))
    look(co,at)
    # ручка 0 -> 1: щелчок, загораются синий дисплей и синее кольцо, венчик вращается
    on=0 if f<48 else ease((f-62)/16); lit=0 if f<48 else ease((f-68)/9)
    bpy.data.objects['piv_knob'].rotation_euler[1]=math.radians(40*on); bpy.data.objects['piv_whisk'].rotation_euler[2]=max(0,f-72)*math.radians(9)
    def st(m,v): [n for n in bpy.data.materials[m].node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0].inputs['Emission Strength'].default_value=v
    st('m_disp',1.5*lit); st('m_glow',3.2*lit)
    for k,v in P.items(): L[k].data.energy=v; L[k].hide_render=v<=0
def cfg(sc,W,spp):
    r=sc.render; r.engine='CYCLES'; r.resolution_x=W; r.resolution_y=W*16//9; r.resolution_percentage=100; r.fps=FPS; r.use_persistent_data=True; y=sc.cycles
    y.samples=spp; y.use_adaptive_sampling=True; y.adaptive_threshold=.04; y.use_denoising=True; y.denoiser='OPENIMAGEDENOISE'; y.max_bounces=8; y.glossy_bounces=5; y.transmission_bounces=6; y.transparent_max_bounces=10; y.diffuse_bounces=2; y.caustics_reflective=False; y.caustics_refractive=False; y.sample_clamp_indirect=6; y.blur_glossy=.4
    sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=0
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
            pose(f,co,L); sc.render.filepath=p; bpy.ops.render.render(write_still=True)
