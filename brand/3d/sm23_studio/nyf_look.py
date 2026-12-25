import bpy
def look():
    m=bpy.data.materials['ny_night'].node_tree; e=[n for n in m.nodes if n.type=='EMISSION'][0]; e.inputs[0].default_value=(.13,.19,.34,1); r=[n for n in m.nodes if n.type=='MAP_RANGE'][0]; r.inputs[3].default_value=.115; r.inputs[4].default_value=.022
    [n for n in bpy.data.materials['ny_bulb'].node_tree.nodes if n.type=='EMISSION'][0].inputs[1].default_value=26
