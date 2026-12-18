# ATARIA AT-SM23 — ролик 9:16 «облёт + разбор на детали» в изумрудной студии (стиль BORK).
# Модель машины: guide/tools/3d/v3/build_mixer3.py (процедурная, по фото владельца), насадки: attachments.py.
# Здесь: внутренности (медный мотор, металлические шестерни, вал), изумрудная студия, камера и разбор.
# 1 единица = 1 см. Перед машины смотрит в -Y, чаша слева (x≈10.8), колонна справа (x≈34).
#
#   bl/bin/python scene.py -- still OUT.png FRAME [preview|final]
#   bl/bin/python scene.py -- anim  OUTDIR [preview|final] [START END STEP]
#   bl/bin/python scene.py -- blend OUT.blend
import bpy, bmesh, math, os, sys
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "../../.."))
V3 = os.path.join(ROOT, "guide/tools/3d/v3")
sys.path.insert(0, HERE)
from timeline import FPS, FRAMES, CAM_KEYS, explode_amount, sample_cam

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
MODE = argv[0] if argv else "still"
OUT = argv[1] if len(argv) > 1 else "/tmp/f.png"

# ---------- 1. машина из v3 (всё до студии) ----------
src = open(os.path.join(V3, "build_mixer3.py")).read()
src = src.split("# ---------- export / studio ----------")[0]
g = {"__file__": os.path.join(V3, "build_mixer3.py"), "__name__": "mixer"}
_argv = sys.argv; sys.argv = ["x", "--", "/tmp/none.png", "lib"]
exec(compile(src, "build_mixer3.py", "exec"), g)
sys.argv = _argv
exec(compile(open(os.path.join(V3, "attachments.py")).read(), "attachments.py", "exec"), g)
G = g  # helpers: mat, cyl, box, slab, lathe, tube, rounded_poly, link, smooth, COL, prod, studio, constants
sc = bpy.context.scene
prod, studio = G["prod"], G["studio"]
mat, cyl, box, slab, lathe, tube, link = G["mat"], G["cyl"], G["box"], G["slab"], G["lathe"], G["tube"], G["link"]
BX, HD, FY = G["BX"], G["HD"], G["FY"]
STEEL, CHROME, SATIN, DARK, GRAPHITE = G["STEEL"], G["CHROME"], G["SATIN"], G["DARK"], G["GRAPHITE"]

# дисплей 00:30 вместо 15:00 из v3
for m in bpy.data.materials:
    if m.use_nodes:
        for nd in m.node_tree.nodes:
            if nd.type == "TEX_IMAGE" and nd.image and nd.image.name.startswith("display3"):
                nd.image = bpy.data.images.load(os.path.join(HERE, "tex/display_0030.png"))

# крышка-брызговик в этом ролике не нужна: чистый силуэт, чаша видна целиком
for n in ("lid", "chute"):
    bpy.data.objects.remove(bpy.data.objects[n])

# ---------- 2. корпус режем по шву наклона (z = 21.6): верх (голова) уезжает вверх ----------
def apply_all(o):
    with bpy.context.temp_override(object=o, active_object=o):
        for m in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
body = bpy.data.objects["body"]; apply_all(body)
up = body.copy(); up.data = body.data.copy(); up.name = "body_up"; prod.objects.link(up)
for o, keep_up in ((body, False), (up, True)):
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 21.6), plane_no=(0, 0, 1),
                           clear_inner=keep_up, clear_outer=not keep_up)
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary])
    bm.to_mesh(o.data); bm.free()
bpy.data.objects["seam_tilt"].hide_render = True

