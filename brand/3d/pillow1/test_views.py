import sys,bpy; sys.path.insert(0,'.'); from pillow_lib import *
S='/tmp/claude-0/s/712538678099/scratchpad/'; bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene
w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=.35
s.render.engine='CYCLES'; s.cycles.samples=24; s.cycles.use_denoising=True; s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast'
area((-70,-60,110),70,260000); area((90,40,60),60,70000)
s.render.resolution_x,s.render.resolution_y=620,460
kind=sys.argv[1]; p=pillow(kind)
for n,loc in (('top',(0,-1,190)),('back',(0,185,48)),('etalon',(-95,-120,125)),('end',(-185,-20,35))):
    c=camera(loc,(0,0,0),82); s.render.filepath=S+f'v_{kind}_{n}.png'; bpy.ops.render.render(write_still=True)
