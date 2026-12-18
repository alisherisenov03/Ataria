# ATARIA AT-SM23 — детализация разбора v2 (ТЗ brand/3d/sm23_oblet_ТЗ/ТЗ.md).
# Выполняется внутри scene.py (exec в его глобальном пространстве): доступны mat, cyl, box, slab, lathe, link, G, prod, core, ...
# Меняет: насадки (по фото 15/16/17), узел крепления под головой (03/21), колонну (02/05), чашу, логотип,
# мотор — коллекторный (универсальный) мотор вместо условного цилиндра. Шестерни, камера, тайминг — без изменений.
# Внутренности — иллюстрация типового коллекторного мотора, не чертёж завода (см. README).
import bpy, bmesh, math, os
from mathutils import Vector

R90 = math.radians(90)

def _prod(o):
    for c in o.users_collection: c.objects.unlink(o)
    prod.objects.link(o); return o

def kill(*names):
    for n in names:
        o = bpy.data.objects.get(n)
        if o:
            if o in core: core.remove(o)
            bpy.data.objects.remove(o)

def cr(pts, n=8, closed=False):
    """Catmull-Rom по контрольным точкам (2D или 3D)."""
    P = [Vector(p) for p in pts]
    P = ([P[-1]] + P + [P[0], P[1]]) if closed else ([P[0]] + P + [P[-1]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n; t2 = t * t; t3 = t2 * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(out[0] if closed else P[-2])
    return [tuple(v) for v in out]

def tube2(name, pts, r, material, closed=False, res=4):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = res
    cu.use_fill_caps = not closed
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts): p.co = (*q, 1)
    sp.use_cyclic_u = closed
    o = bpy.data.objects.new(name, cu); sc.collection.objects.link(o); o.data.materials.append(material)
    for s in bpy.context.selected_objects: s.select_set(False)
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.convert(target="MESH"); o.select_set(False)
    for p in o.data.polygons: p.use_smooth = True
    return _prod(o)

def bands(m, axis, scale, strength=0.5, dist=0.01, wave="BANDS"):
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); w = nt.nodes.new("ShaderNodeTexWave")
    w.wave_type = wave
    if wave == "BANDS": w.bands_direction = axis
    w.inputs["Scale"].default_value = scale; w.inputs["Distortion"].default_value = 0.0
    nt.links.new(tc.outputs["Object"], w.inputs["Vector"])
    bu = nt.nodes.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = strength; bu.inputs["Distance"].default_value = dist
    nt.links.new(w.outputs["Fac"], bu.inputs["Height"]); nt.links.new(bu.outputs["Normal"], b.inputs["Normal"])
    return m

POLISH = mat("polish_steel", (0.92, 0.92, 0.93), metal=1.0, rough=0.06)     # насадки: полированная нержавейка
ALU = mat("alu_satin", (0.74, 0.75, 0.77), metal=1.0, rough=0.32)            # втулки венчика, торцевые детали
BRASS = mat("brass", (0.80, 0.62, 0.30), metal=1.0, rough=0.3)
CARBON = mat("carbon", (0.025, 0.025, 0.027), rough=0.75)
NYLON = mat("nylon_black", (0.022, 0.022, 0.024), rough=0.42, coat=0.05)    # кронштейны мотора (стеклонаполненный полиамид)
TAPE = mat("coil_tape", (0.62, 0.38, 0.06), rough=0.35, coat=0.3)           # жёлтая изолента катушек
WIRE_W = mat("wire_white", (0.75, 0.75, 0.72), rough=0.45)
HUBMAT = mat("hub_black", (0.02, 0.02, 0.022), rough=0.34, coat=0.15)
GLOSSBLK = mat("gloss_black", (0.008, 0.008, 0.009), rough=0.12, coat=0.6)

