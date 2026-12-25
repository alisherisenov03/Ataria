# Studio detail shots.  usage: studio.py shot f0 f1 outdir [scale] [samples]     shots: b1..b4 butterfly, w1..w4 wave; 96 frames each at 24 fps
import sys,os,math; R3=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[R3+'/pillow2_wave',R3+'/pillow1']; from wave_lib import *
from mathutils import Quaternion
SH=sys.argv[1]; F0,F1=int(sys.argv[2]),int(sys.argv[3]); OUT=sys.argv[4]; SC=float(sys.argv[5]) if len(sys.argv)>5 else .5; SP=int(sys.argv[6]) if len(sys.argv)>6 else 12; N_=96
bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; r=s.render; r.engine='CYCLES'; c=s.cycles; c.samples=SP; c.use_denoising=True; c.max_bounces=4; c.diffuse_bounces=2; c.transparent_max_bounces=6; c.use_adaptive_sampling=True; c.adaptive_threshold=.05; r.use_persistent_data=True
s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - High Contrast'; r.resolution_x,r.resolution_y=int(1080*SC),int(1920*SC)
B=SH[0]=='b'; back,glow=('#4d4037','#d2b797') if B else ('#262e3f','#a7b5d0')
w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; g=w.node_tree.nodes['Background']; g.inputs[0].default_value=srgb('#cfc6bd' if B else '#b9c3d6'); g.inputs[1].default_value=.05
# seamless backdrop: half cylinder + floor, all matte
n=60; a=np.linspace(-math.pi,math.pi,n); prof=[(330,260),(330,-40),(318,-72),(290,-92),(240,-100),(0.1,-100)]; V=[(rr*math.cos(t),rr*math.sin(t),z) for rr,z in prof for t in a]; F=[(i*n+j,i*n+j+1,(i+1)*n+j+1,(i+1)*n+j) for i in range(len(prof)-1) for j in range(n-1)]
me=bpy.data.meshes.new('bd'); me.from_pydata(V,[],F); me.polygons.foreach_set('use_smooth',[True]*len(F)); me.materials.append(simple('bd',back,.7)); o=bpy.data.objects.new('bd',me); bpy.context.collection.objects.link(o)
root=bpy.data.objects.new('root',None); bpy.context.collection.objects.link(root)
body=pillow('basic') if B else wave(); body.parent=root; foam=None
if SH[1]=='4':                                     # light line travels along the pillow and shows the foam core
    foam=foam_butterfly() if B else foam_wave(); foam.parent=root; clip=[]
    for ob in [body]+list(body.children):
        for m in ob.data.materials:
            t=m.node_tree; ou=[k for k in t.nodes if k.type=='OUTPUT_MATERIAL'][0]; src=ou.inputs[0].links[0].from_socket; at=N(t,'ShaderNodeTexCoord'); at.object=root; X=N(t,'ShaderNodeSeparateXYZ'); t.links.new(at.outputs['Object'],X.inputs[0]); val=N(t,'ShaderNodeValue'); clip.append(val)
            on=math_(t,'GREATER_THAN',X.outputs[0],val.outputs[0]); mx=N(t,'ShaderNodeMixShader'); t.links.new(on,mx.inputs[0]); t.links.new(N(t,'ShaderNodeBsdfTransparent').outputs[0],mx.inputs[1]); t.links.new(src,mx.inputs[2]); t.links.new(mx.outputs[0],ou.inputs[0])
sm=lambda u:(lambda t:t*t*(3-2*t))(min(max(u,0),1))
# camera: a = angle round the vertical axis (0 = sleeping face, 180 = underside), e = elevation, d = distance, (y,z) = aim point, roll = lean of the pillow
P=dict(b1=dict(a=(-52,38),e=(6,2),d=(168,146),y=(0,0),z=(-2,1),roll=(-14,-7),lens=50,f=.02),
 b2=dict(a=(-30,-46),e=(14,4),d=(50,46),y=(-9,-11),z=(20,-6),roll=(-6,-6),lens=60,f=.05),
 b3=dict(a=(150,186),e=(8,0),d=(150,62),y=(0,0),z=(0,13),roll=(8,2),lens=50,f=.03),
 b4=dict(a=(-34,-10),e=(8,4),d=(158,146),y=(0,0),z=(0,0),roll=(-10,-6),lens=50,f=.02),
 w1=dict(a=(-62,26),e=(40,14),d=(158,140),y=(0,0),z=(0,0),roll=(-16,-8),lens=50,f=.02),
 w2=dict(a=(-24,20),e=(48,40),d=(52,48),y=(9,-9),z=(24,24),roll=(-5,-5),lens=60,f=.05),
 w3=dict(a=(152,184),e=(8,0),d=(150,56),y=(0,0),z=(0,-19),roll=(8,0),lens=50,f=.03),
 w4=dict(a=(-38,-10),e=(30,18),d=(152,140),y=(0,0),z=(0,0),roll=(-12,-7),lens=50,f=.02))[SH]
cam=camera((-200,0,0),(0,0,0),P['lens']); cam.data.dof.use_dof=True; cam.data.dof.aperture_fstop=P['f']*1.0
rig=bpy.data.objects.new('rig',None); bpy.context.collection.objects.link(rig)
key=area((-120,-95,95),55,230000,'#fff6ec'); fill=area((-130,110,10),120,26000,'#f1ecff' if B else '#dfe8ff'); rim1=area((95,95,70),45,210000,'#ffe2bd' if B else '#cfdcff'); rim2=area((90,-110,-10),40,90000,'#ffe9cf' if B else '#dbe4ff')
for l in (key,fill,rim1,rim2): l.parent=rig; l.visible_camera=False
bg=area((210,0,-20),10,0,glow); sp=bpy.data.lights.new('sp','POINT'); sp.energy=520000; sp.color=srgb(glow)[:3]; sp.shadow_soft_size=30; so=bpy.data.objects.new('sp',sp); bpy.context.collection.objects.link(so)      # soft halo on the backdrop, stays behind the pillow
os.makedirs(OUT,exist_ok=True); r.image_settings.file_format='JPEG'; r.image_settings.quality=95; L_=lambda k,u:P[k][0]+(P[k][1]-P[k][0])*u
for f in range(F0,F1):
    p=f'{OUT}/{f:04d}.jpg'
    if os.path.exists(p): continue
    t=f/(N_-1); u=.75*t+.25*sm(t); up=Quaternion((0,1,0),math.radians(-90)); root.rotation_mode='QUATERNION'; root.rotation_quaternion=Quaternion((1,0,0),math.radians(L_('roll',u)))@up; root.location=(0,0,.8*math.sin(f/24*1.4))
    a,e,d=math.radians(L_('a',u)),math.radians(L_('e',u)),L_('d',u); tg=Vector((0,L_('y',u),L_('z',u))); di=Vector((-math.cos(e)*math.cos(a),math.cos(e)*math.sin(a),math.sin(e))); cam.location=tg+di*d; look(cam,tg); cam.data.dof.focus_distance=d-7
    rig.rotation_euler=(0,0,-a+math.radians(-10+20*t)); so.location=(-di.x*215,-di.y*215,20)
    if foam:
        x=-36+72*sm((t-.12)/.62)
        for k in clip: k.outputs[0].default_value=x
    r.filepath=p; bpy.ops.render.render(write_still=True)
