"""Положение нижнего края экрана в кадре -> track.json (подпись едет вместе с экраном). python track.py"""
import json,os,bpy,scene
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view as wv
sc,co,L=scene.setup(); sc.render.resolution_x=1080; sc.render.resolution_y=1920; T={}
for f in range(40,104):
    scene.pose(f,co,L); bpy.context.view_layer.update(); p=wv(sc,co,Vector((13.4,-9.2,24.35))); T[f]=[round(p.x,5),round(1-p.y,5)]
json.dump(T,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'track.json'),'w'))