# =====================================================================================
# 1. НАСАДКИ. Фото в каталоге стоят «вверх ногами» (втулка внизу); в работе втулка сверху.
#    Координаты сняты с фото в пикселях: u = (px - ось)·s, z = z_top - (py_втулки - py)·s.
# =====================================================================================
def make_hook2(x, y, z):
    s, ax, pys = 0.023, 192, 672
    def P(px, py, dy=0.0): return (x + (px - ax) * s, y + dy, z - (pys - py) * s)
    o = []
    o.append(cyl("hook_socket", 40 * s, 54 * s, (x, y, z - 27 * s), material=POLISH, verts=64, bev=0.08))
    o.append(box("hook_slot", (0.22, 0.14, 0.75), (x, y - 40 * s, z - 0.5), material=DARK))
    o.append(cyl("hook_disc", 190 * s, 0.14, (x, y, z - 60 * s), material=POLISH, verts=128, bev=0.05))
    # «пуля»: втулка с куполом, от которой выходит плечо крюка (фото 15)
    zt = -(67 * s); zb = -(182 * s)
    o.append(lathe("hook_bullet", [(0.01, zb), (0.42, zb + 0.06), (0.72, zb + 0.32), (0.9, zb + 0.7), (0.98, zb + 1.1),
                                    (0.98, zt - 0.1), (1.05, zt)], (x, y, z), material=POLISH, thick=0, sub=1))
    o.append(cyl("hook_mark", 0.26, 0.06, (x - 0.15, y - 0.97, z - (pys - 565) * s), rot=(R90, 0, 0), material=STEEL, verts=32))
    path = [(200, 505), (262, 498), (330, 490), (366, 472), (376, 442), (362, 405), (335, 365), (303, 320), (275, 270),
            (255, 215), (243, 160), (234, 100), (227, 52), (220, 22)]
    pts = []
    for i, (px, py) in enumerate(path):
        t = i / (len(path) - 1)
        pts.append(P(px, py, 0.35 * math.sin(math.pi * min(1.0, t * 1.6))))
    o.append(tube2("hook_bar", cr(pts, 8), 0.56, POLISH, res=6))
    # плоское перо на конце (фото 15: широкая пластина, наклонённая к диску)
    blade = [(222, 2), (150, 18), (94, 30), (92, 80), (150, 64), (214, 46)]
    bl = slab("hook_blade", [(x + (px - ax) * s, z - (pys - py) * s) for px, py in reversed(blade)], 0, 0, 0.09,
              material=POLISH, plane="xz", y0=y - 0.17, y1=y + 0.17)
    o.append(_prod(bl))
    return o

def make_beater2(x, y, z):
    s, ax, pys = 0.026, 300, 682
    def P(px, py): return (x + (px - ax) * s, y, z - (pys - py) * s)
    o = []
    o.append(cyl("beater_socket", 42 * s, 70 * s, (x, y, z - 35 * s), material=POLISH, verts=64, bev=0.08))
    o.append(box("beater_slot", (0.22, 0.14, 0.8), (x, y - 42 * s, z - 0.55), material=DARK))
    o.append(cyl("beater_disc", 150 * s, 0.14, (x, y, z - 82 * s), material=POLISH, verts=128, bev=0.05))
    o.append(lathe("beater_collar", [(1.0, -2.2), (1.17, -2.35), (1.17, -4.1), (1.05, -4.45), (0.7, -4.7), (0.01, -4.78)],
                   (x, y, z), material=POLISH, thick=0, sub=1))
    zs = z - (pys - 555) * s
    o.append(cyl("beater_screw", 0.3, 0.12, (x, y - 1.18, zs), rot=(R90, 0, 0), material=STEEL, verts=32))
    sl = box("beater_screw_slot", (0.5, 0.06, 0.08), (x, y - 1.25, zs), material=DARK); sl.rotation_euler = (0, math.radians(45), 0); o.append(sl)
    # литая рама «щит»: широкая сторона у втулки, вершина внизу (фото 16)
    left = [(265, 492), (200, 494), (120, 488), (60, 462), (30, 410), (20, 340), (32, 260), (70, 175), (130, 100), (210, 40)]
    loop = left + [(300, 15)] + [(600 - px, py) for px, py in reversed(left)] + [(300, 500)]
    frame = tube2("beater_frame", cr([P(*p) for p in loop], 6, closed=True), 0.4, POLISH, closed=True, res=6)
    spine = tube2("beater_spine", cr([P(*p) for p in [(300, 494), (300, 430), (294, 370), (280, 300), (255, 240), (215, 190),
                                                     (165, 148), (114, 124)]], 8), 0.36, POLISH, res=6)
    rib1 = tube2("beater_rib0", cr([P(*p) for p in [(255, 240), (330, 150), (428, 70)]], 8), 0.3, POLISH, res=6)
    rib2 = tube2("beater_rib1", cr([P(*p) for p in [(294, 372), (420, 305), (562, 252)]], 8), 0.3, POLISH, res=6)
    for t in (frame, spine, rib1, rib2):
        t.scale = (1, 0.72, 1)   # плоское литьё, а не круглая проволока
    fork = [tube2(f"beater_fork{k}", [(x + sx * 0.45, y, z - 4.45), P(300 + sx * 30, 493)], 0.42, POLISH) for k, sx in enumerate((-1, 1))]
    return o + [frame, spine, rib1, rib2] + fork

