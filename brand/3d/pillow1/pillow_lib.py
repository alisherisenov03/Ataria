import bpy,numpy as np,math,os
from mathutils import Vector
D=os.path.dirname(os.path.abspath(__file__))+'/'
def N(t,typ,**k):
    n=t.nodes.new(typ)
    for a,b in k.items():
        if a.startswith('i_'): n.inputs[a[2:].replace('_',' ')].default_value=b
        else: setattr(n,a,b)
    return n
def math_(t,op,a,b=None,c=None):
    n=t.nodes.new('ShaderNodeMath'); n.operation=op
    for i,q in enumerate((a,b,c)):
        if q is None: continue
        if isinstance(q,(int,float)): n.inputs[i].default_value=q
        else: t.links.new(q,n.inputs[i])
    return n.outputs[0]
def srgb(h): 
    c=[int(h[i:i+2],16)/255 for i in(1,3,5)]; return tuple(x/12.92 if x<=.04045 else((x+.055)/1.055)**2.4 for x in c)+(1,)
def mat_basic():
    m=bpy.data.materials.new('basic'); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); L=t.links.new
    out=N(t,'ShaderNodeOutputMaterial'); s=N(t,'ShaderNodeAttribute',attribute_name='seam').outputs['Fac']
    co=N(t,'ShaderNodeTexCoord').outputs['Object']; X=N(t,'ShaderNodeSeparateXYZ'); L(co,X.inputs[0]); x,y,z=X.outputs
    grey=math_(t,'SMOOTHSTEP' if False else 'GREATER_THAN',s,0.0)
    # diamond quilt: two plane families, continuous over the whole surface (cm)
    u=N(t,'ShaderNodeAttribute',attribute_name='u').outputs['Fac']; fl=math_(t,'MINIMUM',math_(t,'MAXIMUM',math_(t,'MULTIPLY',math_(t,'SUBTRACT',N(t,'ShaderNodeAttribute',attribute_name='nz').outputs['Fac'],.64),8.0),0.0),1.0); p=1.55
    def cells(a,b):
        q=lambda c:math_(t,'ABSOLUTE',math_(t,'SINE',math_(t,'MULTIPLY',c,math.pi/(p*1.414))))
        return math_(t,'POWER',math_(t,'MULTIPLY',q(math_(t,'ADD',a,b)),q(math_(t,'SUBTRACT',a,b))),.33)
    side=cells(u,z); flat=cells(x,y); puff=math_(t,'ADD',math_(t,'MULTIPLY',flat,fl),math_(t,'MULTIPLY',side,math_(t,'SUBTRACT',1.0,fl)))
    q4=math_(t,'MULTIPLY',math_(t,'MULTIPLY',fl,math_(t,'SUBTRACT',1.0,fl)),4.0); puff=math_(t,'ADD',puff,math_(t,'MULTIPLY',q4,math_(t,'SUBTRACT',1.0,puff)))   # plain sewn edge between top and side quilting
    fine=N(t,'ShaderNodeTexNoise',i_Scale=9.0,i_Detail=4.0); L(co,fine.inputs['Vector'])
    weave=N(t,'ShaderNodeTexWave',i_Scale=6.5,i_Distortion=1.0); L(co,weave.inputs['Vector'])
    seamh=math_(t,'MINIMUM',math_(t,'MULTIPLY',math_(t,'ABSOLUTE',s),4.0),1.0)
    def bump(h,st,d,prev=None):
        n=N(t,'ShaderNodeBump',i_Strength=st,i_Distance=d); L(h,n.inputs['Height'])
        if prev: L(prev,n.inputs['Normal'])
        return n.outputs[0]
    zy=N(t,'ShaderNodeAttribute',attribute_name='zp').outputs['Fac']; zc=math_(t,'MINIMUM',math_(t,'MULTIPLY',math_(t,'ABSOLUTE',math_(t,'ADD',zy,1.15)),3.4),1.0)   # crease under the zip flap
    puff=math_(t,'MULTIPLY',puff,zc); sb=None; H=lambda *k:__import__('functools').reduce(lambda a,b:math_(t,'ADD',a,b),[math_(t,'MULTIPLY',h,c) for h,c in k])   # one bump node: nested bumps are 3x slower each
    w=N(t,'ShaderNodeBsdfPrincipled',i_Roughness=.82); w.inputs['Base Color'].default_value=srgb('#ece9ea'); w.inputs['Sheen Weight'].default_value=.25
    L(bump(H((puff,.27),(zc,.13),(seamh,.09),(weave.outputs['Fac'],.004)),1.0,1.0),w.inputs['Normal'])
    dk=N(t,'ShaderNodeMix',data_type='RGBA'); dk.inputs[6].default_value=srgb('#cfcace'); dk.inputs[7].default_value=srgb('#efecec'); L(puff,dk.inputs[0]); L(dk.outputs[2],w.inputs['Base Color'])
    g=N(t,'ShaderNodeBsdfPrincipled',i_Roughness=.74); g.inputs['Base Color'].default_value=srgb('#918d9c'); g.inputs['Sheen Weight'].default_value=.45; g.inputs['Sheen Roughness'].default_value=.45
    L(bump(H((seamh,.09),(fine.outputs['Fac'],.005)),1.0,1.0),g.inputs['Normal'])
    mx=N(t,'ShaderNodeMixShader'); L(grey,mx.inputs[0]); L(w.outputs[0],mx.inputs[1]); L(g.outputs[0],mx.inputs[2]); L(mx.outputs[0],out.inputs[0]); return m
