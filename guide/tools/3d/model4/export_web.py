"""AT-SM23 for the guide's 3D viewer: exact body from studio_model.py (signed-distance shape measured on real photos,
source: branch claude/fervent-wright-rwdqps, brand/3d/sm23_studio) + all 8 attachments modelled from refs/10-21.
Units cm, X: bowl left (-), column right (+), front = -Y, Z up. Run: python export_web.py out.glb   (pip install bpy==5.2.3 numpy scipy scikit-image fast-simplification)"""
import sys, os, re, math, numpy as np
D = os.path.dirname(os.path.abspath(__file__))
src = open(D + '/studio_model.py').read()
# lighter meshes for the web
for a, b in ((r'n=256', 'n=112'), (r"'Y',360", "'Y',200"), (r"'Y',256", "'Y',96"), (r"'Y',192", "'Y',96"), (r'n=192,knurl', 'n=96,knurl'), (r'257\)\[:-1\]', '113)[:-1]'), (r'segments=20,ring_count=12', 'segments=10,ring_count=6'), (r'res=12', 'res=5'), (r'res=8\)', 'res=4)')):
    src = re.sub(a, b, src)
# the head is wider over the bowl and narrows behind it (refs 03, 11, 19, 20)
src = src.replace('def sdf(x,y,z):', 'def waist(x): return .8*(1-step(-10.5,-3.5,x))\ndef sdf(x,y,z):\n    w8=waist(x)*step(26,31,z)', 1)
src = src.replace('8.5+.3*w,7.4,6.4)', '7.75+.25*w+w8,8.2,6.6)').replace('w=step(24.5,30.5,z)','w=step(20.5,33,z)').replace('19.75+.85*w','19.5+1.1*w').replace('19.15-x','18.7-x').replace('8.45,7.1,6.1)', '7.7+w8,8.0,6.4)').replace('7.9,6.7,5.7)', '7.15+w8,7.5,5.9)')
src = src.replace('return smax(smin(bd,base,(.3+1.2*step(4,10,x))*k),.5-z,.3)', 'return smax(smax(smin(bd,base,(.3+1.2*step(4,10,x))*k),.5-z,.3), -np.maximum(np.sqrt((x-BX)**2+y**2)-7.6,np.maximum(6.3-z,z-16)), .4)').replace('y0=fy(kx,kz)\n', 'y0=fy(kx,kz)-.75\n')  # deeper seat for the bowl (ref 10, 11)
src = src.replace("os.path.abspath(__file__)", "%r" % (D + '/studio_model.py'))
G = {}
exec(compile(src, 'studio_model', 'exec'), G)
bpy, bmesh = G['bpy'], G['bmesh']; from mathutils import Vector
lathe, fil, tube, bez, plate, rr2, P, sdf = (G[k] for k in 'lathe fil tube bez plate rr2 P sdf'.split())
bpy.ops.wm.read_factory_settings(use_empty=True)
B = G['build'](); BX = G['BX']

# ---- body: simplify, then take exact normals from the shape itself
import fast_simplification as fs
me = B.data; n = len(me.vertices); v = np.empty(n * 3); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
f = np.array([p.vertices[:] for p in me.polygons]); print('body', len(v), len(f))
v2, f2 = fs.simplify(v.astype(np.float32), f.astype(np.int32), target_count=46000, agg=3); v2 = v2.astype(float)
e = .06; nn = np.empty_like(v2)
for a in range(3):
    q = v2.copy(); q[:, a] += e; w = v2.copy(); w[:, a] -= e; nn[:, a] = sdf(*q.T) - sdf(*w.T)