def make_whisk2(x, y, z):
    # v3 по фото 17 (силуэт снят по пикселям, ось x=97, низ втулки y=225): 12 прутьев (6 петель) равной толщины,
    # прутья выходят из-под фланца почти горизонтально «звездой», максимум ширины на трети высоты, капля к низу.
    k = 8.0 / 96.5                      # см на пиксель фото: макс. радиус венчика 8 см (как в v2)
    o = []
    SOCK = mat("whisk_sleeve", (0.86, 0.87, 0.89), metal=1.0, rough=0.16)   # литая втулка под хром-сатин
    sock = cyl("whisk_socket", 1.13, 2.95, (x, y, z - 1.475), material=SOCK, verts=96, bev=0.07)
    cut = [cyl("whisk_cut_bore", 0.64, 1.8, (x, y, z - 0.3), material=DARK, verts=64),
           box("whisk_cut_v", (1.0, 0.44, 1.25), (x + 1.0, y, z - 0.45), material=DARK),      # вертикальная прорезь под штифт
           box("whisk_cut_h", (1.0, 0.85, 0.44), (x + 1.0, y + 0.22, z - 0.86), material=DARK)]  # байонетный загиб
    for c in cut:
        md = sock.modifiers.new(c.name, "BOOLEAN"); md.operation = "DIFFERENCE"; md.object = c; md.solver = "EXACT"
        c.hide_render = True; c.hide_viewport = True
    sock.modifiers.new("wn", "WEIGHTED_NORMAL")
    o.append(sock)
    o += cut
    o.append(lathe("whisk_cap", [(1.13, -2.95), (1.52, -3.04), (1.64, -3.2), (1.64, -3.42), (1.52, -3.56), (0.01, -3.6)],
                   (x, y, z), material=SOCK, thick=0, sub=1))
    zw = z - 3.5
    # (h, r) в пикселях фото от фланца вниз
    prof = [(0, 43.5), (6, 50.5), (12, 56.5), (18, 62.5), (24, 68.5), (30, 74.5), (36, 80), (42, 86), (48, 91), (54, 95),
            (60, 96.5), (72, 96), (84, 91), (96, 87), (108, 81.5), (120, 76), (132, 68.5), (144, 60), (156, 49.5),
            (168, 37.5), (175, 27), (180, 17), (183.5, 8)]
    WIRE = mat("whisk_wire", (0.88, 0.88, 0.9), metal=1.0, rough=0.08)
    for j in range(6):
        outer = j % 2 == 0
        sr, sh = (1.0, 1.0) if outer else (0.86, 0.95)
        dip = 0.07 * j                                    # петли проходят низ на чуть разной глубине — без пересечений
        half = [(1.25, -0.08), (2.2, 0.05)] + [(r * k * sr, h * k * sh + 0.12) for h, r in prof]
        tip = 185.5 * k * sh + 0.12 + dip
        full = half + [(0.0, tip)] + [(-r, h) for r, h in reversed(half)]
        a = math.radians(30 * j)
        pts = [(x + r * math.cos(a), y + r * math.sin(a), zw - h) for r, h in full]
        o.append(tube2(f"whisk_wire_{j}", cr(pts, 5), 0.1, WIRE, res=4))
    return o