def mat_silk():
    m=bpy.data.materials.new('silk'); m.use_nodes=True; t=m.node_tree; L=t.links.new; p=t.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value=srgb('#d4a4aa'); p.inputs['Roughness'].default_value=.42; p.inputs['Sheen Weight'].default_value=.35; p.inputs['Sheen Tint'].default_value=srgb('#ffd9dc')
    p.inputs['Specular IOR Level'].default_value=.62; p.inputs['Anisotropic'].default_value=.45
    co=N(t,'ShaderNodeTexCoord').outputs['Object']; mp=N(t,'ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.16,.06,.16); mp.inputs['Rotation'].default_value=(0,0,.6); L(co,mp.inputs[0])
    n=N(t,'ShaderNodeTexNoise',i_Scale=1.0,i_Detail=2.0,i_Distortion=.8); L(mp.outputs[0],n.inputs['Vector'])
    s=N(t,'ShaderNodeAttribute',attribute_name='seam').outputs['Fac']; sh=math_(t,'MINIMUM',math_(t,'MULTIPLY',math_(t,'ABSOLUTE',s),7.0),1.0)
    b1=N(t,'ShaderNodeBump',i_Strength=.6,i_Distance=.05); L(sh,b1.inputs['Height'])
    b=N(t,'ShaderNodeBump',i_Strength=.28,i_Distance=.5); L(n.outputs['Fac'],b.inputs['Height']); L(b1.outputs[0],b.inputs['Normal']); L(b.outputs[0],p.inputs['Normal']); return m
def simple(name,col,r=.5): 
    m=bpy.data.materials.new(name); m.use_nodes=True; p=m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value=srgb(col); p.inputs['Roughness'].default_value=r; return m
def pillow(kind='basic'):
    q=np.load(D+'pillow1_mesh.npz'); v,f,s=q['v'].copy(),q['f'],q['s']; v[:,2]-=6
    me=bpy.data.meshes.new('pillow'); me.vertices.add(len(v)); me.vertices.foreach_set('co',v.ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index',f.ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,f.size,3)); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth',np.ones(len(f),bool))
    a=me.attributes.new('seam','FLOAT','POINT'); a.data.foreach_set('value',s); 
    for k in ('u','nz','zp'): a=me.attributes.new(k,'FLOAT','POINT'); a.data.foreach_set('value',q[k])
    me.validate(); o=bpy.data.objects.new('pillow_'+kind,me); bpy.context.collection.objects.link(o)
    me.materials.append(mat_basic() if kind=='basic' else mat_silk())
    c=np.hypot(v[:,0],v[:,1]-.4)<.5; z=v[c][:,2].max()
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.42,location=(0,.4,z-.05),segments=32,ring_count=16); b=bpy.context.object; b.scale=(1,1,.5); bpy.ops.object.shade_smooth(); b.data.materials.append(simple('btn'+kind,'#8b8994' if kind=='basic' else '#f3f1ee',.55)); b.parent=o
    zb=v[c][:,2].min(); bpy.ops.mesh.primitive_uv_sphere_add(radius=.42,location=(0,.4,zb+.08),segments=32,ring_count=16); b=bpy.context.object; b.scale=(1,1,.5); bpy.ops.object.shade_smooth(); b.data.materials.append(simple('btb'+kind,'#8b8994' if kind=='basic' else '#f3f1ee',.55)); b.parent=o; return o
def look(o,t): o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
def area(loc,size,e,col='#ffffff',t=(0,0,0)):
    l=bpy.data.lights.new('a','AREA'); l.size=size; l.energy=e; l.color=srgb(col)[:3]; o=bpy.data.objects.new('a',l); o.location=loc; bpy.context.collection.objects.link(o); look(o,t); return o
def camera(loc,t,lens=70):
    c=bpy.data.cameras.new('c'); c.lens=lens; c.clip_end=5000; o=bpy.data.objects.new('c',c); o.location=loc; bpy.context.collection.objects.link(o); look(o,t); bpy.context.scene.camera=o; return o