nn /= np.linalg.norm(nn, axis=1)[:, None] + 1e-9
mat = me.materials[0]; m2 = bpy.data.meshes.new('body'); m2.from_pydata(v2.tolist(), [], f2.tolist()); m2.polygons.foreach_set('use_smooth', [True] * len(m2.polygons)); m2.normals_split_custom_set_from_vertices(nn.tolist()); m2.materials.append(mat); B.data = m2
# cut surface for the tilting head (seam at z = 20)
from skimage.measure import find_contours
X = np.arange(-2, 22, .1); Y = np.arange(-10, 10, .1); xx, yy = np.meshgrid(X, Y, indexing='ij'); c = max(find_contours(sdf(xx, yy, np.full_like(xx, 20.0)), 0), key=len)[::3]
poly = [(X[0] + p[0] * .1, Y[0] + p[1] * .1, 20.0) for p in c[:-1]]
cm = bpy.data.meshes.new('cap'); cm.from_pydata(poly, [], [tuple(range(len(poly)))]); G['add']('cap', cm, P('capm', (.01, .01, .01))[0], False)

for o in list(bpy.data.objects):
    if o.name.split('.')[0] in ('w', 'hubw', 'piv_whisk', 'piv_knob', 'disp'):
        if o.name.startswith('piv_knob'):
            for k in o.children: mw = k.matrix_world.copy(); k.parent = None; k.matrix_world = mw
        bpy.data.objects.remove(o)

# ---- attachments
pol = P('polish', (.9, .9, .9), 1, .12)[0]; sat = P('alu', (.75, .76, .78), 1, .3)[0]; dk = P('blk', (.02, .02, .02), 0, .4)[0]; acr = P('acrylic', (.9, .92, .95))[0]; gls = P('glassjar', (.9, .95, .95))[0]
dough = P('dough', (.9, .78, .5), 0, .7)[0]; holes = P('holes', (.03, .03, .03))[0]; meat = P('meat', (.6, .12, .1), 0, .5)[0]; veg = P('veg', (.95, .4, .06), 0, .5)[0]; smooth_ = P('smoothie', (.72, .2, .42), 0, .5)[0]
cur = []
def T(name, objs):  # parent everything under one named empty
    e = bpy.data.objects.new('att_' + name, None); bpy.context.scene.collection.objects.link(e)
    for o in objs: o.parent = e
    return e
def cylx(name, r0, r1, x0, x1, m, z, y=0, n=48, knurl=0):
    vs = []; fs = []
    for x, r in ((x0, r0), (x1, r1)):
        for i in range(n): a = 2 * math.pi * i / n; q = r + (knurl if i % 2 else 0); vs.append((x, y + q * math.cos(a), z + q * math.sin(a)))
    for i in range(n): j = (i + 1) % n; fs.append((i, j, n + j, n + i))
    fs += [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); o = G['add'](name, me, m); me.set_sharp_from_angle(angle=math.radians(30)); return o
def lx(name, prof, m, z, n=64):  # lathe around a horizontal axis; prof = (radius, x)
    o = lathe(name, prof, m, (0, 0, 0), n=n)
    for v in o.data.vertices: x, y, h = v.co; v.co = (h, y, z + x)
    o.data.update(); return o
def prism(name, ring, x0, x1, m, bev=.12):  # ring in YZ, extruded along X
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new((x0, y, z)) for y, z in ring]); r = bmesh.ops.extrude_face_region(bm, geom=[f])
    for g in r['geom']:
        if isinstance(g, bmesh.types.BMVert): g.co.x = x1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); ed = [e for e in bm.edges if abs(e.verts[0].co.x - e.verts[1].co.x) < 1e-6]
    bmesh.ops.bevel(bm, geom=ed, offset=bev, segments=2, profile=.5, affect='EDGES'); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = G['add'](name, me, m); me.set_sharp_from_angle(angle=math.radians(35)); return o
def surf(name, rows, m, close=False):
    vs = [p for r in rows for p in r]; w = len(rows[0]); fs = []
    for j in range(len(rows) - 1):
        for i in range(w if close else w - 1): k = (i + 1) % w; fs.append((j * w + i, j * w + k, (j + 1) * w + k, (j + 1) * w + i))
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); return G['add'](name, me, m)