# =====================================================================================
# 2. ПЛАНЕТАРНЫЙ УЗЕЛ под головой (фото 03/21/22), v3: не «шайба», а механизм.
#    Литой корпус-стакан (матовый графит) с фаской и кольцом; внутри — неподвижный венец с внутренними зубьями,
#    сателлит на выходном валу (смещён на 1,6 см от оси), водило с центральной ступицей под приводной вал.
#    Снизу — матовая чёрная крышка с зазором-стыком, овальная бобышка с винтом, шайба, вал со стопорным штифтом.
# =====================================================================================
kill("hub", "hub_ring", "shaft", "shaft_pin")
PX = BX + 1.6
HOUSE = mat("hub_housing", (0.2, 0.2, 0.21), metal=0.85, rough=0.32)    # литьё под графит
HUBMATTE = mat("hub_matte", (0.05, 0.05, 0.055), rough=0.5)               # крышка/бобышка: матовый пластик
SEAMD = mat("hub_seam", (0.003, 0.003, 0.003), rough=0.9)
hub_parts = [
    # корпус-стакан: внутренняя стенка, верхний бортик с фаской, наружная стенка, нижняя фаска
    lathe("hub_housing", [(5.95, 31.45), (5.95, 32.5), (6.12, 32.72), (7.02, 32.72), (7.3, 32.45), (7.36, 31.05),
                          (7.2, 30.66), (6.9, 30.48), (5.8, 30.48), (5.8, 31.45), (5.95, 31.45)], (BX, 0, 0), material=HOUSE, thick=0, sub=1),
    lathe("hub_band", [(7.37, 31.55), (7.42, 31.6), (7.42, 31.9), (7.37, 31.95)], (BX, 0, 0), material=SATIN, thick=0, sub=0),
    lathe("hub_floor", [(0.01, 31.46), (5.82, 31.46)], (BX, 0, 0), material=SEAMD, thick=0, sub=0),
    # водило: овальная планка над сателлитом, центральная шлицевая ступица под приводной вал
    slab("hub_carrier", rounded_poly([(BX - 1.9, -1.55), (PX + 1.9, -1.55), (PX + 1.9, 1.55), (BX - 1.9, 1.55)], [1.5] * 4, seg=10),
         32.38, 32.78, 0.12, material=GEAR),
    cyl("hub_carrier_boss", 1.05, 0.7, (BX, 0, 32.95), material=GEAR, verts=64, bev=0.08),
    cyl("hub_spline", 0.62, 0.05, (BX, 0, 33.31), material=SEAMD, verts=12),
    cyl("hub_planet_nut", 0.55, 0.35, (PX, 0, 32.95), material=STEEL, verts=6, bev=0.04),
    # крышка снизу: матовый диск, вдавлен в стакан, тёмный зазор по кругу
    lathe("hub_cover", [(0.01, 30.38), (5.35, 30.38), (5.6, 30.46), (5.7, 30.62)], (BX, 0, 0), material=HUBMATTE, thick=0, sub=0),
    lathe("hub_gap", [(5.7, 30.6), (5.8, 30.5)], (BX, 0, 0), material=SEAMD, thick=0, sub=0),
    slab("hub_boss", rounded_poly([(BX - 1.5, -1.35), (PX + 1.3, -1.35), (PX + 1.3, 1.35), (BX - 1.5, 1.35)], [1.3] * 4, seg=10),
         29.95, 30.4, 0.18, material=HUBMATTE),
    cyl("hub_screw", 0.44, 0.1, (BX - 0.4, 0, 29.92), material=STEEL, verts=48, bev=0.03),
    box("hub_screw_x", (0.62, 0.09, 0.05), (BX - 0.4, 0, 29.87), material=SEAMD),
    box("hub_screw_y", (0.09, 0.62, 0.05), (BX - 0.4, 0, 29.87), material=SEAMD),
    # выходной вал: шайба, втулка, вал с проточкой и поперечным байонетным штифтом
    cyl("shaft_washer", 1.05, 0.22, (PX, 0, 29.85), material=STEEL, verts=64, bev=0.05),
    cyl("shaft_sleeve", 0.8, 0.9, (PX, 0, 29.3), material=ALU, verts=64, bev=0.08),
    lathe("shaft_main", [(0.01, 26.5), (0.48, 26.5), (0.62, 26.64), (0.62, 29.9)], (PX, 0, 0), material=CHROME, thick=0, sub=0),
    cyl("shaft_groove", 0.635, 0.08, (PX, 0, 28.25), material=DARK, verts=48),
    cyl("shaft_pin", 0.21, 2.1, (PX, 0, 27.25), rot=(R90, 0, 0), material=CHROME, verts=24, bev=0.05),
]
# сателлит (зацеплён с венцом) и венец с внутренними зубьями
hub_parts.append(gear("hub_planet", 3.95, 32, 0.8, (PX, 0, 31.95), tooth=0.42))
for i in range(56):
    a = math.tau * i / 56
    t = box(f"hub_ring_t{i}", (0.46, 0.3, 0.9), (BX + 5.78 * math.cos(a), 5.78 * math.sin(a), 31.95), material=GEAR, bev=0.04, segs=2)
    t.rotation_euler = (0, 0, a); hub_parts.append(t)
for o_ in hub_parts:
    if o_ in core: core.remove(o_)
    _prod(o_)

# =====================================================================================
# 3. МОТОР: коллекторный (универсальный) мотор, как в мощных планетарных миксерах.
#    Ось X на высоте MZ. Пакет статора 5 см, две катушки возбуждения в жёлтой ленте, якорь с медной обмоткой,
#    коллектор, угольные щётки на пружинах, чёрные кронштейны на стяжных болтах, крыльчатка на торце.
# =====================================================================================
kill(*[o.name for o in list(core) if o.name.startswith(("stator", "lam", "coil", "end_winding", "commutator", "fan"))])
COPPER_W = bands(mat("copper_wire", (0.80, 0.36, 0.17), metal=1.0, rough=0.26), "X", 40.0, 0.5, 0.015, wave="RINGS")
SX0, SX1 = 29.0, 34.0
HY, HZ_, RC = 4.9, 4.2, 1.6
# пакет пластин статора: тонкие кольцевые полосы шихтовки по оси X
LAM2 = bands(mat("lamination2", (0.34, 0.35, 0.37), metal=1.0, rough=0.33), "Z", 2.6, 0.45, 0.01)
st = slab("stator2", rounded_poly([(-HZ_, -HY), (HZ_, -HY), (HZ_, HY), (-HZ_, HY)], [RC] * 4, seg=10), 0, SX1 - SX0, 0.06, material=LAM2)
st.location = (SX0, 0, MZ); st.rotation_euler = (0, R90, 0); core.append(_prod(st))
for zz in (MZ + HZ_ + 0.01, MZ - HZ_ - 0.01):   # сварные швы пакета
    core.append(_prod(box(f"stator_weld{zz:.0f}", (SX1 - SX0, 0.35, 0.06), ((SX0 + SX1) / 2, 0, zz), material=GEAR)))

