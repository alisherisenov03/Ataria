import bpy,sys,math
M=-1 if len(sys.argv)>5 else 1
from mathutils import Vector
k,out,rx,sm=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]);import os;D=os.getcwd()+'/out/'
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;W,S,H=5.29,2.49,3.81
def mat(n,part):
    m=bpy.data.materials.new(n);m.use_nodes=True;t=m.node_tree;N=t.nodes;b=N['Principled BSDF']
    def im(p,cs):
        x=N.new('ShaderNodeTexImage');x.image=bpy.data.images.load(D+f't_{k}_{part}_{p}.png');x.image.colorspace_settings.name=cs;x.extension='EXTEND';return x
    c=im('print','sRGB');f=im('foil','Non-Color');mx=N.new('ShaderNodeMix');mx.data_type='RGBA';L=t.links
    foil=k!='4'
    if foil:
        L.new(f.outputs[0],mx.inputs[0]);L.new(c.outputs[0],mx.inputs[6]);mx.inputs[7].default_value=(.86,.87,.89,1);L.new(mx.outputs[2],b.inputs['Base Color']);mm=N.new('ShaderNodeMath');mm.operation='MULTIPLY';mm.inputs[1].default_value=.8;L.new(f.outputs[0],mm.inputs[0]);L.new(mm.outputs[0],b.inputs['Metallic'])
    else: L.new(c.outputs[0],b.inputs['Base Color'])
    r=N.new('ShaderNodeMapRange');L.new(f.outputs[0],r.inputs[0]);r.inputs[3].default_value=.62;r.inputs[4].default_value=.33 if foil else .16;u=im('uv','Non-Color');r2=N.new('ShaderNodeMath');r2.operation='MULTIPLY_ADD';L.new(u.outputs[0],r2.inputs[0]);r2.inputs[1].default_value=-.34;L.new(r.outputs[0],r2.inputs[2]);L.new(r2.outputs[0],b.inputs['Roughness'])
    b.inputs['Specular IOR Level'].default_value=.1;return m
def quad(n,v,m):
    me=bpy.data.meshes.new(n);me.from_pydata(v,[],[(0,1,2,3)]);u=me.uv_layers.new()
    for i,c in enumerate([(0,0),(1,0),(1,1),(0,1)]):u.data[i].uv=c
    me.materials.append(m);o=bpy.data.objects.new(n,me);sc.collection.objects.link(o)
e=.012 # тонкая фаска ребра
x,y=W/2,S/2
quad('f',[(-x+e,-y,e),(x-e,-y,e),(x-e,-y,H-e),(-x+e,-y,H-e)],mat('f','front'))
quad('s',[(x,-y+e,e),(x,y-e,e),(x,y-e,H-e),(x,-y+e,H-e)] if M>0 else [(-x,y-e,e),(-x,-y+e,e),(-x,-y+e,H-e),(-x,y-e,H-e)],mat('s','sideR' if M>0 else 'sideL'))
quad('t',[(-x+e,-y+e,H),(x-e,-y+e,H),(x-e,y-e,H),(-x+e,y-e,H)],mat('t','top'))
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,H/2));o=bpy.context.object;o.scale=(W-.002,S-.002,H-.002);bpy.ops.object.transform_apply(scale=True)
bv=o.modifiers.new('b','BEVEL');bv.width=.014;bv.segments=4
m=bpy.data.materials.new('e');m.use_nodes=True;q=m.node_tree.nodes['Principled BSDF'];q.inputs['Base Color'].default_value=(.006,.006,.006,1) if k!='4' else (.027,.027,.029,1);q.inputs['Roughness'].default_value=.5;o.data.materials.append(m)
# студия: бесшовный тёплый серый фон
v=[];n=24;prof=[(-30,0),(7,0)]+[(7+5*math.sin(a),5-5*math.cos(a)) for a in [i*math.pi/2/n for i in range(1,n+1)]]+[(12,40)]
for yy,zz in prof: v+=[(-60,yy,zz),(60,yy,zz)]
me=bpy.data.meshes.new('bg');me.from_pydata(v,[],[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(prof)-1)]);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
bg=bpy.data.objects.new('bg',me);sc.collection.objects.link(bg);bg.rotation_euler[2]=math.radians(28)*M
m=bpy.data.materials.new('b');m.use_nodes=True;q=m.node_tree.nodes['Principled BSDF'];q.inputs['Base Color'].default_value=(.14,.134,.127,1);q.inputs['Roughness'].default_value=.7;me.materials.append(m)
def area(loc,to,sx,sy,p):
    loc=(loc[0]*M,)+tuple(loc[1:]);to=(to[0]*M,)+tuple(to[1:])
    l=bpy.data.lights.new('a','AREA');l.shape='RECTANGLE';l.size=sx;l.size_y=sy;l.energy=p;o=bpy.data.objects.new('a',l);o.location=loc;o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();sc.collection.objects.link(o)
area((-9,-9,8),(0,0,2),5,7,1900);area((12,-1,6),(2,0,2),3,8,1250);area((0,1,13),(0,0,0),8,5,650)
area((10,-13,4.5),(0,-1,2),3.5,9,1500);area((13,9,4.5),(2.6,0,2),4,9,650)
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;N=w.node_tree.nodes;L=w.node_tree.links
tc=N.new('ShaderNodeTexCoord');sp=N.new('ShaderNodeSeparateXYZ');rp=N.new('ShaderNodeValToRGB');L.new(tc.outputs['Generated'],sp.inputs[0]);L.new(sp.outputs[2],rp.inputs[0])
rp.color_ramp.elements[0].color=(.75,.75,.78,1);rp.color_ramp.elements[1].color=(.12,.12,.13,1);rp.color_ramp.elements[1].position=.5;L.new(rp.outputs[0],N['Background'].inputs[0]);N['Background'].inputs[1].default_value=.2
c=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',c);sc.collection.objects.link(co);sc.camera=co;c.lens=80
az=M*math.radians(41);d=17.5;tg=Vector((.3*M,0,1.8));co.location=tg+Vector((math.sin(az)*d,-math.cos(az)*d,4.0));co.rotation_euler=(tg-co.location).to_track_quat('-Z','Y').to_euler()
sc.render.engine='CYCLES';sc.cycles.samples=sm;sc.cycles.use_denoising=True;sc.cycles.max_bounces=5;sc.render.resolution_x=rx;sc.render.resolution_y=int(rx*.75);sc.view_settings.view_transform='Standard';sc.view_settings.exposure=.15
sc.render.image_settings.file_format='PNG';sc.render.filepath=os.getcwd()+'/'+out;bpy.ops.render.render(write_still=True)