# shaft and cover under the head
lathe('hub', fil([(0, 28.05), (5.2, 28.05), (5.4, 28.4)], .1), P('dark2', (.02, .02, .02))[0], (BX, 0, 0), n=80)
lathe('hub', fil([(.62, 28.3), (.62, 27.0), (0, 26.9)], .08), P('shaftm', (.8, .8, .8), 1, .2)[0], (BX + 2.4, 0, 0), n=32)
Z0 = 28.0  # top of the sockets, on the shaft under the head; the whole group turns around x = BX
def hook():
    s, ax, py0 = .0262, 192, 672; Pt = lambda px, py, dy=0: (BX + (px - ax) * s, dy, Z0 - (py0 - py) * s)
    o = [lathe('hk', fil([(0, 0), (1.05, 0), (1.05, -1.5)], .1), pol, (BX, 0, Z0), n=40), lathe('hk', fil([(0, -1.5), (4.9, -1.52), (4.95, -1.66), (0, -1.7)], .04), pol, (BX, 0, Z0), n=80),
         lathe('hk', fil([(1.18, -1.7), (1.12, -3.2), (1.0, -4.1), (.6, -4.75), (0, -4.95)], .3), pol, (BX, 0, Z0), n=40)]
    path = [(200, 512), (262, 505), (330, 496), (366, 474), (376, 442), (362, 405), (335, 365), (303, 320), (275, 270), (255, 215), (243, 160), (234, 100), (226, 52), (212, 24)]
    pts = [Pt(px, py, .4 * math.sin(math.pi * min(1, i / 13 * 1.6))) for i, (px, py) in enumerate(path)]
    o.append(tube('hk', bez(pts, 6), .62, pol, res=5))
    o.append(plate('hk', [(Pt(a, b)[0], Pt(a, b)[2]) for a, b in [(226, 6), (150, 14), (92, 28), (90, 78), (150, 62), (222, 44)]], .5, pol, .25, .12, 2)); return o
def beater():
    s, ax, py0 = .0262, 300, 690; Pt = lambda px, py: (BX + (px - ax) * s, 0, Z0 - (py0 - py) * s)
    o = [lathe('bt', fil([(0, 0), (1.05, 0), (1.05, -1.6)], .1), pol, (BX, 0, Z0), n=40), lathe('bt', fil([(0, -1.6), (3.9, -1.62), (3.95, -1.76), (0, -1.8)], .04), pol, (BX, 0, Z0), n=80), lathe('bt', fil([(1.15, -1.8), (1.2, -3.8), (1.0, -4.6), (.5, -5.1), (0, -5.15)], .3), pol, (BX, 0, Z0), n=40)]
    L = [(265, 492), (200, 494), (120, 488), (60, 462), (30, 410), (20, 340), (32, 260), (70, 175), (130, 100), (210, 40)]
    loop = L + [(300, 15)] + [(600 - a, b) for a, b in L[::-1]] + [(300, 500)]; lp = bez([Pt(*p) for p in loop + loop[:1]], 5)[:-1]
    fr = [tube('bt', lp, .46, pol, True, 4)] + [tube('bt', bez([Pt(*p) for p in q], 6), r, pol, res=4) for q, r in (([(300, 494), (300, 430), (294, 370), (280, 300), (255, 240), (215, 190), (165, 148), (114, 124)], .4), ([(255, 240), (330, 150), (428, 70)], .33), ([(294, 372), (420, 305), (562, 252)], .33))]
    for t in fr: t.scale = (1, .74, 1)
    return o + fr
def whisk():
    k = .0815; o = [lathe('wk', fil([(0, 0), (1.05, 0), (1.05, -2.7), (1.5, -2.85), (1.6, -3.3), (0, -3.45)], .12), sat, (BX, 0, Z0), n=48)]
    pr = [(0, 43.5), (12, 56.5), (24, 68.5), (36, 80), (48, 90), (60, 96), (74, 96.5), (90, 93), (108, 85), (126, 75), (144, 61.5), (160, 46), (172, 29), (181, 13)]
    for j in range(6):
        sr, sh = (1, 1) if j % 2 == 0 else (.87, .95); a = math.radians(30 * j); half = [(1.2, -.05), (2.3, .02)] + [(r * k * sr, h * k * sh + .12) for h, r in pr]; full = half + [(0, 186 * k * sh + .12 + .06 * j)] + [(-r, h) for r, h in half[::-1]]
        o.append(tube('wk', bez([(BX + r * math.cos(a), r * math.sin(a), Z0 - 3.1 - h) for r, h in full], 3), .115, pol, res=2))
    return o