def ring_pts(R, a0, a1, xf, bulge, n=24, dr=0.0):
    pts = []
    for k in range(n + 1):
        t = k / n; a = a0 + (a1 - a0) * t
        xx = xf + bulge * math.sin(math.pi * t) ** 0.6
        pts.append((xx, (R + dr) * math.cos(a), MZ + (R + dr) * math.sin(a)))
    return pts

# катушки возбуждения: лобовые части дугой вокруг расточки, по бокам (±Y), на обоих торцах
for xf, sgn in ((SX0, -1), (SX1, 1)):
    for side, ac in (("p", 0.0), ("m", math.pi)):
        a0, a1 = ac - math.radians(58), ac + math.radians(58)
        for j, (dr, dx) in enumerate(((0, 0.25), (0.55, 0.25), (-0.55, 0.25), (0.28, 0.75), (-0.28, 0.75), (0, 1.15))):
            pts = ring_pts(3.35, a0, a1, xf + sgn * 0.05, sgn * (dx + 0.25), dr=dr)
            pts = [(xf - sgn * 0.6, pts[0][1], pts[0][2])] + pts + [(xf - sgn * 0.6, pts[-1][1], pts[-1][2])]
            core.append(tube2(f"field_{xf:.0f}{side}{j}", pts, 0.3, COPPER_W))
        for t in (0.28, 0.72):    # два витка жёлтой ленты на каждой лобовой части
            a = a0 + (a1 - a0) * t
            c = Vector((xf + sgn * 0.75 * math.sin(math.pi * t) ** 0.6, 3.35 * math.cos(a), MZ + 3.35 * math.sin(a)))
            tng = Vector((0, -math.sin(a), math.cos(a)))
            tp = tube2(f"tape_{xf:.0f}{side}{t}", [tuple(c - tng * 0.35), tuple(c + tng * 0.35)], 1.05, TAPE)
            tp.scale = (1, 1, 1); core.append(tp)

# якорь: лобовые части обмотки — плотное кольцо перекрещенных витков, за ним изолирующая шайба
for xf, sgn in ((SX0, -1), (SX1, 1)):
    core.append(_prod(cyl(f"arm_insul{xf:.0f}", 2.45, 0.12, (xf + sgn * 0.08, 0, MZ), rot=(0, R90, 0), material=mat("fishpaper", (0.10, 0.12, 0.10), rough=0.6), verts=64)))
    for k in range(12):
        bpy.ops.mesh.primitive_torus_add(major_radius=1.75 + 0.12 * (k % 3), minor_radius=0.28, major_segments=64, minor_segments=10,
                                         location=(xf + sgn * (0.55 + 0.18 * (k % 4)), 0, MZ))
        t = bpy.context.object; t.name = f"arm_end{xf:.0f}_{k}"
        az = math.tau * k / 12
        t.rotation_euler = (0, R90, 0); t.rotation_euler.rotate_axis("X", math.radians(16) * math.cos(az)); t.rotation_euler.rotate_axis("Y", math.radians(16) * math.sin(az))
        t.data.materials.append(COPPER_W)
        for p in t.data.polygons: p.use_smooth = True
        core.append(_prod(t))

# коллектор: 24 медные ламели на тёмном миканите, петушки-выводы со стороны обмотки
CX = SX1 + 2.4
core.append(_prod(cyl("comm_core", 1.12, 1.9, (CX, 0, MZ), rot=(0, R90, 0), material=DARK, verts=48)))
core.append(_prod(cyl("comm_riser", 1.5, 0.35, (CX - 1.05, 0, MZ), rot=(0, R90, 0), material=COPPER, verts=48)))
for k in range(24):
    a = math.tau * k / 24
    b = box(f"comm_bar{k}", (1.8, 0.27, 0.16), (CX, 1.18 * math.cos(a), MZ + 1.18 * math.sin(a)), material=COPPER)
    b.rotation_euler = (a + R90, 0, 0); core.append(_prod(b))
# щёткодержатели сверху и снизу: латунная обойма, угольная щётка, пружина, медный гибкий вывод
for sz in (1, -1):
    zc = MZ + sz * 2.25
    core.append(_prod(box(f"brush_holder{sz}", (1.0, 1.0, 1.6), (CX, 0, zc), material=BRASS, bev=0.06)))
    core.append(_prod(box(f"brush_carbon{sz}", (0.72, 0.72, 0.5), (CX, 0, MZ + sz * 1.42), material=CARBON, bev=0.03)))
    hel = [(CX + 0.28 * math.cos(math.tau * i / 12), 0.28 * math.sin(math.tau * i / 12), zc + sz * (0.8 + 0.022 * i)) for i in range(36)]
    core.append(tube2(f"brush_spring{sz}", hel, 0.045, STEEL, res=2))
    core.append(tube2(f"brush_lead{sz}", cr([(CX + 0.4, 0.3, zc + sz * 0.7), (CX + 1.2, 1.4, zc + sz * 1.3), (CX + 0.6, 3.0, zc + sz * 0.4),
                                             (SX1 + 0.6, 3.7, MZ + sz * 1.6)], 6), 0.09, COPPER))