# ---------- 3. внутренности (схема, не чертёж завода) ----------
G["COL"][0] = prod
COPPER = mat("copper", (0.80, 0.36, 0.17), metal=1.0, rough=0.28)
def copper_wire(m, scale=55.0):
    # тонкие витки обмотки: полосы вдоль оси мотора (X) рельефом
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); w = nt.nodes.new("ShaderNodeTexWave")
    w.wave_type = "BANDS"; w.bands_direction = "X"; w.inputs["Scale"].default_value = scale; w.inputs["Distortion"].default_value = 0.6
    nt.links.new(tc.outputs["Object"], w.inputs["Vector"])
    bu = nt.nodes.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = 0.6; bu.inputs["Distance"].default_value = 0.02
    nt.links.new(w.outputs["Fac"], bu.inputs["Height"]); nt.links.new(bu.outputs["Normal"], b.inputs["Normal"])
copper_wire(COPPER)
COPPER_END = mat("copper_end", (0.78, 0.34, 0.16), metal=1.0, rough=0.33)
nt = COPPER_END.node_tree; bsdf = nt.nodes["Principled BSDF"]
nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 9.0; nz.inputs["Detail"].default_value = 8
bu = nt.nodes.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = 0.8
nt.links.new(nz.outputs["Fac"], bu.inputs["Height"]); nt.links.new(bu.outputs["Normal"], bsdf.inputs["Normal"])
LAMIN = mat("lamination", (0.30, 0.31, 0.33), metal=1.0, rough=0.35)
GEAR = mat("gear_steel", (0.78, 0.79, 0.80), metal=1.0, rough=0.22)

core = []
MX0, MX1, MZ = 27.5, 35.5, 38.4        # мотор лежит в голове вдоль X, над колонной
MR = 4.3
# пакет статора: стальные пластины-рёбра
core.append(cyl("stator", MR, MX1 - MX0, ((MX0 + MX1) / 2, 0, MZ), rot=(0, math.radians(90), 0), material=LAMIN, verts=96))
for k in range(14):
    x = MX0 + 0.3 + k * (MX1 - MX0 - 0.6) / 13
    core.append(cyl(f"lam{k}", MR + 0.18, 0.12, (x, 0, MZ), rot=(0, math.radians(90), 0), material=LAMIN, verts=96))
# медная обмотка видна в четырёх окнах статора и толстыми лобовыми частями с торцов
for k in range(4):
    a = math.pi / 4 + k * math.pi / 2
    w = cyl(f"coil{k}", 1.55, MX1 - MX0 - 0.6, ((MX0 + MX1) / 2, (MR - 0.45) * math.cos(a), MZ + (MR - 0.45) * math.sin(a)),
            rot=(0, math.radians(90), 0), material=COPPER, verts=48)
    w.scale = (1.0, 1.0, 1.0); core.append(w)
for x in (MX0 - 0.6, MX1 + 0.6):
    bpy.ops.mesh.primitive_torus_add(major_radius=MR - 1.0, minor_radius=1.25, location=(x, 0, MZ), rotation=(0, math.radians(90), 0),
                                     major_segments=96, minor_segments=24)
    t = bpy.context.object; t.name = f"end_winding{x:.0f}"; t.data.materials.append(COPPER_END); G["smooth"](t); core.append(link(t))
# коллектор, вал, крыльчатка охлаждения
core.append(cyl("commutator", 1.5, 2.2, (MX1 + 2.6, 0, MZ), rot=(0, math.radians(90), 0), material=COPPER, verts=48))
core.append(cyl("motor_shaft", 0.45, 26.0, (MX1 + 3.0 - 13.0, 0, MZ), rot=(0, math.radians(90), 0), material=GEAR, verts=32))
fan = []
for k in range(9):
    a = math.tau * k / 9
    b = box(f"fan{k}", (0.15, 3.2, 1.6), (MX1 + 4.6, 1.9 * math.cos(a), MZ + 1.9 * math.sin(a)), material=GEAR, bev=0.05)
    b.rotation_euler = (a + math.radians(90) + math.radians(25), 0, 0); fan.append(b)
core += fan
core.append(cyl("fan_disc", 3.6, 0.2, (MX1 + 3.9, 0, MZ), rot=(0, math.radians(90), 0), material=GEAR, verts=64))

