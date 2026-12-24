"""Для надписи под экраном -> track.json: форма корпуса (y по x) и матрица камеры на кадр. python track.py"""
import json,os,bpy,scene
from mathutils import Vector
sc,co,L=scene.setup(); sc.render.resolution_x=1080; sc.render.resolution_y=1920; T={}
def dg(): bpy.context.view_layer.update(); return bpy.context.evaluated_depsgraph_get()
scene.pose(60,co,L); g=dg(); xs=[9.4+.2*i for i in range(41)]
ys=[round(sc.ray_cast(g,Vector((x,-30,22.4)),Vector((0,1,0)))[1].y,4) for x in xs]
for f in range(28,112):
    scene.pose(f,co,L); g=dg(); T[f]=[round(v,6) for i in (0,1,3) for v in (co.calc_matrix_camera(g,x=1080,y=1920)@co.matrix_world.inverted())[i]]
json.dump({'xs':xs,'ys':ys,'P':T},open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'track.json'),'w'))
