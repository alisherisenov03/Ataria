"""Примитивы рисования для анимаций ПДД (pycairo), кадр 1080x1920 (9:16)."""
import math
import cairo

W, H = 1080, 1920
FONT = "Inter"

# Палитра бренда «Жолдас»
C_BG = (0.06, 0.09, 0.14)
C_GRASS = (0.20, 0.33, 0.22)
C_GRASS2 = (0.18, 0.30, 0.20)
C_ROAD = (0.22, 0.23, 0.25)
C_LINE = (0.95, 0.95, 0.95)
C_YOU = (0.13, 0.47, 0.95)      # «ты» — синяя машина
C_OTHER = (0.90, 0.22, 0.22)    # другая машина — красная
C_OTHER2 = (0.98, 0.70, 0.10)
C_OK = (0.18, 0.80, 0.44)
C_BAD = (0.95, 0.26, 0.26)
C_ACCENT = (1.0, 0.80, 0.0)
C_WHITE = (1, 1, 1)

# Геометрия перекрёстка (центр сцены)
CX, CY = 540, 780
RW = 360               # ширина дороги (2 полосы)
LANE = RW / 4          # смещение центра полосы от оси = 90


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def lerp(a, b, t):
    return a + (b - a) * t


def rrect(cr, x, y, w, h, r):
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    cr.close_path()


def text(cr, s, x, y, size, color=C_WHITE, weight="bold", align="center", alpha=1.0):
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL,
                        cairo.FONT_WEIGHT_BOLD if weight == "bold" else cairo.FONT_WEIGHT_NORMAL)
    cr.set_font_size(size)
    ext = cr.text_extents(s)
    if align == "center":
        tx = x - ext.x_advance / 2
    elif align == "right":
        tx = x - ext.x_advance
    else:
        tx = x
    cr.set_source_rgba(*color, alpha)
    cr.move_to(tx, y)
    cr.show_text(s)
    return ext.x_advance


def wrap(cr, s, size, max_w, weight="bold"):
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL,
                        cairo.FONT_WEIGHT_BOLD if weight == "bold" else cairo.FONT_WEIGHT_NORMAL)
    cr.set_font_size(size)
    words, lines, cur = s.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if cr.text_extents(t).x_advance > max_w and cur:
            lines.append(cur)
            cur = w_
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def text_block(cr, s, x, y, size, max_w, color=C_WHITE, lh=1.22, weight="bold", alpha=1.0, align="center"):
    lines = wrap(cr, s, size, max_w, weight)
    for i, ln in enumerate(lines):
        text(cr, ln, x, y + i * size * lh, size, color, weight, align, alpha)
    return len(lines) * size * lh


def background(cr):
    cr.set_source_rgb(*C_BG)
    cr.paint()


def grass(cr, top=240, bottom=1320):
    cr.save()
    cr.rectangle(0, top, W, bottom - top)
    cr.clip()
    cr.set_source_rgb(*C_GRASS)
    cr.paint()
    # лёгкая текстура полосами
    cr.set_source_rgb(*C_GRASS2)
    for i in range(0, W + 400, 80):
        cr.move_to(i, top)
        cr.line_to(i - 400, bottom)
        cr.set_line_width(30)
        cr.stroke()
    cr.restore()


def dashed(cr, x1, y1, x2, y2, dash=40, gap=30, width=6, color=C_LINE):
    cr.save()
    cr.set_source_rgb(*color)
    cr.set_line_width(width)
    cr.set_dash([dash, gap])
    cr.move_to(x1, y1)
    cr.line_to(x2, y2)
    cr.stroke()
    cr.restore()