def gear(name, r, n, thick, loc, rot=(0, 0, 0), tooth=0.55, hole=0.0, spokes=0):
    pts = []
    for k in range(n):
        a0 = math.tau * k / n; da = math.tau / n
        for f, rr in ((0.0, r - tooth), (0.18, r - tooth), (0.30, r), (0.62, r), (0.74, r - tooth)):
            pts.append((rr * math.cos(a0 + f * da), rr * math.sin(a0 + f * da)))
    o = slab(name, pts, -thick / 2, thick / 2, 0.06, material=GEAR)
    if spokes:
        for k in range(spokes):
            a = math.tau * k / spokes + math.pi / spokes
            c = G["slab"](name + f"_w{k}", [((r * 0.42) * math.cos(a + s * 0.42), (r * 0.42) * math.sin(a + s * 0.42)) for s in (-1, 1)] +
                          [((r * 0.78) * math.cos(a + s * 0.30), (r * 0.78) * math.sin(a + s * 0.30)) for s in (1, -1)], -thick, thick, 0)
            c.modifiers.clear()
            md = o.modifiers.new("w", "BOOLEAN"); md.operation = "DIFFERENCE"; md.object = c; md.solver = "EXACT"
            o.modifiers.move(len(o.modifiers) - 1, 0)
            apply_all(o); bpy.data.objects.remove(c)
            o.modifiers.new("wn", "WEIGHTED_NORMAL")
    o.location = loc; o.rotation_euler = rot
    return o

# редуктор над планетарным узлом: шестерня на валу мотора -> большое колесо -> вал вниз к планетарке
core.append(gear("pinion", 1.5, 12, 1.6, (17.0, 0, MZ), rot=(0, math.radians(90), 0), tooth=0.4))
core.append(gear("crown", 5.6, 44, 1.1, (BX + 0.0, 0, 37.2), tooth=0.5, spokes=5))
core.append(gear("mid", 3.3, 26, 1.3, (BX + 6.6, 3.2, 35.4), tooth=0.45))
core.append(gear("low", 4.2, 34, 1.0, (BX, 0, 34.6), tooth=0.45, spokes=4))
core.append(cyl("crown_hub", 1.3, 4.6, (BX, 0, 35.6), material=GEAR, verts=48, bev=0.15))
core.append(cyl("mid_axle", 0.5, 3.6, (BX + 6.6, 3.2, 35.6), material=GEAR, verts=24))
core.append(cyl("drive_shaft", 0.6, 5.0, (BX, 0, 32.6), material=GEAR, verts=32))
# v2 (по умолчанию): детализация разбора по ТЗ — насадки, узел крепления, мотор, колонна, чаша. V1=1 — старая версия.
V2 = not os.environ.get("V1")
if V2:
    rounded_poly, CX0, CX1 = G["rounded_poly"], G["CX0"], G["CX1"]
    exec(compile(open(os.path.join(HERE, "parts_v2.py")).read(), "parts_v2.py", "exec"))
for o in core: o.hide_render = False

# ---------- 4. насадки: крюк в чаше (рабочее положение), венчик и лопатка ждут за кадром ----------
mk_hook, mk_whisk, mk_beater = (make_hook2, make_whisk2, make_beater2) if V2 else (G["make_hook"], G["make_whisk"], G["make_beater"])
hook = mk_hook(BX + 1.6, 0, 29.6)
whisk = mk_whisk(0, 0, 0)
beater = mk_beater(0, 0, 0)

# ---------- 5. группы для разбора ----------
def group(name, objs, pivot):
    e = bpy.data.objects.new(name, None); prod.objects.link(e); e.location = pivot; bpy.context.view_layer.update()
    for o in objs:
        o.parent = e; o.matrix_parent_inverse = e.matrix_world.inverted()
    return e
names = {o.name for o in prod.objects}
def pick(*prefixes):
    return [bpy.data.objects[n] for n in names if n.startswith(prefixes) and bpy.data.objects[n].parent is None]
