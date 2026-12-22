"""Studio photos of the exact model for the guide (Cycles): fluted taupe wall, stone podium, warm light.
python render.py model.glb out.png <shot> [width] [samples]   shots: see SHOTS. model.glb = output of export_web.py"""
import bpy, sys, math, numpy as np
from mathutils import Vector
glb, out, shot = sys.argv[1:4]; W = int(sys.argv[4]) if len(sys.argv) > 4 else 960; SPP = int(sys.argv[5]) if len(sys.argv) > 5 else 96
# target (m, Z up, front = -Y), distance, azimuth, elevation, attachment, head raised, bowl, lid, aspect, focal
SHOTS = dict(
 hook=((-.075, 0, .285), 1.08, -34, 9, 'hook', 1, 1, 0), beater=((-.075, 0, .285), 1.08, -34, 9, 'beater', 1, 1, 0), whisk=((-.075, 0, .285), 1.08, -34, 9, 'whisk', 1, 1, 0),
 grinder=((-.125, 0, .285), 1.3, -36, 11, 'grinder', 0, 0, 0), slicer=((-.125, 0, .30), 1.38, -36, 10, 'slicer', 0, 0, 0), roller=((-.125, 0, .225), 1.3, -38, 10, 'roller', 0, 0, 0), noodle=((-.125, 0, .225), 1.3, -38, 10, 'noodle', 0, 0, 0),
 planet=((-.09, 0, .33), .72, -48, -3, 'hook', 1, 1, 0), back=((.0, 0, .21), 1.45, 128, 14, None, 0, 1, 1), raised=((0, 0, .27), 1.6, -30, 12, 'beater', 1, 1, 0),
 blender=((.03, 0, .37), 1.35, -26, 9, 'blender', 0, 0, 0), front=((-.01, 0, .205), 1.35, -18, 8, None, 0, 1, 1), side=((-.0, 0, .215), 1.45, 158, 8, None, 0, 1, 1), top=((-.04, 0, .2), 1.35, -48, 38, None, 0, 1, 1),
 dial=((.115, 0, .125), .62, 10, 7, None, 0, 1, 1), timer=((.105, 0, .30), .6, 8, 5, None, 0, 1, 1), bowl=((-.11, 0, .2), .78, -30, 24, None, 0, 1, 1), port=((-.15, 0, .335), .72, -62, 14, None, 0, 1, 1))