# кронштейны (подшипниковые щиты) из чёрного полиамида: две ножки по диагонали + перемычка с подшипником
def bracket(name, xf, xb):
    out = []
    L = abs(xb - xf)
    for k, ang in enumerate((75, 255)):
        a = math.radians(ang); yy, zz = 4.15 * math.cos(a), MZ + 4.15 * math.sin(a)
        out.append(box(f"{name}_leg{k}", (L, 1.3, 1.3), ((xf + xb) / 2, yy, zz), material=NYLON, bev=0.25))
    bar = box(f"{name}_bar", (0.9, 1.7, 9.4), (xb, 0, MZ), material=NYLON, bev=0.3); bar.rotation_euler = (math.radians(-15), 0, 0); out.append(bar)
    out.append(cyl(f"{name}_bearing", 1.15, 1.7, (xb, 0, MZ), rot=(0, R90, 0), material=NYLON, verts=48, bev=0.2))
    out.append(cyl(f"{name}_race", 0.78, 1.75, (xb, 0, MZ), rot=(0, R90, 0), material=STEEL, verts=48))
    return [_prod(o) for o in out]
core += bracket("brk_r", SX1, SX1 + 4.6)
core += bracket("brk_l", SX0, SX0 - 3.4)
# стяжные болты через пакет, шестигранные головки и гайки
for k, ang in enumerate((105, 285)):
    a = math.radians(ang); yy, zz = 3.9 * math.cos(a), MZ + 4.3 * math.sin(a)
    core.append(_prod(cyl(f"bolt{k}", 0.18, SX1 - SX0 + 8.4, ((SX0 + SX1) / 2 + 0.6, yy, zz), rot=(0, R90, 0), material=STEEL, verts=16)))
    for xx in (SX0 - 3.65, SX1 + 4.85):
        core.append(_prod(cyl(f"bolt{k}_hex{xx:.0f}", 0.42, 0.4, (xx, yy, zz), rot=(0, R90, 0), material=STEEL, verts=6, bev=0.04)))
    for xx in (SX0 - 0.15, SX1 + 0.15):   # стойки болта, на которых держатся кронштейны
        core.append(_prod(cyl(f"bolt{k}_post{xx:.0f}", 0.5, 0.3, (xx, yy, zz), rot=(0, R90, 0), material=NYLON, verts=24)))

# термопредохранитель на катушке возбуждения (передняя сторона, правый торец) — к подписи «Защита от перегрева»
tx, ty, tz = SX1 + 0.95, -3.45, MZ + 1.1
core.append(_prod(cyl("thermo_body", 0.32, 1.4, (tx, ty, tz), rot=(math.radians(20), 0, 0), material=STEEL, verts=32, bev=0.08)))
core.append(_prod(cyl("thermo_sleeve", 0.42, 1.0, (tx, ty, tz), rot=(math.radians(20), 0, 0), material=mat("sleeve", (0.85, 0.82, 0.70), rough=0.35, alpha=1.0), verts=32)))
core.append(tube2("thermo_lead0", cr([(tx, ty, tz + 0.75), (tx + 0.5, -3.0, MZ + 2.6), (CX - 0.2, -0.9, MZ + 2.7)], 6), 0.07, WIRE_W))
core.append(tube2("thermo_lead1", cr([(tx, ty - 0.1, tz - 0.75), (tx + 0.3, -3.9, MZ - 0.6), (SX1 + 0.5, -3.6, MZ - 1.8)], 6), 0.07, WIRE_W))

# крыльчатка охлаждения: диск и 11 изогнутых лопаток, ступица на валу
FX = SX1 + 5.6
core.append(_prod(cyl("fan2_disc", 3.7, 0.22, (FX, 0, MZ), rot=(0, R90, 0), material=ALU, verts=96, bev=0.05)))
core.append(_prod(cyl("fan2_hub", 0.95, 1.5, (FX + 0.7, 0, MZ), rot=(0, R90, 0), material=ALU, verts=48, bev=0.15)))
for k in range(11):
    a0 = math.tau * k / 11; outline = []
    for i in range(9):
        r = 1.05 + 2.5 * i / 8; a = a0 + math.radians(38) * (i / 8) ** 1.3
        outline.append((r * math.cos(a), r * math.sin(a)))
    nrm = [(p[0] + 0.13 * math.cos(math.atan2(p[1], p[0]) + R90), p[1] + 0.13 * math.sin(math.atan2(p[1], p[0]) + R90)) for p in outline]
    bl = slab(f"fan2_blade{k}", outline + list(reversed(nrm)), 0, 1.25, 0.03, material=ALU)
    bl.location = (FX + 0.1, 0, MZ); bl.rotation_euler = (0, R90, 0)
    # slab строит в XY и выдавливает по Z; поворот на 90° по Y кладёт выдавливание вдоль оси мотора
    core.append(_prod(bl))