def crossroads(cr, top=240, bottom=1320, zebra_south=False, zebra_north=False):
    """Перекрёсток равнозначных дорог (без знаков приоритета)."""
    grass(cr, top, bottom)
    cr.save()
    cr.rectangle(0, top, W, bottom - top)
    cr.clip()
    cr.set_source_rgb(*C_ROAD)
    cr.rectangle(CX - RW / 2, top, RW, bottom - top)   # вертикальная
    cr.fill()
    cr.rectangle(0, CY - RW / 2, W, RW)                # горизонтальная
    cr.fill()
    # бордюры
    cr.set_source_rgb(0.75, 0.75, 0.72)
    cr.set_line_width(5)
    for (x1, y1, x2, y2) in [
        (CX - RW / 2, top, CX - RW / 2, CY - RW / 2), (CX + RW / 2, top, CX + RW / 2, CY - RW / 2),
        (CX - RW / 2, CY + RW / 2, CX - RW / 2, bottom), (CX + RW / 2, CY + RW / 2, CX + RW / 2, bottom),
        (0, CY - RW / 2, CX - RW / 2, CY - RW / 2), (CX + RW / 2, CY - RW / 2, W, CY - RW / 2),
        (0, CY + RW / 2, CX - RW / 2, CY + RW / 2), (CX + RW / 2, CY + RW / 2, W, CY + RW / 2)]:
        cr.move_to(x1, y1)
        cr.line_to(x2, y2)
        cr.stroke()
    # осевые прерывистые
    dashed(cr, CX, top, CX, CY - RW / 2 - 10)
    dashed(cr, CX, CY + RW / 2 + 10, CX, bottom)
    dashed(cr, 0, CY, CX - RW / 2 - 10, CY)
    dashed(cr, CX + RW / 2 + 10, CY, W, CY)
    if zebra_south:
        zebra(cr, CX, CY + RW / 2 + 120, horizontal_road=False)
    if zebra_north:
        zebra(cr, CX, CY - RW / 2 - 120, horizontal_road=False)
    cr.restore()


def straight_road(cr, top=240, bottom=1320, zebra_y=None, solid_center=False):
    """Прямая двухполосная дорога по вертикали, опционально с «зеброй»."""
    grass(cr, top, bottom)
    cr.save()
    cr.rectangle(0, top, W, bottom - top)
    cr.clip()
    cr.set_source_rgb(*C_ROAD)
    cr.rectangle(CX - RW / 2, top, RW, bottom - top)
    cr.fill()
    # тротуары
    cr.set_source_rgb(0.55, 0.55, 0.53)
    cr.rectangle(CX - RW / 2 - 90, top, 90, bottom - top)
    cr.rectangle(CX + RW / 2, top, 90, bottom - top)
    cr.fill()
    if solid_center:
        cr.set_source_rgb(*C_LINE)
        cr.set_line_width(6)
        cr.move_to(CX, top)
        cr.line_to(CX, bottom)
        cr.stroke()
    else:
        dashed(cr, CX, top, CX, bottom)
    if zebra_y is not None:
        zebra(cr, CX, zebra_y, horizontal_road=False)
    cr.restore()


def zebra(cr, x, y, horizontal_road=False, length=None):
    """«Зебра» поперёк вертикальной дороги, центр (x, y)."""
    cr.set_source_rgb(*C_LINE)
    stripes = 8
    sw = RW / (stripes * 2 - 1)
    for i in range(stripes):
        cr.rectangle(x - RW / 2 + i * 2 * sw, y - 50, sw, 100)
    cr.fill()