if V2:   # v3: голова, панель с дисплеем и колонна — отдельные детали; основание стоит на месте
    UPPER = group("g_upper", pick("body_up", "seam_cap", "seam_rear", "seam_port", "port", "logo", "icons"), (22, 0, 30))
    PANEL = group("g_panel", pick("display"), (36, -10, 28.8))
    COL = group("g_col", pick("body_col", "colup", "col_", "lever", "lock", "dial"), (32, 0, 12))
else:
    UPPER = group("g_upper", pick("body_up", "seam_cap", "seam_rear", "seam_port", "port", "logo", "icons", "display"), (22, 0, 30))
HUB = group("g_hub", pick("hub", "shaft"), (BX, 0, 30))
CORE = group("g_core", [o for o in core if o.parent is None], (22, 0, 38))
BOWL = group("g_bowl", pick("bowl", "handle", "rivet", "rv"), (BX, 0, 16))
HOOK = group("g_hook", [o for o in hook if o.parent is None], (BX + 1.6, 0, 20))
WHISK = group("g_whisk", [o for o in whisk if o.parent is None], (0, 0, -10))
BEATER = group("g_beater", [o for o in beater if o.parent is None], (0, 0, -10))

# разобранное положение: всё раскрывается вверх (кадр 9:16 высокий)
GROUPS = [UPPER, HUB, CORE, BOWL, HOOK, WHISK, BEATER] + ([PANEL, COL] if V2 else [])
REST = {e.name: e.location.copy() for e in GROUPS}
OFFS = {
    "g_upper": Vector((0, 0, 40)),
    "g_core": Vector((0, 0, 15)),
    "g_hub": Vector((0, 0, 5)),
    "g_bowl": Vector((-4, -30, 8)),
    "g_col": Vector((6, 14, 8)),          # колонна чуть вверх и назад: виден зазор над основанием
    "g_panel": Vector((6, 1, 8)),       # панель с дисплеем вперёд от колонны
}
# насадки: в собранном виде венчик и лопатка спрятаны далеко слева/справа; в разобранном — висят рядом
TOOLS_IN = {"g_hook": Vector((8, -60, 30)), "g_whisk": Vector((25, -52, 42)), "g_beater": Vector((42, -60, 40))}
TOOLS_OUT = {"g_hook": REST["g_hook"], "g_whisk": Vector((25, -52, 420)), "g_beater": Vector((42, -60, 420))}
STAGGER = {"g_upper": (0.0, 0.75), "g_core": (0.15, 0.9), "g_hub": (0.2, 0.9), "g_bowl": (0.18, 0.85),
           "g_hook": (0.0, 0.75), "g_whisk": (0.35, 1.0), "g_beater": (0.4, 1.0), "g_col": (0.3, 1.0), "g_panel": (0.38, 1.0)}

def ease(t): t = max(0.0, min(1.0, t)); return t * t * t * (t * (6 * t - 15) + 10)
def sub(x, a, b): return ease((x - a) / (b - a))

def pose(frame):
    x = explode_amount(frame)
    for e in GROUPS:
        a, b = STAGGER[e.name]; k = sub(x, a, b)
        if e.name in TOOLS_IN:
            p0, p1 = TOOLS_OUT[e.name], TOOLS_IN[e.name]
            # дуга: насадки влетают сверху-сбоку
            p = p0.lerp(p1, k) + (Vector((0, 0, 14 * math.sin(math.pi * k))) if e.name == "g_hook" else Vector())
            e.location = p
            e.rotation_euler = (0, 0, math.radians(-25 + 25 * k) if e.name != "g_hook" else math.radians(140 * k))
        else:
            e.location = REST[e.name] + OFFS[e.name] * k
            if e.name == "g_upper": e.rotation_euler = (0, math.radians(-6 * math.sin(math.pi * k) ), 0)
    # мотор крутится, когда разобран; крюк медленно вращается в воздухе
    CORE.rotation_euler = (0, 0, 0)

