# two arms in knit sleeves that hold the ends of the pillow, lift it from the bed, let go and leave the frame
from pillow_lib import *
from mathutils import Matrix
FX,FY,ROLL=.5,.8,1.6
def skin():
    m=bpy.data.materials.new('skin'); m.use_nodes=True; t=m.node_tree; p=t.nodes['Principled BSDF']; p.inputs['Base Color'].default_value=srgb('#dcae95'); p.inputs['Roughness'].default_value=.48; p.inputs['Subsurface Weight'].default_value=.25; p.inputs['Subsurface Radius'].default_value=(1.2,.45,.25); p.inputs['Subsurface Scale'].default_value=.6
    n=N(t,'ShaderNodeTexNoise',i_Scale=1.6,i_Detail=5.0); t.links.new(N(t,'ShaderNodeTexCoord').outputs['Object'],n.inputs['Vector']); b=N(t,'ShaderNodeBump',i_Strength=.25,i_Distance=.06); t.links.new(n.outputs['Fac'],b.inputs['Height']); t.links.new(b.outputs[0],p.inputs['Normal']); return m
def make_hands():
    q=np.load(D+'hands_mesh.npz'); f=q['f']; out=[]; sk=skin(); cloth=simple('sleeve','#d9bfb2',.9)
    n,k=48,90; u=np.linspace(0,2*np.pi,n,endpoint=False); L=np.linspace(0,62,k)       # sleeve along -x of the hand frame, starts at the wrist
    for sx in (1,-1):
        M=lambda v,m=-sx:v*np.array([1,m,1])                                                   # left hand = mirrored right hand
        me=bpy.data.meshes.new('hand'); me.from_pydata(M(q['grip']).tolist(),[],f[:,::-sx].tolist()); me.materials.append(sk); o=bpy.data.objects.new('hand',me); bpy.context.collection.objects.link(o)
        o.shape_key_add(name='Basis'); s=o.shape_key_add(name='open'); s.data.foreach_set('co',M(q['open']).ravel()); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); z=o.modifiers.new('s','SUBSURF'); z.levels=z.render_levels=1
        r=(4.1+1.6*np.clip(L/40,0,1)+.35*np.exp(-(L/1.2)**2))[:,None]*(1+.05*np.sin(L*.9+1.3*np.sin(L*.31))[:,None]*np.cos(u*2+L[:,None]*.12)+.03*np.sin(L*1.7)[:,None]); V=np.stack([np.repeat((-4.6-L)[:,None],n,1),r*np.cos(u)*.95-.9,r*np.sin(u)*.85-4.0],2).reshape(-1,3)
        F=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(k-1) for j in range(n)]
        c=bpy.data.meshes.new('sl'); c.from_pydata(M(V).tolist(),[],F); c.polygons.foreach_set('use_smooth',[True]*len(F)); c.materials.append(cloth); so=bpy.data.objects.new('sleeve',c); so.modifiers.new('t','SOLIDIFY').thickness=.35; bpy.context.collection.objects.link(so); so.parent=o; out.append((sx,o,so))
    def upd(t,key,zp):
        g=key(t,[(0,0),(1.55,0),(1.95,1)]); a=key(t,[(0,0),(1.7,0),(2.7,1)])
        for sx,o,so in out:
            o.data.shape_keys.key_blocks['open'].value=g; hide=t>2.75; o.hide_render=so.hide_render=hide
            X=Vector((-sx*FX,FY,key(t,[(0,-.42),(.35,-.42),(1.5,.12)]))).normalized(); Z=Vector((-sx*ROLL,-.1,1)); Z=(Z-X*Z.dot(X)).normalized(); Y=Z.cross(X)          # forearms stay above the duvet, fingers point inward under the pillow, palm up
            zh=key(min(t,1.7),[(0,-57.2),(.35,-57.2),(1.7,-32)]); p=Vector((sx*(29.5+g*3+a*26),-10-a*30,zh-6+1-g*1.0-a*20))
            R=Matrix((X,Y,Z)).transposed(); o.matrix_world=Matrix.Translation(p)@R.to_4x4()
    return upd