def sign_pedestrian(cr, x, y, s=1.0):
    """Знак 5.16.1/5.16.2 «Пешеходный переход» (синий квадрат, белый треугольник)."""
    cr.save()
    cr.translate(x, y)
    cr.scale(s, s)
    # стойка
    cr.set_source_rgb(0.6, 0.6, 0.6)
    cr.rectangle(-4, 0, 8, 70)
    cr.fill()
    rrect(cr, -40, -80, 80, 80, 8)
    cr.set_source_rgb(0.1, 0.35, 0.8)
    cr.fill_preserve()
    cr.set_source_rgb(1, 1, 1)
    cr.set_line_width(3)
    cr.stroke()
    cr.move_to(0, -72)
    cr.line_to(32, -14)
    cr.line_to(-32, -14)
    cr.close_path()
    cr.fill()
    # человечек
    cr.set_source_rgb(0, 0, 0)
    cr.arc(2, -52, 5, 0, 2 * math.pi)
    cr.fill()
    cr.set_line_width(4)
    cr.move_to(0, -46)
    cr.line_to(-4, -32)
    cr.line_to(-12, -20)
    cr.move_to(-4, -32)
    cr.line_to(6, -20)
    cr.move_to(-1, -42)
    cr.line_to(10, -36)
    cr.stroke()
    cr.restore()


def car(cr, x, y, angle, color, label=None, glow=None, scale=1.0, alpha=1.0, blink=None):
    """Машина вид сверху. angle: 0 — едет вверх (на север), 90 — вправо (восток), 180 — вниз, 270 — влево."""
    cr.save()
    cr.translate(x, y)
    cr.rotate(math.radians(angle))
    cr.scale(scale, scale)
    w, h = 100, 176
    if glow:
        cr.set_source_rgba(*glow, 0.35 * alpha)
        rrect(cr, -w / 2 - 18, -h / 2 - 18, w + 36, h + 36, 34)
        cr.fill()
    # тень
    cr.set_source_rgba(0, 0, 0, 0.35 * alpha)
    rrect(cr, -w / 2 + 6, -h / 2 + 8, w, h, 22)
    cr.fill()
    # кузов
    cr.set_source_rgba(*color, alpha)
    rrect(cr, -w / 2, -h / 2, w, h, 22)
    cr.fill()
    # лобовое и заднее стекло
    cr.set_source_rgba(0.12, 0.16, 0.22, 0.9 * alpha)
    rrect(cr, -w / 2 + 12, -h / 2 + 34, w - 24, 34, 8)
    cr.fill()
    rrect(cr, -w / 2 + 14, h / 2 - 50, w - 28, 24, 6)
    cr.fill()
    # крыша
    cr.set_source_rgba(min(1, color[0] + 0.12), min(1, color[1] + 0.12), min(1, color[2] + 0.12), alpha)
    rrect(cr, -w / 2 + 14, -h / 2 + 72, w - 28, 50, 8)
    cr.fill()
    # фары
    cr.set_source_rgba(1, 0.97, 0.75, alpha)
    cr.rectangle(-w / 2 + 10, -h / 2 + 4, 20, 8)
    cr.rectangle(w / 2 - 30, -h / 2 + 4, 20, 8)
    cr.fill()
    # поворотник
    if blink is not None and int(blink * 4) % 2 == 0:
        side = blink_side = 1 if blink >= 0 else -1
        cr.set_source_rgba(1, 0.65, 0, alpha)
        cr.rectangle(side * (w / 2 - 6) - 6, -h / 2 + 2, 12, 14)
        cr.rectangle(side * (w / 2 - 6) - 6, h / 2 - 16, 12, 14)
        cr.fill()
    cr.restore()
    if label:
        lx, ly = x, y
        cr.save()
        cr.set_source_rgba(0, 0, 0, 0.55 * alpha)
        cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        cr.set_font_size(34)
        tw = cr.text_extents(label).x_advance
        rrect(cr, lx - tw / 2 - 14, ly - 130, tw + 28, 50, 14)
        cr.fill()
        text(cr, label, lx, ly - 93, 34, C_WHITE, alpha=alpha)
        cr.restore()