# ---------- 6. изумрудная студия ----------
G["COL"][0] = studio
FLOOR = mat("emerald_floor", (0.004, 0.095, 0.055), rough=0.6)
# циклорама: пол переходит в стену дугой
# круговая циклорама вокруг машины: пол дугой переходит в стену со всех сторон (облёт 360°)
RW, RC = 560.0, 170.0
line = [(0.5, 0.0)] + [(RW - RC + RC * math.sin(math.pi / 2 * k / 24), RC - RC * math.cos(math.pi / 2 * k / 24)) for k in range(25)] + [(RW, 700.0)]
me = bpy.data.meshes.new("cyc"); cyc = bpy.data.objects.new("cyc", me); studio.objects.link(cyc)
bm = bmesh.new(); vs = [bm.verts.new((r, 0, z)) for r, z in line]
for v0, v1 in zip(vs, vs[1:]): bm.edges.new((v0, v1))
bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], cent=(0, 0, 0), axis=(0, 0, 1), angle=math.tau, steps=128)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-3)
bm.to_mesh(me); bm.free(); cyc.location = (22, 0, 0)
cyc.data.materials.append(FLOOR); G["smooth"](cyc)
# лёгкая неоднородность: пол чуть светлее к центру — делает свет, а не материал

def aim(o, tgt): o.rotation_euler = (Vector(tgt) - o.location).to_track_quat("-Z", "Y").to_euler()
def put(o):
    for c in o.users_collection: c.objects.unlink(o)
    studio.objects.link(o); return o
def spot(loc, tgt, energy, size_deg, blend, col, soft=10):
    bpy.ops.object.light_add(type="SPOT", location=loc); l = put(bpy.context.object)
    l.data.energy = energy; l.data.spot_size = math.radians(size_deg); l.data.spot_blend = blend
    l.data.shadow_soft_size = soft; l.data.color = col; aim(l, tgt); return l
def area(loc, tgt, energy, size, col=(1, 1, 1), cam=False):
    bpy.ops.object.light_add(type="AREA", location=loc); l = put(bpy.context.object)
    l.data.energy = energy; l.data.size = size; l.data.color = col; aim(l, tgt); return l

# тёплое пятно сверху: круг света на полу и на машине, глубокие тени вокруг
KEY = spot((12, -40, 230), (20, -6, 0), 2_600_000, 26, 0.55, (1.0, 0.86, 0.66), soft=18)
# мягкое свечение на фоне за машиной
GLOW = spot((22, -60, 120), (22, 330, 150), 5_000_000, 55, 1.0, (0.70, 1.0, 0.84), soft=40)
# контровые полосы: графит читается по краям
area((-90, 70, 70), (22, 0, 30), 60_000, 60, (0.85, 1.0, 0.92))
area((130, 60, 80), (22, 0, 30), 70_000, 50, (1.0, 0.95, 0.88))
# слабая заливка спереди, чтобы чёрное не проваливалось
area((-20, -200, 60), (22, 0, 34), 18_000, 120, (0.92, 1.0, 0.95))

# полосы-софтбоксы, которые видны только в отражениях стали и хрома
def strip(name, loc, size, power, tgt=(22, 0, 25), col=(1, 0.97, 0.92)):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc); p = put(bpy.context.object); p.name = name; p.scale = size
    em = bpy.data.materials.new(name); em.use_nodes = True; nt = em.node_tree
    for nd in list(nt.nodes):
        if nd.type == "BSDF_PRINCIPLED": nt.nodes.remove(nd)
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (*col, 1); e.inputs["Strength"].default_value = power
    nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    p.data.materials.append(em); aim(p, tgt); p.rotation_euler.rotate_axis("X", math.radians(180))
    p.visible_camera = False; p.visible_shadow = False; p.visible_diffuse = False
    return p