PZ, PX = 36.2, -20.7  # side port
def porthole(): return [prism('ph', [(y, z) for y, z in rr2(0, PZ - .2, 8.4, 8.6, 2.6, 6)], PX + .9, PX - .16, dk, .1)]
def grinder():
    o = porthole() + [lx('gr', fil([(0, PX), (3.0, PX), (3.0, PX - 1.6), (2.7, PX - 1.7), (2.9, PX - 8.2), (0, PX - 8.2)], .12), sat, PZ), lx('gr', fil([(0, PX - 8), (3.9, PX - 8), (4.1, PX - 8.4), (4.1, PX - 10.6), (3.75, PX - 10.9), (3.2, PX - 10.9)], .14), sat, PZ), lx('gr', [(0, PX - 10.7), (3.25, PX - 10.7)], pol, PZ)]
    for i in range(8): a = i * math.pi / 4; o.append(cylx('gr', .55, .55, PX - 10.5, PX - 8.4, sat, PZ + 4.0 * math.sin(a), 4.0 * math.cos(a), 12))
    for r, n in ((0, 1), (1.05, 6), (2.1, 12), (2.85, 16)):
        for i in range(n): a = 2 * math.pi * i / n; o.append(cylx('gr_h', .3, .3, PX - 10.74, PX - 10.72, holes, PZ + r * math.sin(a), r * math.cos(a), 10))
    tx = PX - 5.2; o.append(lathe('gr', fil([(2.9, 0), (2.35, 2.2), (2.25, 8.6), (2.55, 8.7), (2.55, 11.4), (2.2, 11.5)], .2), sat, (tx, 0, PZ + 1.0), n=48))
    cx, z = tx + 3.6, PZ + 12.0; ring = lambda hw, hd, r, z: [(cx + a, b, z) for a, b in rr2(0, 0, hw * 2, hd * 2, r, 7)]
    o.append(surf('gr', [[(tx, 0, z)] * 32, ring(8.6, 4.1, 2.6, z), ring(9.6, 4.9, 3.0, z + .5), ring(10.2, 5.4, 3.2, z + 2.9), ring(10.5, 5.7, 3.4, z + 3.1), ring(10.5, 5.7, 3.4, z + 2.95), ring(10.0, 5.2, 3.0, z + 2.7), ring(9.3, 4.6, 2.8, z + .75), ring(8.3, 3.9, 2.4, z + .3), [(tx, 0, z + .3)] * 32], pol, True))
    rng = np.random.default_rng(3)
    for r, n in ((0, 1), (1.05, 6), (2.1, 12), (2.85, 16)):
        for i in range(n):
            a = 2 * math.pi * i / n + .1; y, zz = r * math.cos(a), PZ + r * math.sin(a); L = 1.6 + rng.random() * 3.6 + (2.85 - (zz - PZ)) * .35; d = rng.random() * .8 - .4
            o.append(tube('food', bez([(PX - 10.7, y, zz), (PX - 11.5, y + d * .2, zz - .15), (PX - 12.0 - rng.random() * .6, y + d * .5, zz - L * .5), (PX - 12.1 - rng.random() * .5, y + d, zz - L)], 4), .27, meat, res=1))
    return o
