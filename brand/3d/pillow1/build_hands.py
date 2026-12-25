# rigged hand (webxr generic-hand, MIT) -> posed meshes "grip" and "open" in a hand frame: x=inward along fingers, y=thumb side, z=palm normal (cm)
import sys,math; from pillow_lib import *
from mathutils import Matrix
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=D+'assets/hand_right.glb')
arm=next(o for o in bpy.data.objects if o.type=='ARMATURE'); me=next(o for o in bpy.data.objects if 'hand' in o.name.lower()); vl=bpy.context.view_layer
F=('index-finger','middle-finger','ring-finger','pinky-finger')
def rot(b,axis,deg):
    p=arm.pose.bones[b]; vl.update(); W=arm.matrix_world@p.matrix; h=W.translation.copy(); R=Matrix.Translation(h)@Matrix.Rotation(math.radians(deg),4,Vector(axis))@Matrix.Translation(-h); p.matrix=arm.matrix_world.inverted()@R@W; vl.update()
def pose(c1,c2,c3,tz,ty,t2):
    for p in arm.pose.bones: p.matrix_basis=Matrix()
    for i,f in enumerate(F):
        for j,a in (('phalanx-proximal',c1+2*i),('phalanx-intermediate',c2+2*i),('phalanx-distal',c3)): rot(f'{f}-{j}',(0,1,0),a)
    rot('thumb-metacarpal',(0,0,1),tz); rot('thumb-metacarpal',(0,1,0),ty); rot('thumb-phalanx-distal',(1,0,0),t2)
    e=me.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); v=np.array([me.matrix_world@x.co for x in e.vertices])*100
    return np.c_[-v[:,2],v[:,1],-v[:,0]].astype(np.float32)
grip=pose(14,22,18,50,0,-25); opn=pose(-4,10,10,5,0,4)
m=me.data; m.calc_loop_triangles(); f=np.array([t.vertices for t in m.loop_triangles])
# weld glTF seam duplicates
_,ix,inv=np.unique(np.round(grip,3),axis=0,return_index=True,return_inverse=True); f=inv.ravel()[f]; f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])]
np.savez_compressed(D+'hands_mesh.npz',grip=grip[ix],open=opn[ix],f=f.astype(np.int32)); print(len(ix),grip[ix].min(0).round(1),grip[ix].max(0).round(1))