def pedestrian(cr, x, y, color=(0.98, 0.85, 0.2), phase=0.0, alpha=1.0, glow=False, scale=1.6):
    cr.save()
    cr.translate(x, y)
    cr.scale(scale, scale)
    if glow:
        cr.set_source_rgba(*C_ACCENT, 0.35 * alpha)
        cr.arc(0, 0, 52, 0, 2 * math.pi)
        cr.fill()
    # ноги (шаг)
    sw = math.sin(phase * 2 * math.pi) * 12
    cr.set_source_rgba(0.15, 0.15, 0.2, alpha)
    cr.arc(-10, sw, 9, 0, 2 * math.pi)
    cr.fill()
    cr.arc(10, -sw, 9, 0, 2 * math.pi)
    cr.fill()
    # тело
    cr.set_source_rgba(*color, alpha)
    cr.arc(0, 0, 24, 0, 2 * math.pi)
    cr.fill()
    cr.set_source_rgba(0.35, 0.22, 0.12, alpha)
    cr.arc(0, 0, 13, 0, 2 * math.pi)
    cr.fill()
    cr.restore()


def arrow(cr, pts, color, width=14, alpha=0.9, progress=1.0, head=34):
    """Стрелка траектории по ломаной pts; progress 0..1 — какая часть нарисована."""
    if progress <= 0:
        return
    segs = [(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    lens = [math.dist(a, b) for a, b in segs]
    total = sum(lens) * progress
    cr.save()
    cr.set_source_rgba(*color, alpha)
    cr.set_line_width(width)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.set_line_join(cairo.LINE_JOIN_ROUND)
    cr.move_to(*pts[0])
    end, d_ang = pts[0], 0
    for (a, b), L in zip(segs, lens):
        if total <= 0:
            break
        k = min(1, total / L) if L else 1
        end = (lerp(a[0], b[0], k), lerp(a[1], b[1], k))
        d_ang = math.atan2(b[1] - a[1], b[0] - a[0])
        cr.line_to(*end)
        total -= L
    cr.stroke()
    cr.translate(*end)
    cr.rotate(d_ang)
    cr.move_to(head * 0.6, 0)
    cr.line_to(-head * 0.6, -head * 0.6)
    cr.line_to(-head * 0.6, head * 0.6)
    cr.close_path()
    cr.fill()
    cr.restore()


def path_point(pts, t):
    """Точка и угол движения на ломаной при доле пути t (0..1). Угол в градусах как у car()."""
    segs = [(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    lens = [math.dist(a, b) for a, b in segs]
    total = sum(lens)
    d = max(0, min(1, t)) * total
    for (a, b), L in zip(segs, lens):
        if d <= L or (a, b) == segs[-1]:
            k = d / L if L else 0
            k = min(1, k)
            ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) + 90
            return lerp(a[0], b[0], k), lerp(a[1], b[1], k), ang
        d -= L
    a, b = segs[-1]
    return b[0], b[1], math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) + 90


def big_mark(cr, ok, x, y, s=1.0, alpha=1.0):
    """Большая галочка или крестик в круге."""
    cr.save()
    cr.translate(x, y)
    cr.scale(s, s)
    col = C_OK if ok else C_BAD
    cr.set_source_rgba(*col, 0.95 * alpha)
    cr.arc(0, 0, 90, 0, 2 * math.pi)
    cr.fill()
    cr.set_source_rgba(1, 1, 1, alpha)
    cr.set_line_width(22)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    if ok:
        cr.move_to(-40, 2)
        cr.line_to(-10, 34)
        cr.line_to(44, -30)
    else:
        cr.move_to(-36, -36)
        cr.line_to(36, 36)
        cr.move_to(36, -36)
        cr.line_to(-36, 36)
    cr.stroke()
    cr.restore()


def crash_burst(cr, x, y, t):
    """Вспышка столкновения, t 0..1."""
    cr.save()
    cr.translate(x, y)
    r = 60 + 140 * ease_out(t)
    a = 1 - t * 0.7
    cr.set_source_rgba(1, 0.85, 0.2, a)
    n = 12
    cr.move_to(r, 0)
    for i in range(1, n * 2 + 1):
        ang = math.pi * i / n
        rr = r if i % 2 == 0 else r * 0.5
        cr.line_to(rr * math.cos(ang), rr * math.sin(ang))
    cr.close_path()
    cr.fill()
    cr.restore()


def header(cr, brand_alpha=1.0, tag="ПДД РК · разбор"):
    """Верхняя плашка бренда (в безопасной зоне)."""
    rrect(cr, 60, 120, 960, 100, 30)
    cr.set_source_rgba(1, 1, 1, 0.07 * brand_alpha)
    cr.fill()
    # логотип: руль-кружок
    cr.set_source_rgba(*C_ACCENT, brand_alpha)
    cr.set_line_width(8)
    cr.new_path()
    cr.arc(118, 170, 26, 0, 2 * math.pi)
    cr.stroke()
    cr.arc(118, 170, 7, 0, 2 * math.pi)
    cr.fill()
    for a in (90, 210, 330):
        cr.move_to(118, 170)
        cr.line_to(118 + 26 * math.cos(math.radians(a)), 170 + 26 * math.sin(math.radians(a)))
        cr.stroke()
    text(cr, "Жолдас", 162, 186, 44, C_WHITE, align="left", alpha=brand_alpha)
    text(cr, tag, 990, 182, 32, (0.75, 0.8, 0.88), weight="normal", align="right", alpha=brand_alpha)


def subtitle(cr, s, alpha=1.0, y=1380, size=54, color=C_WHITE):
    """Субтитр в нижней части (над зоной интерфейса Reels)."""
    if not s:
        return
    lines = wrap(cr, s, size, 900)
    lh = size * 1.25
    h = len(lines) * lh + 50
    rrect(cr, 60, y, 960, h, 30)
    cr.set_source_rgba(0, 0, 0, 0.62 * alpha)
    cr.fill()
    for i, ln in enumerate(lines):
        text(cr, ln, W / 2, y + 25 + size + i * lh - 8, size, color, alpha=alpha)


def card(cr, title, body, alpha=1.0, y=420, accent=C_ACCENT, title_size=64, body_size=48, h=None):
    """Карточка с правилом/выводом поверх сцены."""
    lines_t = wrap(cr, title, title_size, 860)
    lines_b = wrap(cr, body, body_size, 860, weight="normal")
    hh = h or (len(lines_t) * title_size * 1.2 + len(lines_b) * body_size * 1.3 + 140)
    rrect(cr, 60, y, 960, hh, 40)
    cr.set_source_rgba(0.04, 0.06, 0.10, 0.93 * alpha)
    cr.fill()
    rrect(cr, 60, y, 18, hh, 9)
    cr.set_source_rgba(*accent, alpha)
    cr.fill()
    yy = y + 50 + title_size
    for ln in lines_t:
        text(cr, ln, 110, yy, title_size, accent, align="left", alpha=alpha)
        yy += title_size * 1.2
    yy += 20
    for ln in lines_b:
        text(cr, ln, 110, yy, body_size, C_WHITE, weight="normal", align="left", alpha=alpha)
        yy += body_size * 1.3
    return hh


def option_buttons(cr, opts, chosen=None, correct=None, alpha=1.0, y=1380):
    """Варианты ответа A/B/C как в тесте."""
    letters = "АБВГ"
    bh = 104
    for i, o in enumerate(opts):
        yy = y + i * (bh + 18)
        col = (1, 1, 1)
        bg = (0.12, 0.15, 0.22)
        if correct is not None and i == correct:
            bg = C_OK
        elif chosen is not None and i == chosen and chosen != correct:
            bg = C_BAD
        rrect(cr, 60, yy, 960, bh, 26)
        cr.set_source_rgba(*bg, 0.95 * alpha)
        cr.fill()
        text(cr, letters[i], 110, yy + 68, 46, C_ACCENT if bg == (0.12, 0.15, 0.22) else col, align="left", alpha=alpha)
        text(cr, o, 170, yy + 66, 40, col, weight="bold", align="left", alpha=alpha)
