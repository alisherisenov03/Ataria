"""Живая фактура поверх материалов: сканы настоящих поверхностей (ambientCG, CC0), отпечатки, царапины, лёгкая волна металла."""
import bpy, os
D=os.path.dirname(os.path.abspath(__file__))+'/tex/real/'
def img(n): i=bpy.data.images.load(D+n,check_existing=True); i.colorspace_settings.name='sRGB' if n=='marble.jpg' else 'Non-Color'; return i
def bsdf(m): return [n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0]
def tex(m,name,cm,coord='Object',off=0,st=(1,1,1)):
    N,L=m.node_tree.nodes,m.node_tree.links
    if coord=='Object': g=N.new('ShaderNodeTexCoord').outputs['Object']
    else: g=N.new('ShaderNodeNewGeometry').outputs['Position']
    mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=tuple(s/cm for s in st); mp.inputs['Location'].default_value=(off,off*.7,off*.3); L.new(g,mp.inputs[0])
    t=N.new('ShaderNodeTexImage'); t.image=img(name); t.projection='BOX'; t.projection_blend=.25; L.new(mp.outputs[0],t.inputs[0]); return t.outputs[0]
def ma(m,op,a,b,clamp=False):
    q=m.node_tree.nodes.new('ShaderNodeMath'); q.operation=op; q.use_clamp=clamp
    for i,v in enumerate((a,b)):
        if isinstance(v,(int,float)): q.inputs[i].default_value=v
        else: m.node_tree.links.new(v,q.inputs[i])
    return q.outputs[0]
def metal(m,prints=.10,scr=.10,wave=.010,wscale=.30,brush=None,coord='Object',cm=11,fine=.35):
    """prints, scr: добавка к шероховатости; wave: глубина волны, см (зеркало перестаёт быть идеальным); brush: (доля, длина плитки)"""
    b=bsdf(m); N,L=m.node_tree.nodes,m.node_tree.links; r=b.inputs['Roughness']; base=r.links[0].from_socket if r.links else r.default_value
    out=ma(m,'ADD',ma(m,'MULTIPLY',tex(m,'prints.jpg',cm*1.3,coord,3.1),prints),ma(m,'MULTIPLY',tex(m,'scratch.jpg',cm,coord,.4),scr)); out=ma(m,'ADD',base,out)
    if brush: out=ma(m,'ADD',out,ma(m,'MULTIPLY',ma(m,'SUBTRACT',tex(m,'brush.jpg',brush[1],coord),.45),brush[0]))
    L.new(ma(m,'MAXIMUM',out,.03),r)
    g=N.new('ShaderNodeTexCoord').outputs['Object'] if coord=='Object' else N.new('ShaderNodeNewGeometry').outputs['Position']
    n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=wscale; n.inputs['Detail'].default_value=1.5; L.new(g,n.inputs[0])
    nm=b.inputs['Normal']; prev=nm.links[0].from_socket if nm.links else None
    bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=1; bp.inputs['Distance'].default_value=wave; L.new(n.outputs[0],bp.inputs['Height'])
    if prev: L.new(prev,bp.inputs['Normal'])
    b2=N.new('ShaderNodeBump'); b2.inputs['Strength'].default_value=fine; b2.inputs['Distance'].default_value=.0015
    L.new(tex(m,'brush.jpg',brush[1],coord) if brush else tex(m,'scratch.jpg',cm,coord,.4),b2.inputs['Height']); L.new(bp.outputs[0],b2.inputs['Normal']); L.new(b2.outputs[0],nm)
def marble(m):
    b=bsdf(m); N,L=m.node_tree.nodes,m.node_tree.links; c=tex(m,'marble.jpg',96,'Position',.37)
    x=N.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1; x.inputs[7].default_value=(.62,.49,.35,1); L.new(c,x.inputs[6]); L.new(x.outputs[2],b.inputs['Base Color'])
    b.inputs['Roughness'].default_value=.13; metal(m,.11,.05,.004,.12,None,'Position',34)
def apply():
    M=bpy.data.materials
    for m in M:
        n=m.name.split('.')[0]
        if n=='marble': marble(m)
        elif n=='skirt': metal(m,.05,.05,.004,.5,cm=8)
        elif n=='chrome3': metal(m,.10,.08,.016,.28)
        elif n=='sheet': metal(m,.05,.05,.018,.22,(.34,13))
        elif n in('chrome','ringchrome'): metal(m,.05,.04,.002,.4,cm=12,fine=.05)
        elif n in('pol','chr2','wire2'): metal(m,.08,.08,.005,.5,cm=8)
        elif n=='steel': metal(m,.05,.05,.010,.16,cm=16)
        elif n in('cast','brush','satin2'): metal(m,.08,.12,.006,.5,cm=9)
        elif n=='blackpl': metal(m,.12,.10,.004,.4)
