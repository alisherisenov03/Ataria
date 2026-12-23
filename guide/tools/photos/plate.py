"""Set for the machine photos, same as the dish photos: dark fluted wall, round stone table, warm light from the upper left (Blender Cycles).
python plate.py out.png el_deg frame_width_m u v [az] [radius] [width_px] [aspect] [blur]   (u, v) = where the middle of the machine's foot stands in the frame, 0-1 from the top left"""
import bpy, sys, math, os
from mathutils import Vector
A = sys.argv[1:]; out = A[0]; el, fw, u, v = map(float, A[1:5]); az = float(A[5]) if len(A) > 5 else 0; R = float(A[6]) if len(A) > 6 else .62; W = int(A[7]) if len(A) > 7 else 960; asp = float(A[8]) if len(A) > 8 else 1.25; fst = float(A[9]) if len(A) > 9 else 2.8
PH = os.environ.get('PH', '/tmp/claude-0/s/104110141697/scratchpad/ph/')
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def mat(col, rough): m = bpy.data.materials.new('m'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; return m, m.node_tree.nodes, m.node_tree.links, b
def obj(n, vs, fs, m, smooth=True):
    me = bpy.data.meshes.new(n); me.from_pydata(vs, [], fs); me.materials.append(m); me.polygons.foreach_set('use_smooth', [smooth] * len(me.polygons)); o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); return o
# stone: fine plaster grain, warm grey-brown
stone, N, L, b = mat((.3, .2, .15), .82)
tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.15,) * 3; L.new(tc.outputs['Object'], mp.inputs[0])
im = N.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(PH + 'pw-diff.jpg'); im.projection = 'BOX'; im.projection_blend = .2; L.new(mp.outputs[0], im.inputs[0])
hs = N.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 0; L.new(im.outputs[0], hs.inputs['Color'])
rp = N.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = .3; rp.color_ramp.elements[0].color = (.115, .078, .056, 1); rp.color_ramp.elements[1].position = .78; rp.color_ramp.elements[1].color = (.40, .29, .215, 1); L.new(hs.outputs[0], rp.inputs[0])
ns = N.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 7; ns.inputs['Detail'].default_value = 5; L.new(tc.outputs['Object'], ns.inputs[0]); mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'SOFT_LIGHT'; mx.inputs[0].default_value = .5; L.new(rp.outputs[0], mx.inputs[6]); L.new(ns.outputs[0], mx.inputs[7]); L.new(mx.outputs[2], b.inputs['Base Color'])
nm = N.new('ShaderNodeTexImage'); nm.image = bpy.data.images.load(PH + 'pw-nor_gl.jpg'); nm.image.colorspace_settings.name = 'Non-Color'; nm.projection = 'BOX'; L.new(mp.outputs[0], nm.inputs[0]); bw = N.new('ShaderNodeBump'); bw.inputs['Strength'].default_value = .12; bw.inputs['Distance'].default_value = .002; L.new(hs.outputs[0], bw.inputs['Height']); L.new(bw.outputs[0], b.inputs['Normal'])
cy0 = .0; K = 256; prof = [(0, 0), (R - .012, 0), (R - .005, -.002), (R - .001, -.007), (R, -.014), (R, -.16)]; vs = []; fs = []
for r, z in prof: vs += [(r * math.cos(2 * math.pi * i / K), r * math.sin(2 * math.pi * i / K) + cy0, z) for i in range(K)]
for j in range(len(prof) - 1): fs += [(j * K + i, (j + 1) * K + i, (j + 1) * K + (i + 1) % K, j * K + (i + 1) % K) for i in range(K)]
obj('table', vs, fs, stone)
# fluted wall
wall, N, L, b = mat((.105, .066, .043), .62); ns = N.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 5; mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (14, 14, .5); tc = N.new('ShaderNodeTexCoord'); L.new(tc.outputs['Object'], mp.inputs[0]); L.new(mp.outputs[0], ns.inputs[0]); rp = N.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = (.078, .048, .031, 1); rp.color_ramp.elements[1].color = (.15, .097, .064, 1); L.new(ns.outputs[0], rp.inputs[0]); L.new(rp.outputs[0], b.inputs['Base Color'])
WR = R + .5; p = .036; vs = []; fs = []; seg = 12; n = int(2.9 * WR / p); a0 = math.radians(az)
for i in range(n * seg + 1):
    a = (i / seg - n / 2) * p / WR + a0 * 0; q = (i % seg) / seg; r = WR - .017 * math.sqrt(max(0, 1 - (2 * q - 1) ** 2)) - (0 if .06 < q < .94 else -.006)
    for z in (-1, 2.2): vs.append((math.sin(a) * r, math.cos(a) * r, z))
    if i: k = 2 * i; fs.append((k - 2, k, k + 1, k - 1))
obj('wall', vs, fs, wall); fl = mat((.07, .046, .032), .8)[0]; obj('floor', [(-4, -4, -.75), (4, -4, -.75), (4, 4, -.75), (-4, 4, -.75)], [(0, 1, 2, 3)], fl, False)
def area(pos, to, size, e, col):
    l = bpy.data.lights.new('a', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size; l.energy = e; l.color = col; o = bpy.data.objects.new('a', l); sc.collection.objects.link(o); o.location = pos; o.rotation_euler = (Vector(to) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
area((-1.05, -.35, 1.35), (.05, 0, 0), (.7, .7), 23, (1, .85, .70)); area((-.55, .35, 1.75), (-.15, WR, .35), (.3, .3), 11, (1, .80, .60)); area((1.0, -1.2, 1.1), (0, .1, .1), (1.2, 1.0), 5, (1, .92, .84))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.34, .26, .2, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .22
# camera: long lens, the origin lands on (u, v)
D = 2.05; hf = 2 * math.atan(fw / 2 / D); vf = 2 * math.atan(math.tan(hf / 2) * asp); e = math.radians(el)
cam = bpy.data.cameras.new('c'); cam.sensor_fit = 'HORIZONTAL'; cam.sensor_width = 36; cam.lens = 18 / math.tan(hf / 2); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
co.location = (0, -math.cos(e) * D, math.sin(e) * D); off = math.atan((v - .5) * 2 * math.tan(vf / 2)); co.rotation_euler = (math.pi / 2 - e + off, 0, 0); cam.shift_x = .5 - u
cam.dof.use_dof = True; cam.dof.focus_distance = D; cam.dof.aperture_fstop = fst
r = sc.render; r.engine = 'CYCLES'; r.resolution_x = W; r.resolution_y = round(W * asp); r.filepath = out; c = sc.cycles; c.samples = int(os.environ.get('SPP', 48)); c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 5
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = float(os.environ.get('EV', .55)); bpy.ops.render.render(write_still=True)