core.append(_prod(cyl("motor_shaft_stub", 0.45, 4.0, (SX1 + 5.0, 0, MZ), rot=(0, R90, 0), material=GEAR, verts=32)))

# =====================================================================================
# 4. КОЛОННА (нижняя часть корпуса после шва наклона): скруглённый пилон, мягко расходящийся к основанию
#    (фото 02 и 05), сверху — шарнир наклона головы и гнездо фиксатора. Старая «коробка» срезается.
# =====================================================================================
lowb = bpy.data.objects["body"]
bm = bmesh.new(); bm.from_mesh(lowb.data)
bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 4.75), plane_no=(0, 0, 1), clear_outer=True)
bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary])
bm.to_mesh(lowb.data); bm.free()

def base_h(x, y):   # высота верха основания (plan_rect 0..44 × ±11.6, R6, фаска 2.3)
    qx = abs(x - 22.0) - (22.0 - 6.0); qy = abs(y) - (11.6 - 6.0)
    sdf = math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - 6.0
    d = -sdf
    if d >= 2.3: return 4.7
    if d <= 0: return 2.4
    return 4.7 - 2.3 + math.sqrt(max(0.0, 2.3 ** 2 - (2.3 - d) ** 2))

def flare(h, rf):
    if rf <= 0 or h >= rf: return 0.0
    h = max(h, 0.0); return rf - math.sqrt(max(0.0, rf * rf - (rf - h) ** 2))

X0, X1, Y0, Y1 = CX0, CX1, -HD / 2, HD / 2
RF = {"l": 4.0, "r": 0.8, "y": 1.6}
RL, RR, ZTOP, TR = 4.0, 5.0, 21.6, 0.45
def outline_at(z):
    h = z - 4.7
    dl, dr, dy = flare(h, RF["l"]), flare(h, RF["r"]), flare(h, RF["y"])
    e = 0.0
    if z > ZTOP - TR: e = TR - math.sqrt(max(0.0, TR * TR - (z - (ZTOP - TR)) ** 2))
    pts = [(X0 - dl + e, Y0 - dy + e), (X1 + dr - e, Y0 - dy + e), (X1 + dr - e, Y1 + dy - e), (X0 - dl + e, Y1 + dy - e)]
    rad = [RL + (dl + dy) / 2 - e, RR + (dr + dy) / 2 - e, RR + (dr + dy) / 2 - e, RL + (dl + dy) / 2 - e]
    return rounded_poly(pts, [max(0.2, r) for r in rad], seg=12)
zs = [3.0] + [4.7 + 4.0 * (k / 16) ** 1.6 for k in range(17)] + [9.5, 14.0, 18.0, ZTOP - TR] + [ZTOP - TR + TR * math.sin(R90 * k / 6) for k in range(1, 7)]
me = bpy.data.meshes.new("column"); colm = bpy.data.objects.new("body_col", me); sc.collection.objects.link(colm)
bm = bmesh.new(); rings = []
for zi, z in enumerate(zs):
    row = []
    for p in outline_at(max(z, 4.7) if zi else 4.7):
        zz = z
        if zi == 0: zz = base_h(p.x, p.y) - 0.5
        elif z < 4.7 + RF["l"]: zz = min(z, base_h(p.x, p.y))
        row.append(bm.verts.new((p.x, p.y, zz)))
    rings.append(row)
n = len(rings[0])
for r1, r2 in zip(rings, rings[1:]):
    for k in range(n): bm.faces.new((r1[k], r1[(k + 1) % n], r2[(k + 1) % n], r2[k]))
bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
colm.data.materials.append(lowb.data.materials[0]); colm.modifiers.new("wn", "WEIGHTED_NORMAL")
for p in colm.data.polygons: p.use_smooth = len(p.vertices) == 4
_prod(colm)
# шарнир наклона у задней кромки колонны и гнездо фиксатора
_prod(box("col_hinge_slot", (1.5, 9.0, 0.05), (CX1 - 1.9, 0, ZTOP + 0.005), material=DARK))
_prod(cyl("col_hinge_pin", 0.42, 8.2, (CX1 - 1.9, 0, ZTOP - 0.18), rot=(R90, 0, 0), material=STEEL, verts=32))
_prod(cyl("col_lock_hole", 0.55, 0.05, (CX0 + 3.2, 0, ZTOP + 0.005), material=DARK, verts=32))
_prod(cyl("col_lock_ring", 0.75, 0.04, (CX0 + 3.2, 0, ZTOP + 0.003), material=GEAR, verts=48))