strip("soft_L", (-85, -60, 50), (20, 110, 1), 9.0)
strip("soft_R", (115, -70, 55), (16, 110, 1), 5.0, col=(0.92, 1.0, 0.95))
strip("soft_T", (22, -20, 140), (90, 30, 1), 3.0)
if V2:
    # только в отражениях: вертикальные софтбоксы перед чашей — чёткие блики зеркальной стали
    strip("soft_bowl_L", (-70, -120, 30), (14, 90, 1), 7.0, tgt=(6.8, -30, 17))
    strip("soft_bowl_R", (70, -140, 35), (10, 90, 1), 4.0, tgt=(6.8, -30, 17), col=(0.92, 1.0, 0.95))

world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.004, 0.022, 0.016, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0

# ---------- 7. камера ----------
bpy.ops.object.camera_add(location=(0, -150, 30)); cam = bpy.context.object; sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 24.0
cam.data.dof.use_dof = False

def cam_set(frame):
    loc, tgt, lens = sample_cam(frame)
    cam.location = loc; aim(cam, tgt); cam.data.lens = lens
    # свечение фона всегда за машиной относительно камеры
    d = Vector((tgt[0] - loc[0], tgt[1] - loc[1], 0)).normalized()
    GLOW.location = Vector((22, 0, 120)) - d * 80
    aim(GLOW, Vector((22, 0, 150)) + d * RW)

def bake():
    for f in range(1, FRAMES + 1):
        sc.frame_set(f); pose(f); cam_set(f)
        for e in GROUPS:
            e.keyframe_insert("location", frame=f); e.keyframe_insert("rotation_euler", frame=f)
        cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
        GLOW.keyframe_insert("location", frame=f); GLOW.keyframe_insert("rotation_euler", frame=f)
        cam.data.keyframe_insert("lens", frame=f)

# ---------- 8. рендер ----------
QUAL = "preview"
for a in argv[2:]:
    if a in ("preview", "mid", "final"): QUAL = a
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, FRAMES
sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"
if QUAL == "preview":
    sc.render.resolution_x, sc.render.resolution_y = 540, 960
    sc.cycles.samples = 14; sc.cycles.max_bounces = 4; sc.cycles.glossy_bounces = 3; sc.cycles.diffuse_bounces = 2
    sc.cycles.transmission_bounces = 2; sc.cycles.adaptive_threshold = 0.06
elif QUAL == "mid":
    # 1080×1920 для публикации, сэмплов меньше: быстрее финала в ~4 раза
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    sc.cycles.samples = 24; sc.cycles.max_bounces = 5; sc.cycles.glossy_bounces = 3; sc.cycles.diffuse_bounces = 2
    sc.cycles.transmission_bounces = 2; sc.cycles.adaptive_threshold = 0.05
else:
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    sc.cycles.samples = 96; sc.cycles.max_bounces = 8; sc.cycles.glossy_bounces = 5; sc.cycles.adaptive_threshold = 0.02
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.35
sc.render.use_persistent_data = True
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"

nums = [int(a) for a in argv[2:] if a.lstrip("-").isdigit()]
if MODE == "still":
    for fr in (nums or [1]):
        sc.frame_set(fr); pose(fr); cam_set(fr)
        if os.environ.get("CAM"):   # ракурс для проверочного кадра: "x,y,z,tx,ty,tz,lens"
            v = [float(t) for t in os.environ["CAM"].split(",")]
            cam.location = v[:3]; aim(cam, v[3:6]); cam.data.lens = v[6]
        p = OUT if len(nums) <= 1 else os.path.join(OUT, f"f{fr:04d}.png")
        sc.render.filepath = p; bpy.ops.render.render(write_still=True); print("rendered", p, fr)
elif MODE == "anim":
    bake()
    a, b, step = (nums + [1, FRAMES, 1][len(nums):])[:3] if nums else (1, FRAMES, 1)
    os.makedirs(OUT, exist_ok=True)
    for fr in range(a, b + 1, step):
        p = os.path.join(OUT, f"f{fr:04d}.png")
        if os.path.exists(p): continue
        sc.frame_set(fr); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
        print("FRAME", fr, flush=True)
elif MODE == "blend":
    bake(); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); print("saved", OUT)