T, D, AZ, EL, TOOL, UP, BOWL, LID = SHOTS[shot]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=glb)
def P(col, metal=0, rough=.5, **k):
    m = bpy.data.materials.new('x'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    for a, v in k.items(): b.inputs[a.replace('_', ' ')].default_value = v
    return m
def noise(m, scale, dist, detail=3, strength=.4):
    N, L = m.node_tree.nodes, m.node_tree.links; t = N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = detail; g = N.new('ShaderNodeNewGeometry'); L.new(g.outputs['Position'], t.inputs[0]); b = N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = strength; b.inputs['Distance'].default_value = dist; L.new(t.outputs[0], b.inputs['Height']); L.new(b.outputs[0], N['Principled BSDF'].inputs['Normal']); return m
def seams(m):  # joints of the body, before tilting
    N, L = m.node_tree.nodes, m.node_tree.links; b = N['Principled BSDF']; g = N.new('ShaderNodeAttribute'); g.attribute_name = 'rest'; s = N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Vector'], s.inputs[0])
    def M(op, a, c):
        q = N.new('ShaderNodeMath'); q.operation = op
        for i, v in enumerate((a, c)):
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            else: L.new(v, q.inputs[i])
        return q.outputs[0]
    x, y, z = s.outputs; near = lambda v, c, w: M('LESS_THAN', M('ABSOLUTE', M('SUBTRACT', v, c), 0), w)
    k = M('MAXIMUM', M('MULTIPLY', near(z, .2, .00055), M('GREATER_THAN', x, .02)), M('MAXIMUM', near(z, .4052, .0005), M('MULTIPLY', near(x, .012, .0004), M('GREATER_THAN', z, .4056))))
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L.new(k, mx.inputs[0]); mx.inputs[6].default_value = b.inputs['Base Color'].default_value[:]; mx.inputs[7].default_value = (.002, .002, .002, 1); L.new(mx.outputs[2], b.inputs['Base Color']); return m
def thin(tint, gloss):  # thin clear plastic / glass
    m = bpy.data.materials.new('thin'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); t = N.new('ShaderNodeBsdfTransparent'); t.inputs[0].default_value = (*tint, 1); g = N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = .04; f = N.new('ShaderNodeLayerWeight'); f.inputs[0].default_value = .35; q = N.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; q.inputs[1].default_value = gloss; L.new(f.outputs[1], q.inputs[0]); x = N.new('ShaderNodeMixShader'); L.new(q.outputs[0], x.inputs[0]); L.new(t.outputs[0], x.inputs[1]); L.new(g.outputs[0], x.inputs[2]); o = N.new('ShaderNodeOutputMaterial'); L.new(x.outputs[0], o.inputs[0]); return m
G = seams(noise(P((.105, .101, .097), .45, .44, Specular_IOR_Level=.5), 900, .0002, 1, .12)); steel = P((.82, .81, .80), 1, .1)
M = dict(graphite=G, chrome=P((.9, .9, .9), 1, .07), ringchrome=P((.85, .85, .85), 1, .2), cap=P((.8, .8, .8), 1, .26), mk=P((.02, .02, .02)), satin=P((.6, .6, .61), 1, .33), glassblk=P((.002, .002, .003), 0, .05), steel=steel, steel_in=P((.72, .72, .72), 1, .28), wire=P((.85, .85, .85), 1, .14),
 polish=P((.86, .86, .87), 1, .14), alu=P((.7, .71, .73), 1, .3), dark=P((.012, .012, .012), 0, .45), dark2=P((.012, .012, .012), 0, .4), blk=P((.01, .01, .01), 0, .35), shaftm=P((.8, .8, .8), 1, .18), capm=P((.006, .006, .006), 0, .8), groove=P((.002, .002, .002), 0, .9), holes=P((.01, .01, .01)), clip=P((.7, .72, .75), 0, .3),
 acrylic=thin((.93, .945, .96), .8), glassjar=thin((.93, .955, .95), .9), clear=thin((.93, .94, .95), .7), clear_edge=thin((.75, .78, .82), 1.0),
 dough=noise(P((.78, .56, .27), 0, .62, Subsurface_Weight=.25, Subsurface_Scale=.004), 70, .0012, 4, .35), meat=noise(P((.30, .075, .055), 0, .38, Subsurface_Weight=.3, Subsurface_Scale=.004), 260, .0012, 3, .6), veg=P((.86, .27, .025), 0, .4, Subsurface_Weight=.3, Subsurface_Scale=.003), smoothie=noise(P((.45, .07, .19), 0, .3, Subsurface_Weight=.3, Subsurface_Scale=.005), 160, .001, 3, .3), m_glow=P((.05, .06, .1), 0, .3))
M['m_glow'].node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (.08, .12, 1, 1); M['m_glow'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 2.2
objs = {o.name: o for o in bpy.data.objects if o.type == 'MESH'}; hinge = bpy.data.objects.new('hinge', None); sc.collection.objects.link(hinge); hinge.location = (.19, 0, .2); bpy.context.view_layer.update(); hs = []
for nm, o in list(objs.items()):
    g, m = nm.split('__')[0], nm.split('__')[1].split('.')[0]
    vis = (not g.startswith('att_') or (TOOL and g.replace('att_', '').replace('_food', '') == TOOL)) and (BOWL or g not in ('bowl', 'bowl_in', 'bowlparts')) and (LID or g != 'lid') and (g != 'portlines' or TOOL in (None, 'hook', 'beater', 'whisk', 'blender')) and (g != 'cap' or UP)
    if TOOL in ('hook', 'beater', 'whisk') and 'food' in g: vis = False
    if not vis: bpy.data.objects.remove(o); continue
    if m.startswith('m_') and m != 'm_glow':
        im = next(n.image for n in o.data.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE'); q = P((.012, .01, .01) if m == 'm_scale' else (.72, .71, .69), 0, .45); t = q.node_tree.nodes.new('ShaderNodeTexImage'); t.image = im; q.node_tree.links.new(t.outputs[1], q.node_tree.nodes['Principled BSDF'].inputs['Alpha'])
    else: q = M.get(m, M['dark'])
    o.data.materials.clear(); o.data.materials.append(q)
    if m == 'graphite':
        a = o.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); c = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', c); w = np.array(o.matrix_world); c = c.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]; a.data.foreach_set('vector', c.ravel())
    if g in ('head', 'portlines', 'lid') or g.startswith('att_'): hs.append(o)
    if g in ('bowl', 'bowl_in') : pass
# timer: blue panel with white digits
sys.path.insert(0, __file__.rsplit('/', 1)[0]); from PIL import Image, ImageDraw
im = Image.new('RGB', (1120, 808), (1, 1, 3)); d = ImageDraw.Draw(im); d.rounded_rectangle((92, 68, 1028, 448), 10, fill=(34, 22, 214)); SEG = {'0': 'abcdef', '1': 'bc', '5': 'afgcd', '3': 'abgcd', '2': 'abged'}; LN = dict(a=(0, 0, 1, 0), b=(1, 0, 1, 1), c=(1, 1, 1, 2), d=(0, 2, 1, 2), e=(0, 1, 0, 2), f=(0, 0, 0, 1), g=(0, 1, 1, 1))
sk = lambda x, y: (x + 34 - y * .1, y)
for i, ch in enumerate('1500'):
    ox = 168 + i * 200 + (72 if i > 1 else 0)
    for s in SEG[ch]: a, b, c, e = LN[s]; d.line([sk(ox + a * 116 + (c - a) * 18, 132 + b * 124 + (e - b) * 18), sk(ox + c * 116 - (c - a) * 18, 132 + e * 124 - (e - b) * 18)], fill=(238, 246, 255), width=26)
for y in (208, 308): x, _ = sk(562, y); d.ellipse((x - 15, y - 15, x + 15, y + 15), fill=(238, 246, 255))
from PIL import ImageFont; import glob
fp = next(iter(glob.glob('/usr/share/fonts/**/*Bold*.ttf', recursive=True)), None); fnt = ImageFont.truetype(fp, 46) if fp else ImageFont.load_default(46)
for i, cx in enumerate((320, 560, 800)):
    d.ellipse((cx - 82, 554, cx + 82, 718), outline=(190, 200, 245), width=7)
    if i == 0: d.text((cx, 636), 'TIME', font=fnt, fill=(190, 200, 245), anchor='mm')
    else:
        d.rectangle((cx - 30, 632, cx + 30, 640), fill=(190, 200, 245))
        if i == 1: d.rectangle((cx - 4, 606, cx + 4, 666), fill=(190, 200, 245))
im.save('/tmp/timer_%s.png' % shot)
gb = next(o for o in hs if o.name.startswith('head__glassblk')); fy = min((gb.matrix_world @ Vector(c)).y for c in gb.bound_box) - .0004
me = bpy.data.meshes.new('t'); hw, hh = .0285, .02055; me.from_pydata([(.1345 - hw, fy, .271 - hh), (.1345 + hw, fy, .271 - hh), (.1345 + hw, fy, .271 + hh), (.1345 - hw, fy, .271 + hh)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new()
for i, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[i].uv = q
o = bpy.data.objects.new('t', me); sc.collection.objects.link(o); q = P((0, 0, 0), 0, .1); t = q.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load('/tmp/timer_%s.png' % shot); b = q.node_tree.nodes['Principled BSDF']; q.node_tree.links.new(t.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.6; me.materials.append(q); hs.append(o)
# raise the head: cut the body along the seam
if UP:
    body = objs[next(n for n in objs if n.startswith('body'))]; bpy.ops.object.select_all(action='DESELECT'); body.select_set(True); bpy.context.view_layer.objects.active = body
    import bmesh
    up = body.copy(); up.data = body.data.copy(); sc.collection.objects.link(up)
    for ob, clear_in in ((body, False), (up, True)):
        bm = bmesh.new(); bm.from_mesh(ob.data); mi = ob.matrix_world.inverted(); r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=mi @ Vector((0, 0, .2)), plane_no=(mi.to_3x3() @ Vector((0, 0, 1))).normalized(), clear_inner=clear_in, clear_outer=not clear_in); bm.to_mesh(ob.data); bm.free()
        for p in ob.data.polygons: p.use_smooth = True
    capo = objs[next(n for n in objs if n.startswith('cap'))]; c2 = capo.copy(); sc.collection.objects.link(c2); hs += [up, c2]
    bpy.context.view_layer.update()
    for o in hs: mw = o.matrix_world.copy(); o.parent = hinge; o.matrix_parent_inverse = hinge.matrix_world.inverted(); o.matrix_world = mw
    hinge.rotation_euler = (0, math.radians(40), 0)
# attachment sits off the bowl axis, turned to show its shape
for o in hs:
    if TOOL in ('hook', 'beater', 'whisk') and o.name.startswith('att_'):
        for v in o.data.vertices: v.co.x += .024 if abs(o.matrix_world[0][0]) > .5 else 0
# set
def obj(name, v, f, m, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.materials.append(m); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    if smooth: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    return o
wallm = noise(P((.128, .092, .068), 0, .78), 60, .002, 4, .1); stone = noise(P((.30, .215, .16), 0, .8), 320, .0003, 4, .16)
N, L = stone.node_tree.nodes, stone.node_tree.links; vo = N.new('ShaderNodeTexNoise'); vo.inputs['Scale'].default_value = 420; ra = N.new('ShaderNodeValToRGB'); ra.color_ramp.elements[0].position = .32; ra.color_ramp.elements[0].color = (.19, .13, .095, 1); ra.color_ramp.elements[1].position = .62; ra.color_ramp.elements[1].color = (.36, .265, .2, 1); L.new(vo.outputs[0], ra.inputs[0]); L.new(ra.outputs[0], N['Principled BSDF'].inputs['Base Color'])
azr = math.radians(AZ); vs = []; fs = []; R = 1.35; pitch = 2 * math.pi / 150; seg = 14; n = 86
for i in range(n * seg + 1):
    a = (i / seg - n / 2) * pitch - azr; u = (i % seg) / seg; r = R - .03 * math.sqrt(max(0, 1 - (2 * u - 1) ** 2))
    for z in (-.06, 2.4): vs.append((math.sin(a) * r, math.cos(a) * r, z))
    if i: k = 2 * i; fs.append((k - 2, k, k + 1, k - 1))
obj('wall', vs, fs, wallm); obj('floor', [(-4, -4, -.055), (4, -4, -.055), (4, 4, -.055), (-4, 4, -.055)], [(0, 1, 2, 3)], P((.17, .118, .085), 0, .7), False)
prof = [(0, 0), (.40, 0), (.406, -.0015), (.41, -.007), (.41, -.055)]; vs = []; fs = []; K = 160
for r, z in prof:
    for i in range(K): vs.append((r * math.cos(2 * math.pi * i / K) - (.05 if TOOL in ('roller', 'noodle', 'slicer', 'grinder') else 0), r * math.sin(2 * math.pi * i / K), z - .0005))
for j in range(len(prof) - 1):
    for i in range(K): q = (i + 1) % K; fs.append((j * K + i, (j + 1) * K + i, (j + 1) * K + q, j * K + q))
obj('podium', vs, fs, stone)
# brushed end of the dial
import numpy as np
yy, xx = np.mgrid[-1:1:512j, -1:1:512j]; an = (np.arctan2(yy, xx) / (2 * math.pi)) % 1; st = [(0, .30), (.07, .92), (.13, .42), (.24, .7), (.33, .34), (.45, .6), (.56, .97), (.63, .36), (.75, .64), (.86, .3), (.94, .68), (1, .30)]
g_ = np.interp(an, *zip(*st)) + .03 * np.sin(np.hypot(xx, yy) * 400); Image.fromarray((np.dstack([g_, g_ * .985, g_ * .96]).clip(0, 1) * 235).astype('uint8')).save('/tmp/cap_%s.png' % shot)
kc = objs.get(next((n for n in objs if n.startswith('knob__cap')), ''))
if kc and kc.name in bpy.data.objects:
    ky = min((kc.matrix_world @ Vector(c)).y for c in kc.bound_box) - .0002; vs = [(.13, ky, .106)] + [(.13 + .0277 * math.cos(a), ky, .106 + .0277 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 97)[:-1]]
    q = P((.6, .6, .6), .35, .4); t = q.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load('/tmp/cap_%s.png' % shot); q.node_tree.links.new(t.outputs[0], q.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    kd = obj('kcap', vs, [(0, i + 1, (i + 1) % 96 + 1) for i in range(96)], q, False); uv = kd.data.uv_layers.new()
    for lp in kd.data.loops: v = kd.data.vertices[lp.vertex_index].co; uv.data[lp.index].uv = (.5 + (v.x - .13) / .0556, .5 + (v.z - .106) / .0556)
    obj('kmark', [(.1283, ky - .0002, .127), (.13, ky - .0002, .122), (.1317, ky - .0002, .127), (.13, ky - .0002, .1325)], [(0, 1, 2, 3)], M['mk'], False)
# a ceramic bowl that catches the food
if TOOL in ('grinder', 'slicer'):
    bx = -.335 if TOOL == 'grinder' else -.355; pr = [(0, .004), (.045, .004), (.048, 0), (.052, .004), (.075, .022), (.094, .05), (.1, .068), (.0975, .069), (.091, .051), (.072, .026), (.04, .012), (0, .011)]; vs = []; fs = []; K = 96
    for r, z in pr: vs += [(bx + r * math.cos(2 * math.pi * i / K), r * math.sin(2 * math.pi * i / K), z) for i in range(K)]
    for j in range(len(pr) - 1): fs += [(j * K + i, j * K + (i + 1) % K, (j + 1) * K + (i + 1) % K, (j + 1) * K + i) for i in range(K)]
    obj('dish', vs, fs, noise(P((.62, .55, .47), 0, .42), 90, .0006, 3, .2)); rg = np.random.default_rng(4); mt = M['meat' if TOOL == 'grinder' else 'veg']; hill = lambda r: .052 + .034 * (1 - (r / .088) ** 2)
    cu = bpy.data.curves.new('pile', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .0028 if TOOL == 'grinder' else .0014; cu.bevel_resolution = 2; cu.materials.append(mt)
    for i in range(420 if TOOL == 'grinder' else 700):
        r, a, d, Ln = .086 * math.sqrt(rg.random()), rg.random() * 6.283, rg.random() * 6.283, (.03 if TOOL == 'grinder' else .024) * (.6 + rg.random()); x, y = r * math.cos(a), r * math.sin(a); sp = cu.splines.new('BEZIER'); sp.bezier_points.add(3)
        for k, bp in enumerate(sp.bezier_points):
            q = k / 3; px, py = x + Ln * q * math.cos(d + q * (1.6 if TOOL == 'grinder' else .4)), y + Ln * q * math.sin(d + q * (1.6 if TOOL == 'grinder' else .4)); rr_ = min(math.hypot(px, py), .087); s_ = rr_ / max(math.hypot(px, py), 1e-6); bp.co = (bx + px * s_, py * s_, hill(rr_) + rg.random() * .006); bp.handle_left_type = bp.handle_right_type = 'AUTO'
    po = bpy.data.objects.new('pile', cu); sc.collection.objects.link(po)
# light: big warm key from the upper left, soft front fill, rim, pool on the wall
rot = lambda x, y, z: (x * math.cos(azr) + y * math.sin(azr) * 0 - y * math.sin(azr), x * math.sin(azr) + y * math.cos(azr), z)
def area(pos, to, size, e, col):
    l = bpy.data.lights.new('a', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size; l.energy = e; l.color = col; o = bpy.data.objects.new('a', l); sc.collection.objects.link(o); o.location = rot(*pos); o.rotation_euler = (Vector(to) - Vector(rot(*pos))).to_track_quat('-Z', 'Y').to_euler(); return o
c = (T[0], 0, .2)
area((-1.0, -1.05, 1.25), c, (.8, .8), 26, (1, .87, .72)); area((.9, -1.5, .7), c, (.5, 1.3), 8, (1, .93, .86)); area((-.15, -2.1, .55), c, (1.8, 1.0), 6, (1, .95, .9)); area((.95, .75, .9), c, (.25, 1.0), 9, (1, .8, .58)); area((-1.0, .6, .8), c, (.2, 1.0), 7, (1, .82, .6)); area((-.35, .55, 1.6), rot(-.25, 1.3, .5), (.3, .3), 9, (1, .78, .55))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.32, .25, .2, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .28
cam = bpy.data.cameras.new('c'); cam.lens = 52; cam.sensor_fit = 'VERTICAL'; cam.sensor_height = 30; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
el = math.radians(EL); t = Vector(T); co.location = t + Vector((math.sin(azr) * math.cos(el) * D, -math.cos(azr) * math.cos(el) * D, math.sin(el) * D)); co.rotation_euler = (t - co.location).to_track_quat('-Z', 'Y').to_euler(); cam.dof.use_dof = True; cam.dof.focus_distance = D - .06; cam.dof.aperture_fstop = 5.6
r = sc.render; r.engine = 'CYCLES'; r.resolution_x = W; r.resolution_y = W * 5 // 4; r.filepath = out; r.image_settings.file_format = 'PNG'
cy = sc.cycles; cy.samples = SPP; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .02; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.max_bounces = 10; cy.transparent_max_bounces = 24; cy.caustics_reflective = False; cy.caustics_refractive = False
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .55
bpy.ops.render.render(write_still=True)