def slicer():
    o = porthole() + [lx('sl', fil([(0, PX), (3.3, PX), (3.3, PX - 1.7)], .15), acr, PZ), lx('sl', fil([(3.3, PX - 1.5), (4.6, PX - 2.0), (5.0, PX - 3.0), (5.2, PX - 10), (6.0, PX - 10.6), (6.2, PX - 13.4)], .3), acr, PZ)]
    for r, x in ((6.25, PX - 13.4), (5.3, PX - 10.0), (3.4, PX - 1.6)): o.append(tube('sl_e', [(x, r * math.cos(a), PZ + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 65)[:-1]], .14, acr, True, 2))
    cx, h = PX - 6.2, 20.5; ring = lambda k, z: [(cx + a, b, z) for a, b in rr2(0, 0, 6.6 * k, 7.0 * k, 2.4 * k, 7)]
    o.append(surf('sl', [ring(1, PZ + 3.6), ring(1.04, PZ + h)], acr, True)); o.append(surf('sl', [ring(1.02, PZ + h), ring(1.24, PZ + h + .05), ring(1.24, PZ + h + .6), ring(1.04, PZ + h + .6)], acr, True))
    o.append(surf('sl', [ring(.88, PZ + 6), ring(.9, PZ + h + 2.5), [(cx, 0, PZ + h + 2.5)] * 32], acr, True))
    for z, k in ((PZ + h + .6, 1.24), (PZ + h, 1.05), (PZ + h + 2.5, .9)): o.append(tube('sl_e', ring(k, z), .12, acr, True, 2))
    o.append(lx('sl', fil([(0, PX - 3.4), (3.5, PX - 3.4), (4.35, PX - 11.4), (4.7, PX - 11.6), (4.7, PX - 11.9), (4.2, PX - 11.9)], .1), pol, PZ))
    for j in range(5):
        for i in range(16):
            a = 2 * math.pi * (i + .5 * (j % 2)) / 16; x = PX - 4.6 - j * 1.45; r = 3.5 + (PX - 3.4 - x) * .106; bpy.ops.mesh.primitive_uv_sphere_add(radius=.42, segments=8, ring_count=5, location=(x, r * math.cos(a), PZ + r * math.sin(a))); q = bpy.context.object; q.scale = (.75, .6, .6); q.data.materials.append(holes if i % 2 else pol); q.name = 'sl_h'; o.append(q)
    rng = np.random.default_rng(5)
    for i in range(110):
        t = rng.random() ** 1.3; x = PX - 12.6 - t * 3.0 - rng.random(); y = (rng.random() - .5) * (4 + 3 * t); z = PZ - 4.2 - 30.5 * t ** 1.1; a = rng.random() * 6.28; L = 1.6 + rng.random() * 1.5; q = rng.random() * .5 - .1; dz = rng.random() * 1.6 - .8
        o.append(tube('food', bez([(x, y, z), (x + L * .5 * math.cos(a), y + L * .5 * math.sin(a), z + q * .4 + dz * .5), (x + L * math.cos(a), y + L * math.sin(a), z + dz)], 3), .13, veg, res=1))
    return o
def rollbox(knob):
    X0, X1 = PX - 3.4, PX - 18.0; z = PZ
    sec = [(-2.9, z - 2.9), (2.9, z - 2.9), (3.2, z - .6), (2.5, z + 2.5), (1.5, z + 2.6), (1.3, z + 1.7), (-1.3, z + 1.7), (-1.5, z + 2.6), (-2.5, z + 2.5), (-3.2, z - .6)]
    ep = rr2(0, z - .05, 7.4, 6.8, 1.0, 5)
    o = porthole() + [lx('ro', fil([(0, PX), (3.1, PX), (3.1, PX - 3.4)], .15), pol, z), prism('ro', sec, X0, X1, pol, .06), prism('ro', ep, X0 + .1, X0 - 1.0, pol, .22), prism('ro', ep, X1 + 1.0, X1 - .3, pol, .22),
         cylx('ro', 1.1, 1.1, X0 - 1, X1 + 1, sat, z + 1.5, .75, 32), cylx('ro', 1.1, 1.1, X0 - 1, X1 + 1, sat, z + 1.5, -.75, 32)]
    if knob: o += [lx('ro', fil([(0, X1 - .3), (1.5, X1 - .3), (1.5, X1 - .9)], .1), dk, z), cylx('ro', 2.1, 2.1, X1 - .9, X1 - 3.3, pol, z, 0, 72, .09), lx('ro', [(0, X1 - 3.33), (1.95, X1 - 3.33)], sat, z)]
    else:
        o += [lx('ro', fil([(0, X1 - .3), (1.3, X1 - .3), (1.3, X1 - .8), (0, X1 - .8)], .12), pol, z)]
        for i in range(24): x = X0 - 1.4 - i * .5; o.append(cylx('ro', 1.16, 1.16, x, x - .2, dk, z + 1.5, .75, 20)); o.append(cylx('ro', 1.16, 1.16, x - .25, x - .45, dk, z + 1.5, -.75, 20))
    return o, X0, X1