# =====================================================================================
# 5. ЧАША: снаружи зеркальная полировка, внутри — тонкая «шлифовка»; чёткая завальцованная кромка.
# =====================================================================================
BOWLM = bpy.data.materials.new("bowl_mirror"); BOWLM.use_nodes = True
nt = BOWLM.node_tree; b = nt.nodes["Principled BSDF"]
b.inputs["Base Color"].default_value = (0.93, 0.93, 0.94, 1); b.inputs["Metallic"].default_value = 1.0
tc = nt.nodes.new("ShaderNodeTexCoord"); geo = nt.nodes.new("ShaderNodeNewGeometry")
sep = nt.nodes.new("ShaderNodeSeparateXYZ"); comb = nt.nodes.new("ShaderNodeCombineXYZ")
nt.links.new(tc.outputs["Object"], sep.inputs[0]); nt.links.new(sep.outputs[0], comb.inputs[0]); nt.links.new(sep.outputs[1], comb.inputs[1])
dot = nt.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
nt.links.new(comb.outputs[0], dot.inputs[0]); nt.links.new(geo.outputs["Normal"], dot.inputs[1])
gt = nt.nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0.0
nt.links.new(dot.outputs["Value"], gt.inputs[0])
nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0
mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 0.13; mr.inputs["To Max"].default_value = 0.2
nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "FLOAT"
nt.links.new(gt.outputs[0], mix.inputs["Factor"]); nt.links.new(mr.outputs["Result"], mix.inputs["A"]); mix.inputs["B"].default_value = 0.035
nt.links.new(mix.outputs["Result"], b.inputs["Roughness"])
for n_ in ("bowl", "bowl_dome"):
    o_ = bpy.data.objects[n_]; o_.data.materials.clear(); o_.data.materials.append(BOWLM)
rim = bpy.data.objects["bowl_rim"]; rim.data.materials.clear(); rim.data.materials.append(CHROME)
rim.scale = (1, 1, 1.25)
for o_ in bpy.data.objects:
    if o_.name.startswith("handle"):
        o_.data.materials.clear(); o_.data.materials.append(CHROME)

# =====================================================================================
# 6. ЛОГОТИП: официальный SVG (tex/logo_white.png) вместо старой растровой копии
# =====================================================================================
lg = bpy.data.objects["logo"]
for nd in lg.active_material.node_tree.nodes:
    if nd.type == "TEX_IMAGE":
        img = bpy.data.images.load(os.path.join(HERE, "tex/logo_white.png"))
        nd.image = img
lg.scale = (1.0, (2367 / 297) / (2234 / 291), 1.0)

# =====================================================================================
# 7. КОРПУС НА ДЕТАЛИ (v3, правка владельца): голова отдельно от колонны.
#    Верх корпуса режется на высоте низа головы (z 31.8): выше — голова с логотипом и наклейками,
#    ниже — верх колонны (на нём панель с дисплеем 00:30). Колонна = нижняя часть + верх, отдельно от основания.
# =====================================================================================
CUTZ = 31.8
up_ = bpy.data.objects["body_up"]
cu_ = up_.copy(); cu_.data = up_.data.copy(); cu_.name = "colup"; prod.objects.link(cu_)
for o_, keep_up in ((up_, True), (cu_, False)):
    bm = bmesh.new(); bm.from_mesh(o_.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, CUTZ), plane_no=(0, 0, 1),
                           clear_inner=keep_up, clear_outer=not keep_up)
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary])
    bm.to_mesh(o_.data); bm.free()
bv_ = cu_.modifiers.new("bev_top", "BEVEL"); bv_.width = 0.35; bv_.segments = 5; bv_.limit_method = "ANGLE"; bv_.angle_limit = math.radians(55)
# шарнир наклона и гнездо фиксатора — на верхнем торце колонны
for n_ in ("col_hinge_slot", "col_hinge_pin", "col_lock_hole", "col_lock_ring"):
    o_ = bpy.data.objects[n_]; o_.location.z += CUTZ - 21.6
# верхний торец колонны: матовая посадочная плита (не «чёрный кубик»), детали шарнира — поверх неё
PLATE = mat("col_plate", (0.05, 0.05, 0.053), rough=0.55)
top_ = [p for p in cu_.data.polygons if p.normal.z > 0.9 and abs(p.center.z - CUTZ) < 0.05]
tp_ = max(top_, key=lambda p: p.area)
vs_ = [cu_.data.vertices[i].co for i in tp_.vertices]
cx_ = sum(v.x for v in vs_) / len(vs_); cy_ = sum(v.y for v in vs_) / len(vs_)
wx_ = max(v.x for v in vs_) - min(v.x for v in vs_); wy_ = max(v.y for v in vs_) - min(v.y for v in vs_)
sx_, sy_ = (wx_ - 1.4) / wx_, (wy_ - 1.4) / wy_
_prod(slab("col_plate", [(cx_ + (v.x - cx_) * sx_, cy_ + (v.y - cy_) * sy_) for v in vs_], CUTZ - 0.02, CUTZ + 0.07, 0.03, material=PLATE))
for n_ in ("col_hinge_slot", "col_lock_hole", "col_lock_ring"):
    bpy.data.objects[n_].location.z += 0.07
