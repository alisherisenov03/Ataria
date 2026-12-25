import sys,json,bpy,ny,nyp2,live as l,numpy as np
from bpy_extras.object_utils import world_to_camera_view as wc
from mathutils import Vector
V=ny.V; ny.build(); l.show('mixer'); ny.show_digit(0)
ob=[o for o in bpy.data.objects if any(s.material and s.material.name=='m_disp' for s in o.material_slots)]; print([(o.name,len(o.data.vertices),o.hide_render) for o in ob])
o=[q for q in ob if not q.hide_render][0]; me=o.data; bpy.context.view_layer.update(); W=np.array([o.matrix_world@v.co for v in me.vertices]); uv=me.uv_layers.active
im=[n for n in bpy.data.materials['m_disp'].node_tree.nodes if n.type=='TEX_IMAGE'][0].image; print(im.filepath,tuple(im.size))
P={}
if uv:
    for lp in me.loops: P[tuple(np.round(uv.data[lp.index].uv,3))]=lp.vertex_index
uvs=np.array(list(P)); idx=[]
for c in ((0,0),(1,0),(1,1),(0,1)): idx.append(P[tuple(uvs[np.argmin(((uvs-c)**2).sum(1))])]); print(c,uvs[np.argmin(((uvs-c)**2).sum(1))],W[idx[-1]])
sc=bpy.context.scene; sc.render.resolution_x,sc.render.resolution_y=720,1280; sc.render.resolution_percentage=100; J=[]
for f in range(0,97,2):
    c=nyp2.cin(f/24); nyp2.camarc(c,V(-22,-24,17),V(-22,-24,17.5),-90,-87.5,232,208,62,58,50,50,V(-10,-44,18),3.6); bpy.context.view_layer.update(); q=[wc(sc,l.co,Vector(W[i])) for i in idx]; J.append([(p.x*720,(1-p.y)*1280) for p in q])
json.dump({'q':J,'im':bpy.path.abspath(im.filepath)},open('../nyb/disp.json','w')); print(J[0],J[-1])