def drop(t):  # path of the dough below the rollers: hangs down, then lies on the table towards the viewer
    P_ = [(0, PZ - 2.6), (-.1, PZ - 10), (-.4, 14), (-1.0, 5.0), (-2.4, 1.0), (-5.2, .35), (-9.5, .3)]; q = np.array(bez([(a, 0, b) for a, b in P_], 12)); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; return float(np.interp(t * d[-1], d, q[:, 0])), float(np.interp(t * d[-1], d, q[:, 2]))
def roller():
    o, X0, X1 = rollbox(True); xs = np.linspace(X0 - 1.6, X1 + 1.6, 26); rows = []
    for j in range(61):
        t = j / 60; y, z = drop(t); w = 1 + .015 * math.sin(t * 9); rows.append([((x - (X0 + X1) / 2) * w + (X0 + X1) / 2, y + .16 * math.sin(i * .7 + t * 5) * t, z + (.05 * math.sin(i * .9 + t * 12) + .06 if t > .75 else 0)) for i, x in enumerate(xs)])
    o.append(surf('food', rows, dough)); o.append(surf('food', [[(x, .0 - (1 - t) * 0 + .9 * t ** 2, PZ + 1.7 + 6.5 * t) for x in xs] for t in np.linspace(0, 1, 10)], dough)); return o
def noodle():
    o, X0, X1 = rollbox(False); rng = np.random.default_rng(2); xs = np.linspace(X0 - 1.6, X1 + 1.6, 26)
    for i, x in enumerate(xs):
        f, a, L = rng.random() * 6, .25 + rng.random() * .3, .80 + rng.random() * .2; o.append(tube('food', [(x + a * math.sin(f + t * 5) * t ** 2 * (1 + 2.2 * max(0, t - .7) * 3), drop(t * L)[0] + a * math.cos(f + t * 6) * t, drop(t * L)[1] + (.25 if t > .7 else 0) + .3 * max(0, t - .75) * abs(math.sin(f * 3 + t * 20))) for t in np.linspace(0, 1, 40)], .2, dough, res=1))
    o.append(surf('food', [[(x, .9 * t ** 2, PZ + 1.7 + 6.5 * t) for x in xs] for t in np.linspace(0, 1, 10)], dough)); return o
def blender():
    x, z = 10.2, 42.2; o = [lathe('bl', fil([(0, 0), (6.4, 0), (6.4, .35), (5.5, .5), (5.0, 3.2), (0, 3.2)], .25), dk, (x, 0, z), n=80)]
    N = 96; prof = [(4.5, 3.2), (4.9, 4.4), (5.25, 8), (5.6, 13), (5.95, 18.2), (6.05, 19.6)]
    def ring(r, h, k=1, fl=.03): return [(x + r * k * (1 - fl * abs(math.sin(3 * a)) ** .7) * math.cos(a), r * k * (1 - fl * abs(math.sin(3 * a)) ** .7) * math.sin(a), z + h) for a in np.linspace(0, 2 * math.pi, N + 1)[:-1]]
    o.append(surf('bl', [ring(r, h, 1, .03 if h < 18.5 else 0) for r, h in prof], gls, True)); o.append(tube('bl', ring(6.05, 19.6, 1, 0), .14, gls, True, 2)); o.append(surf('bl', [ring(4.5, 3.25), [(x, 0, z + 3.25)] * N], gls, True))
    o.append(tube('bl', bez([(x + 5.7, 0, z + 17.6), (x + 7.6, 0, z + 17.8), (x + 9.3, 0, z + 16.8), (x + 9.6, 0, z + 14.0), (x + 9.4, 0, z + 9.8), (x + 8.5, 0, z + 7.8), (x + 6.9, 0, z + 7.2), (x + 5.0, 0, z + 7.3)], 6), .72, gls, res=4))
    o.append(lathe('bl', fil([(5.7, 18.9), (5.7, 19.8), (6.5, 19.9), (6.6, 20.7), (5.9, 21.2), (2.6, 21.4), (2.5, 22.3), (0, 22.4)], .2), dk, (x, 0, z), n=80))
    o.append(surf('food', [[(x, 0, z + 3.4)] * N] + [ring(r, h, .965) for r, h in ((4.55, 3.4), (4.9, 4.5), (5.25, 8), (5.6, 13), (5.72, 14.8))], smooth_, True)); o.append(surf('food_top', [ring(5.72 * q, 14.8 - 1.4 * (1 - q) ** 1.5, .965, .03 * q) for q in np.linspace(1, .02, 14)], smooth_, True))
    for i in range(4): a = i * math.pi / 2 + .4; o.append(plate('bl_blade', [(x + .2 * math.cos(a), z + 4.4), (x + 2.2 * math.cos(a), z + 4.8), (x + 2.0 * math.cos(a), z + 5.0), (x + .1 * math.cos(a), z + 4.8)], .5, pol, .25 + 1.4 * math.sin(a), .03, 1))
    return o
for k, fn in dict(hook=hook, beater=beater, whisk=whisk, grinder=grinder, slicer=slicer, roller=roller, noodle=noodle, blender=blender).items(): T(k, fn())

# ---- one mesh per material inside every group keeps the number of draw calls low
bpy.context.view_layer.update()
for o in list(bpy.data.objects):
    if o.type == 'CURVE' or (o.type == 'MESH' and (o.modifiers or tuple(o.scale) != (1, 1, 1))):
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.convert(target='MESH'); o = bpy.context.object
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
groups = {}
HEAD = {'logo', 'icons', 'disp_back', 'disp_glass', 'g', 'hub', 'hub_ring'}; LID = {'lid', 'lid_edge', 'lid_ring', 'chute', 'chute_floor', 'chute_edge', 'Cube'}
for o in [o for o in bpy.data.objects if o.type == 'MESH']:
    b = o.name.split('.')[0]
    if o.parent: g = o.parent.name + ('_food' if b.startswith('food') else '')
    elif b in ('knob', 'knob_cap', 'mark'): g = 'knob'
    elif b.startswith('lever'): g = 'lever' if b == 'lever' else 'fix'
    elif b in LID: g = 'lid'
    elif b == 'g': g = 'portlines'
    elif b in HEAD: g = 'head'
    elif b in ('bowl', 'bowl_in'): g = b
    elif b in ('body', 'cap', 'glow', 'scale', 'dial'): g = b
    elif b in ('rim', 'handle', 'bracket', 'foot', 'Sphere'): g = 'bowlparts'
    else: g = 'fix'
    groups.setdefault((g, o.data.materials[0].name if o.data.materials else ''), []).append(o)
for (g, m), L in groups.items():
    bpy.ops.object.select_all(action='DESELECT')
    for o in L:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw; o.select_set(True)
    bpy.context.view_layer.objects.active = L[0]
    if len(L) > 1: bpy.ops.object.join()
    o = bpy.context.object; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); o.name = f'{g}__{m}'; o.data.name = o.name
for o in list(bpy.data.objects):
    if o.type != 'MESH': bpy.data.objects.remove(o)
    else:
        for v in o.data.vertices: v.co *= .01
# plain materials: the viewer sets the look by name
for m in bpy.data.materials:
    img = next((n.image for n in m.node_tree.nodes if n.type == 'TEX_IMAGE'), None) if m.use_nodes else None
    N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); b = N.new('ShaderNodeBsdfPrincipled'); o = N.new('ShaderNodeOutputMaterial'); L.new(b.outputs[0], o.inputs[0])
    if img: t = N.new('ShaderNodeTexImage'); t.image = img; L.new(t.outputs[0], b.inputs['Base Color']); L.new(t.outputs[1], b.inputs['Alpha'])
assert 'y0=fy(kx,kz)-.75' in src and 'z-16' in src
bpy.ops.export_scene.gltf(filepath=sys.argv[-1], export_format='GLB', export_yup=True, export_apply=True, export_animations=False)
print('done', sum(len(o.data.vertices) for o in bpy.data.objects), {o.name: len(o.data.vertices) for o in bpy.data.objects})
