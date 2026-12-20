"""Ещё 10 видео-разборов. Общий шаблон quiz(): хук → вопрос → «что будет, если ошибиться» → как правильно →
правило → как запомнить → CTA. Каждая сцена описывает только «мир» (дорога, машины) по фазам.
Пункты и формулировки — из content/questions.json (сверены с ПДД РК, приказ МВД № 534, ред. 2026).
"""
import math
from gfx import *  # noqa
from timeline import Beat
from scenes import top_question, subs_for, cta_beat, fade_in, YOU_X, OPP_X, WEST_Y, EAST_Y

STOP_S = CY + RW / 2 + 110      # 1070 — «ты» перед перекрёстком (с юга)
STOP_N = CY - RW / 2 - 110      # 490 — встречная перед перекрёстком (с севера)
STOP_W = CX - RW / 2 - 110      # 250 — машина слева перед перекрёстком


def seg(t, a, b):
    """Доля 0..1 внутри интервала [a, b] с плавностью."""
    return ease(max(0.0, min(1.0, (t - a) / (b - a))))


# ----------------------------------------------------------------------- доп. графика
def traffic_light(cr, x, y, main="green", arrow=False, s=0.8):
    """Светофор (вид «в лоб») рядом с дорогой. main: red/yellow/green; arrow — доп. секция со стрелкой направо."""
    cr.save()
    cr.translate(x, y)
    cr.scale(s, s)
    cr.set_source_rgb(0.5, 0.5, 0.5)
    cr.rectangle(-5, 190, 10, 60)
    cr.fill()
    rrect(cr, -40, 0, 80, 200, 16)
    cr.set_source_rgb(0.08, 0.08, 0.09)
    cr.fill()
    cols = {"red": (0.95, 0.2, 0.2), "yellow": (1, 0.8, 0.1), "green": (0.2, 0.9, 0.4)}
    for i, k in enumerate(("red", "yellow", "green")):
        on = k == main
        c = cols[k]
        cr.set_source_rgba(*c, 1 if on else 0.18)
        cr.arc(0, 36 + i * 64, 25, 0, 2 * math.pi)
        cr.fill()
    if arrow:
        rrect(cr, 44, 128, 72, 72, 14)
        cr.set_source_rgb(0.08, 0.08, 0.09)
        cr.fill()
        cr.set_source_rgb(0.2, 0.9, 0.4)
        cr.set_line_width(9)
        cr.move_to(58, 164)
        cr.line_to(96, 164)
        cr.stroke()
        cr.move_to(106, 164)
        cr.line_to(88, 148)
        cr.line_to(88, 180)
        cr.close_path()
        cr.fill()
    cr.restore()


def tram_rails(cr, y):
    """Трамвайные пути вдоль горизонтальной дороги."""
    cr.save()
    cr.set_source_rgba(0.45, 0.45, 0.48, 1)
    for i in range(0, W, 40):
        cr.rectangle(i, y - 42, 12, 84)
    cr.fill()
    cr.set_source_rgb(0.78, 0.78, 0.8)
    cr.set_line_width(7)
    for dy in (-30, 30):
        cr.move_to(0, y + dy)
        cr.line_to(W, y + dy)
        cr.stroke()
    cr.restore()


def tram(cr, x, y, angle=90, glow=None):
    """Трамвай (вид сверху), длинный. angle как у car()."""
    cr.save()
    cr.translate(x, y)
    cr.rotate(math.radians(angle))
    w, h = 112, 360
    if glow:
        cr.set_source_rgba(*glow, 0.35)
        rrect(cr, -w / 2 - 18, -h / 2 - 18, w + 36, h + 36, 34)
        cr.fill()
    cr.set_source_rgba(0, 0, 0, 0.35)
    rrect(cr, -w / 2 + 6, -h / 2 + 8, w, h, 26)
    cr.fill()
    cr.set_source_rgb(0.95, 0.62, 0.12)
    rrect(cr, -w / 2, -h / 2, w, h, 26)
    cr.fill()
    cr.set_source_rgb(0.85, 0.85, 0.85)
    rrect(cr, -w / 2 + 14, -h / 2 + 40, w - 28, h - 80, 10)
    cr.fill()
    cr.set_source_rgb(0.12, 0.16, 0.22)
    rrect(cr, -w / 2 + 12, -h / 2 + 10, w - 24, 26, 8)
    cr.fill()
    # токоприёмник
    cr.set_source_rgb(0.25, 0.25, 0.25)
    cr.set_line_width(6)
    cr.move_to(-30, -20)
    cr.line_to(30, 20)
    cr.move_to(30, -20)
    cr.line_to(-30, 20)
    cr.stroke()
    cr.restore()
    side_label(cr, "ТРАМВАЙ", x, y - 88, C_ACCENT, 30)


def truck(cr, x, y, angle=0, color=(0.55, 0.58, 0.62)):
    cr.save()
    cr.translate(x, y)
    cr.rotate(math.radians(angle))
    w, h = 116, 320
    cr.set_source_rgba(0, 0, 0, 0.35)
    rrect(cr, -w / 2 + 6, -h / 2 + 8, w, h, 16)
    cr.fill()
    cr.set_source_rgb(0.25, 0.35, 0.55)        # кабина
    rrect(cr, -w / 2, -h / 2, w, 90, 16)
    cr.fill()
    cr.set_source_rgb(*color)                  # кузов
    rrect(cr, -w / 2, -h / 2 + 100, w, h - 100, 10)
    cr.fill()
    cr.set_source_rgb(0.12, 0.16, 0.22)
    rrect(cr, -w / 2 + 12, -h / 2 + 10, w - 24, 26, 6)
    cr.fill()
    cr.restore()


def zebra_h(cr, x, y):
    """«Зебра» поперёк горизонтальной дороги, центр (x, y)."""
    cr.set_source_rgb(*C_LINE)
    stripes = 8
    sh = RW / (stripes * 2 - 1)
    for i in range(stripes):
        cr.rectangle(x - 50, y - RW / 2 + i * 2 * sh, 100, sh)
    cr.fill()


def lane_arrows_up(cr, xs, ys):
    for lx in xs:
        for ly in ys:
            cr.set_source_rgba(1, 1, 1, 0.85)
            cr.rectangle(lx - 8, ly, 16, 90)
            cr.fill()
            cr.move_to(lx, ly - 50)
            cr.line_to(lx + 34, ly + 4)
            cr.line_to(lx - 34, ly + 4)
            cr.close_path()
            cr.fill()


def railway(cr, y):
    """Ж/д переезд поперёк вертикальной дороги."""
    cr.save()
    cr.set_source_rgb(0.35, 0.3, 0.26)
    cr.rectangle(0, y - 60, W, 120)
    cr.fill()
    cr.set_source_rgb(0.5, 0.42, 0.33)
    for i in range(0, W, 46):
        cr.rectangle(i, y - 52, 18, 104)
    cr.fill()
    cr.set_source_rgb(0.8, 0.8, 0.82)
    cr.set_line_width(8)
    for dy in (-26, 26):
        cr.move_to(0, y + dy)
        cr.line_to(W, y + dy)
        cr.stroke()
    # асфальт настила на дороге
    cr.set_source_rgba(*C_ROAD, 0.55)
    cr.rectangle(CX - RW / 2, y - 60, RW, 120)
    cr.fill()
    cr.restore()
    # знак «Ж/Д переезд без шлагбаума» — крест (Андреевский)
    cr.save()
    cr.translate(CX + RW / 2 + 140, y + 170)
    cr.set_source_rgb(0.6, 0.6, 0.6)
    cr.rectangle(-4, 0, 8, 80)
    cr.fill()
    for a in (35, -35):
        cr.save()
        cr.rotate(math.radians(a))
        cr.set_source_rgb(1, 1, 1)
        cr.rectangle(-60, -11, 120, 22)
        cr.fill()
        cr.set_source_rgb(0.85, 0.15, 0.15)
        for k in (-45, -5, 35):
            cr.rectangle(k, -11, 14, 22)
        cr.fill()
        cr.restore()
    cr.restore()


def ruler(cr, x, y1, y2, label, color=C_ACCENT, alpha=1.0):
    """Вертикальная линейка расстояния с подписью."""
    cr.save()
    cr.set_source_rgba(*color, alpha)
    cr.set_line_width(6)
    cr.move_to(x, y1)
    cr.line_to(x, y2)
    for yy in (y1, y2):
        cr.move_to(x - 22, yy)
        cr.line_to(x + 22, yy)
    cr.stroke()
    cr.restore()
    cr.save()
    cr.translate(x - 40, (y1 + y2) / 2)
    cr.rotate(-math.pi / 2)
    text(cr, label, 0, 0, 40, color, alpha=alpha)
    cr.restore()


def side_label(cr, s, x, y, color=C_WHITE, size=36, alpha=1.0):
    cr.save()
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    cr.set_font_size(size)
    tw = cr.text_extents(s).x_advance
    rrect(cr, x - tw / 2 - 16, y - size - 6, tw + 32, size + 26, 14)
    cr.set_source_rgba(0, 0, 0, 0.6 * alpha)
    cr.fill()
    cr.restore()
    text(cr, s, x, y + 4, size, color, alpha=alpha)


# ----------------------------------------------------------------------- шаблон
def quiz(world, hook, question, opts, correct, wrong, say, wrong_title, right_title,
         rule_title, rule_body, trick, crash=None, crash_t=0.5, wrong_sfx="crash", right_min=6.0):
    """world(cr, phase, t, sec): phase ∈ hook|q|wrong|right|rule."""

    def W_(cr, ph, t, sec):
        background(cr)
        cr.save()
        cr.rectangle(0, 232, W, 1320 - 232)
        cr.clip()
        world(cr, ph, t, sec)
        cr.restore()
        header(cr)

    def b_hook(cr, t, sec, b):
        W_(cr, "hook", t, sec)
        top_question(cr, hook, size=56, alpha=fade_in(t, 0.1))
        subtitle(cr, subs_for(b, sec))

    def b_q(cr, t, sec, b):
        W_(cr, "q", t, sec)
        top_question(cr, question, color=C_ACCENT, size=60)
        option_buttons(cr, opts, alpha=fade_in(t, 0.1))
        cr.set_source_rgba(*C_ACCENT, 0.9)
        cr.set_line_width(10)
        cr.new_path()
        cr.arc(1000, 270, 34, -math.pi / 2, -math.pi / 2 + 2 * math.pi * (1 - t))
        cr.stroke()

    def b_wrong(cr, t, sec, b):
        W_(cr, "wrong", t, sec)
        if t > crash_t:
            if crash:
                crash_burst(cr, crash[0], crash[1], min(1, (t - crash_t) / 0.3))
            big_mark(cr, False, W / 2, 1150, s=ease_out((t - crash_t) / 0.2))
        top_question(cr, wrong_title, color=C_BAD, size=56)
        option_buttons(cr, [opts[wrong]], chosen=0, correct=-1)
        subtitle(cr, subs_for(b, sec), y=1520, size=46)

    def b_right(cr, t, sec, b):
        W_(cr, "right", t, sec)
        top_question(cr, right_title, color=C_OK, size=56)
        option_buttons(cr, [opts[correct]], correct=0)
        if t > 0.1:
            big_mark(cr, True, 930, 1230, s=0.6 * ease_out((t - 0.1) / 0.15))
        subtitle(cr, subs_for(b, sec), y=1520, size=46)

    def b_rule(cr, t, sec, b):
        W_(cr, "rule", 1.0, sec)
        card(cr, rule_title, rule_body, alpha=fade_in(t, 0.12), y=360)
        subtitle(cr, subs_for(b, sec))

    def b_trick(cr, t, sec, b):
        background(cr)
        header(cr)
        a = fade_in(t, 0.12)
        text(cr, "Как запомнить", W / 2, 520, 64, C_ACCENT, alpha=a)
        text_block(cr, trick, W / 2, 700, 66, 900, C_WHITE, alpha=a)
        subtitle(cr, subs_for(b, sec), y=1420)

    sfx_w = (wrong_sfx, 0.4 + crash_t * 3.0) if wrong_sfx else None
    beats = [
        Beat(b_hook, say=say["hook"], min_dur=3.2),
        Beat(b_q, say="Выбери ответ.", sub="", min_dur=3.5),
        Beat(b_wrong, say=say["wrong"], sfx=sfx_w, min_dur=3.6),
        Beat(b_right, say=say["right"], sfx=("ok", 0.4), min_dur=right_min),
        Beat(b_rule, say=say["rule"]),
        Beat(b_trick, say=say["trick"], min_dur=3.0),
    ]
    return beats


def with_cta(beats, cta):
    return beats + [cta_beat()] if cta else beats


# ======================================================================= 1. Трамвай слева (п. 103)
def scene_tram(cta=True):
    RAIL_Y = EAST_Y

    def world(cr, ph, t, sec):
        background(cr)
        crossroads(cr)
        tram_rails(cr, RAIL_Y)
        header(cr)
        you = (YOU_X, STOP_S)
        tx = 60
        glow = None
        if ph == "hook":
            you = (YOU_X, lerp(1500, STOP_S, ease(t)))
            tx = lerp(-260, 60, ease(t))
        elif ph == "q":
            arrow(cr, [(YOU_X, STOP_S - 100), (YOU_X, 420)], C_YOU, progress=ease(t / 0.5), alpha=0.75)
            arrow(cr, [(250, RAIL_Y), (1000, RAIL_Y)], C_OTHER, progress=ease(t / 0.5), alpha=0.75)
        elif ph == "wrong":
            k = seg(t, 0, 0.5)
            you = (YOU_X, lerp(STOP_S, RAIL_Y + 150, k))
            tx = lerp(60, YOU_X - 230, k)
        elif ph == "right":
            tx = lerp(60, 1500, seg(t, 0, 0.55))
            you = (YOU_X, lerp(STOP_S, 380, seg(t, 0.6, 1)))
            glow = C_OK if t < 0.6 else None
        tram(cr, tx, RAIL_Y, 90)
        car(cr, you[0], you[1], 0, C_YOU, "ТЫ", glow=glow)

    beats = quiz(
        world,
        hook="Ты едешь прямо. Слева — трамвай. Кто первый?",
        question="Кто проезжает первым?",
        opts=["Я — трамвай же слева", "Трамвай", "Одновременно"], correct=1, wrong=0,
        say={
            "hook": "Перекрёсток равнозначных дорог. Ты едешь прямо, а слева приближается трамвай. Кто проезжает первым?",
            "wrong": "Многие думают: трамвай слева, значит, он уступает. Если поехать — столкновение. Это ошибка.",
            "right": "Правильно — пропустить трамвай. На равнозначном перекрёстке у трамвая преимущество, даже если он слева.",
            "rule": "Правило: на перекрёстке равнозначных дорог трамвай имеет преимущество перед безрельсовым транспортом, независимо от направления движения.",
            "trick": "Как запомнить: помеха справа работает между машинами. Трамвай на равнозначном перекрёстке — первый, откуда бы он ни ехал.",
        },
        wrong_title="Если «помеха справа» на трамвай…", right_title="Правильно: пропустить трамвай",
        rule_title="Трамвай на равнозначном перекрёстке",
        rule_body="Трамвай имеет преимущество перед безрельсовым транспортом независимо от направления его движения. ПДД РК, п. 103",
        trick="Помеха справа — между машинами. Трамвай — первый, откуда бы ни ехал.",
        crash=(YOU_X, RAIL_Y - 10),
    )
    return with_cta(beats, cta)


# ======================================================================= 2. Налево, а встречный — направо (п. 104)
TURN_L = [(YOU_X, STOP_S), (YOU_X, CY + 60), (CX + 20, WEST_Y + 10), (CX - RW / 2, WEST_Y), (-220, WEST_Y)]
WAIT_L = 0.2


def scene_left_right(cta=True):
    opp_path = [(OPP_X, STOP_N), (OPP_X, CY - RW / 2 + 10), (OPP_X - 50, WEST_Y + 5), (CX - RW / 2, WEST_Y), (-220, WEST_Y)]

    def world(cr, ph, t, sec):
        background(cr)
        crossroads(cr)
        header(cr)
        you = path_point(TURN_L, 0)
        opp = path_point(opp_path, 0)
        glow, blink, oblink = None, -sec, sec
        if ph == "hook":
            you = (YOU_X, lerp(1500, STOP_S, ease(t)), 0)
            opp = (OPP_X, lerp(180, STOP_N, ease(t)), 180)
        elif ph == "q":
            arrow(cr, TURN_L[:4] + [(150, WEST_Y)], C_YOU, progress=ease(t / 0.5), alpha=0.7)
            arrow(cr, opp_path[:4] + [(150, WEST_Y - 4)], C_OTHER, progress=ease(t / 0.5), alpha=0.7)
        elif ph == "wrong":
            you = path_point(TURN_L, 0.62 * seg(t, 0, 0.5))
            opp = path_point(opp_path, 0.25 * seg(t, 0, 0.5))
        elif ph == "right":
            p = WAIT_L * seg(t, 0, 0.18) if t < 0.62 else lerp(WAIT_L, 1, seg(t, 0.62, 1))
            you = path_point(TURN_L, p)
            opp = path_point(opp_path, seg(t, 0.08, 0.6))
            glow = C_OK if 0.18 < t < 0.62 else None
        o = opp if len(opp) == 3 else (*opp, 180)
        car(cr, o[0], o[1], o[2], C_OTHER, blink=oblink)
        car(cr, you[0], you[1], you[2], C_YOU, "ТЫ", glow=glow, blink=blink)

    beats = quiz(
        world,
        hook="Ты — налево. Встречный — направо. Пропускать?",
        question="Нужно ли пропустить встречного?",
        opts=["Нет — он ведь поворачивает", "Да, нужно уступить", "Нет, это он уступает мне"], correct=1, wrong=0,
        say={
            "hook": "Нерегулируемый перекрёсток. Ты поворачиваешь налево, а встречный — направо. Его нужно пропустить?",
            "wrong": "Вы оба заезжаете на одну и ту же дорогу. Если не уступить — столкновение. Это ошибка.",
            "right": "Правильно — уступить. Встречный едет направо, у него преимущество. Он повернул — заканчиваешь поворот.",
            "rule": "Правило: при повороте налево или развороте уступаем встречным, которые едут прямо или направо.",
            "trick": "Как запомнить: поворачиваешь налево — пропускаешь всех встречных, кроме тех, кто тоже поворачивает налево.",
        },
        wrong_title="Если встречный «просто поворачивает»…", right_title="Правильно: уступить встречному",
        rule_title="Поворот налево",
        rule_body="Поворачивая налево или разворачиваясь, водитель уступает встречному транспорту, который едет прямо или направо. ПДД РК, п. 104",
        trick="Налево — пропускаешь встречных, которые едут прямо и направо.",
        crash=(CX - RW / 2 + 40, WEST_Y),
    )
    return with_cta(beats, cta)


# ======================================================================= 3. Налево на зелёный (п. 95)
def scene_light_left(cta=True):
    def world(cr, ph, t, sec):
        background(cr)
        crossroads(cr)
        header(cr)
        traffic_light(cr, CX + RW / 2 + 70, CY + RW / 2 + 40, "green")
        traffic_light(cr, CX - RW / 2 - 70, 450, "green")
        side_label(cr, "зелёный у обоих", 860, 1200, C_OK, 34)
        you = path_point(TURN_L, 0)
        o = (OPP_X, STOP_N, 180)
        glow = None
        if ph == "hook":
            you = (YOU_X, lerp(1500, STOP_S, ease(t)), 0)
            o = (OPP_X, lerp(180, STOP_N, ease(t)), 180)
        elif ph == "q":
            arrow(cr, TURN_L[:4] + [(150, WEST_Y)], C_YOU, progress=ease(t / 0.5), alpha=0.7)
            arrow(cr, [(OPP_X, STOP_N + 100), (OPP_X, 1250)], C_OTHER, progress=ease(t / 0.5), alpha=0.7)
        elif ph == "wrong":
            you = path_point(TURN_L, 0.4 * seg(t, 0, 0.5))
            o = (OPP_X, lerp(STOP_N, CY - 50, seg(t, 0, 0.5)), 180)
        elif ph == "right":
            p = WAIT_L * seg(t, 0, 0.18) if t < 0.62 else lerp(WAIT_L, 1, seg(t, 0.62, 1))
            you = path_point(TURN_L, p)
            o = (OPP_X, lerp(STOP_N, 1700, seg(t, 0.08, 0.6)), 180)
            glow = C_OK if 0.18 < t < 0.62 else None
        car(cr, o[0], o[1], o[2], C_OTHER)
        car(cr, you[0], you[1], you[2], C_YOU, "ТЫ", glow=glow, blink=-sec)

    beats = quiz(
        world,
        hook="У тебя зелёный, ты — налево. Навстречу тоже зелёный.",
        question="Твои действия?",
        opts=["Еду — у меня тоже зелёный", "Уступаю встречному", "Сигналю и еду"], correct=1, wrong=0,
        say={
            "hook": "Регулируемый перекрёсток. У тебя зелёный, ты поворачиваешь налево. Но у встречного тоже зелёный, и он едет прямо.",
            "wrong": "Зелёный не значит «я главный». Если повернуть сразу — столкновение. Это ошибка.",
            "right": "Правильно — выехать на перекрёсток и пропустить встречного. Проехал — заканчиваешь поворот.",
            "rule": "Правило: при повороте налево по разрешающему сигналу светофора уступаем встречным, которые едут прямо или направо.",
            "trick": "Как запомнить: зелёный разрешает ехать, но не делает тебя главным. Налево — сначала встречные.",
        },
        wrong_title="Если «у меня же зелёный»…", right_title="Правильно: пропустить встречного",
        rule_title="Налево на зелёный",
        rule_body="При повороте налево или развороте по разрешающему сигналу светофора водитель уступает встречному транспорту, который едет прямо или направо. ПДД РК, п. 95",
        trick="Зелёный — разрешает. Но налево сначала пропусти встречных.",
        crash=(CX + 10, CY - 70),
    )
    return with_cta(beats, cta)


# ======================================================================= 4. Соседняя полоса встала перед «зеброй» (п. 107)
def scene_adjacent(cta=True):
    ZY = 600
    stop_y = ZY + 50 + 88 + 40
    LX, RX = OPP_X, YOU_X          # левая (ты) и правая полоса, обе — вверх
    ped_from = CX + RW / 2 + 45
    ped_to = CX - RW / 2 - 45

    def world(cr, ph, t, sec):
        background(cr)
        straight_road(cr, zebra_y=ZY)
        lane_arrows_up(cr, (LX, RX), (1000,))
        sign_pedestrian(cr, CX + RW / 2 + 50, ZY + 140, 1.0)
        header(cr)
        you_y = 1150
        px, pa, walking = ped_from, 0.0, False
        glow = None
        if ph == "hook":
            you_y = lerp(1500, 1150, ease(t))
        elif ph == "q":
            px, pa = lerp(ped_from, RX + 10, ease(t)), 0.45
            walking = True
            # «мёртвая зона» за остановившейся машиной
            cr.set_source_rgba(1, 0.3, 0.3, 0.18)
            cr.move_to(LX + 20, 1060)
            cr.line_to(RX + 60, stop_y - 90)
            cr.line_to(W, ZY - 200)
            cr.line_to(W, ZY + 120)
            cr.close_path()
            cr.fill()
            side_label(cr, "пешехода не видно", 760, 1250, (1, 0.6, 0.6), 34)
        elif ph == "wrong":
            you_y = lerp(1150, ZY + 60, seg(t, 0, 0.5))
            px, pa, walking = lerp(RX + 10, LX + 50, seg(t, 0, 0.5)), 1.0, t < 0.5
        elif ph == "right":
            you_y = lerp(1150, stop_y, seg(t, 0, 0.22))
            px, pa, walking = lerp(RX + 10, ped_to, seg(t, 0.12, 0.7)), 1.0, 0.12 < t < 0.7
            if t > 0.75:
                you_y = lerp(stop_y, 300, seg(t, 0.75, 1))
            glow = C_OK if 0.22 < t < 0.75 else None
        elif ph == "rule":
            px, pa = ped_to, 1.0
        # пешеход «прячется» за машиной справа, пока не вышел в твою полосу
        vis = pa if px < RX - 40 or ph in ("rule",) else pa * 0.55
        pedestrian(cr, px, ZY, phase=sec * 1.6 if walking else 0, alpha=vis)
        car(cr, RX, stop_y, 0, (0.55, 0.58, 0.62))
        car(cr, LX, you_y, 0, C_YOU, "ТЫ", glow=glow)

    beats = quiz(
        world,
        hook="Соседняя машина встала перед «зеброй». Твоя полоса свободна. Едешь?",
        question="Можно продолжить движение?",
        opts=["Да, моя полоса свободна", "Только убедившись, что пешеходов нет", "Нет, ждать, пока она тронется"], correct=1, wrong=0,
        say={
            "hook": "Две полосы в одну сторону. Справа машина остановилась перед пешеходным переходом. Твоя полоса свободна. Едешь дальше?",
            "wrong": "Она остановилась не просто так. Из-за неё выходит пешеход — прямо под твою машину. Это ошибка.",
            "right": "Правильно — сбросить скорость и убедиться, что перед ней нет пешеходов. Пешеход есть — пропускаешь.",
            "rule": "Правило: если перед нерегулируемым переходом остановилась машина, водители в соседних полосах едут дальше, только убедившись, что пешеходов нет.",
            "trick": "Как запомнить: сосед остановился перед зеброй — значит, там кто-то есть. Сначала убедись.",
        },
        wrong_title="Если «моя полоса свободна»…", right_title="Правильно: убедиться и пропустить",
        rule_title="Соседняя полоса у перехода",
        rule_body="Если перед нерегулируемым переходом остановилось или замедлилось транспортное средство, водители в соседних полосах продолжают движение, лишь убедившись, что перед ним нет пешеходов. ПДД РК, п. 107",
        trick="Сосед встал перед «зеброй» — значит, там кто-то есть.",
        crash=(LX + 10, ZY + 10),
    )
    return with_cta(beats, cta)


# ======================================================================= 5. Обгон на переходе с пешеходом (п. 81, 106)
def scene_overtake_zebra(cta=True):
    ZY = 600
    stop_y = ZY + 50 + 88 + 40
    lead_y = stop_y
    ped_from, ped_to = CX - RW / 2 - 45, CX + RW / 2 + 45

    def world(cr, ph, t, sec):
        background(cr)
        straight_road(cr, zebra_y=ZY)
        sign_pedestrian(cr, CX - RW / 2 - 50, ZY + 140, 1.0)
        header(cr)
        you = (YOU_X, 1180, 0)
        ly = lead_y
        px, walking = ped_from + 50, False
        glow = None
        if ph == "hook":
            you = (YOU_X, lerp(1550, 1180, ease(t)), 0)
            ly = lerp(1000, lead_y, ease(t))
        elif ph == "q":
            arrow(cr, [(YOU_X, 1080), (OPP_X, 950), (OPP_X, ZY), (YOU_X, ZY - 230)], C_BAD, progress=ease(t / 0.5), alpha=0.75)
            px, walking = lerp(ped_from + 50, OPP_X - 40, ease(t)), True
        elif ph == "wrong":
            pts = [(YOU_X, 1180), (OPP_X, 1000), (OPP_X, ZY + 60)]
            you = path_point(pts, seg(t, 0, 0.5))
            px, walking = lerp(OPP_X - 40, OPP_X, seg(t, 0, 0.5)), t < 0.5
        elif ph == "right":
            you = (YOU_X, lerp(1180, lead_y + 230, seg(t, 0, 0.2)), 0)
            px, walking = lerp(OPP_X - 40, ped_to, seg(t, 0.1, 0.65)), 0.1 < t < 0.65
            if t > 0.7:
                ly = lerp(lead_y, 200, seg(t, 0.7, 1))
                you = (YOU_X, lerp(lead_y + 230, 420, seg(t, 0.72, 1)), 0)
            glow = C_OK if 0.2 < t < 0.7 else None
        elif ph == "rule":
            px = ped_to
        pedestrian(cr, px, ZY, phase=sec * 1.6 if walking else 0, glow=ph == "q")
        car(cr, YOU_X, ly, 0, (0.55, 0.58, 0.62))
        car(cr, you[0], you[1], you[2], C_YOU, "ТЫ", glow=glow)

    beats = quiz(
        world,
        hook="Впереди машина притормозила у «зебры». Объехать её?",
        question="Можно обогнать на переходе?",
        opts=["Можно, если встречная свободна", "Нельзя", "Можно с аварийкой"], correct=1, wrong=0,
        say={
            "hook": "Впереди пешеходный переход, по нему идёт человек. Машина перед тобой притормозила. Можно её обогнать?",
            "wrong": "Выезжаешь на встречную — а там пешеход, которого закрывала машина. Это ошибка.",
            "right": "Правильно — нельзя. Остаёшься за машиной, ждёшь, пока пешеход перейдёт, и едешь дальше.",
            "rule": "Правило: обгон запрещён на пешеходных переходах, когда на них есть пешеходы. А на нерегулируемом переходе пешеходов нужно пропустить.",
            "trick": "Как запомнить: машина впереди тормозит у зебры — ты тоже тормозишь. Никаких объездов.",
        },
        wrong_title="Если обогнать на «зебре»…", right_title="Правильно: обгонять нельзя",
        rule_title="Обгон на пешеходном переходе",
        rule_body="Обгон запрещён на пешеходных переходах при наличии на них пешеходов (п. 81). На нерегулируемом переходе водитель уступает пешеходам (п. 106). ПДД РК",
        trick="Впереди тормозят у «зебры» — тормози и ты. Без объездов.",
        crash=(OPP_X, ZY + 10),
    )
    return with_cta(beats, cta)


# ======================================================================= 6. Обгон за 80 м до ж/д переезда (п. 81)
def scene_rail(cta=True):
    RY = 560
    truck_y = 960

    def world(cr, ph, t, sec):
        background(cr)
        straight_road(cr)
        railway(cr, RY)
        header(cr)
        you = (YOU_X, 1200, 0)
        ty = truck_y
        zone_a = 0.0
        if ph == "hook":
            you = (YOU_X, lerp(1550, 1180, ease(t)), 0)
            ty = lerp(1100, truck_y, ease(t))
        elif ph == "q":
            arrow(cr, [(YOU_X, 1080), (OPP_X, 950), (OPP_X, 760), (YOU_X, 640)], C_BAD, progress=ease(t / 0.5), alpha=0.75)
            zone_a = 1.0
        elif ph == "wrong":
            pts = [(YOU_X, 1180), (OPP_X, 1060), (OPP_X, 900)]
            you = path_point(pts, seg(t, 0, 0.5))
            zone_a = 0.5 + 0.5 * math.sin(sec * 8) if t > 0.5 else 1.0
        elif ph == "right":
            ty = lerp(truck_y, -200, seg(t, 0.15, 1))
            you = (YOU_X, lerp(1180, 150, seg(t, 0.2, 1)), 0)
        elif ph == "rule":
            zone_a = 1.0
        if zone_a:
            cr.set_source_rgba(1, 0.25, 0.25, 0.16 * zone_a)
            cr.rectangle(CX - RW / 2, RY + 60, RW, 1300 - RY - 60)
            cr.fill()
            ruler(cr, CX - RW / 2 - 50, RY + 60, 1300, "100 м — обгон запрещён", alpha=zone_a)
        truck(cr, YOU_X, ty, 0)
        car(cr, you[0], you[1], you[2], C_YOU, "ТЫ")
        if ph in ("hook", "q"):
            side_label(cr, "до переезда 80 м", 820, 1250, C_ACCENT, 34)

    beats = quiz(
        world,
        hook="До ж/д переезда 80 метров. Впереди медленный грузовик.",
        question="Можно начать обгон?",
        opts=["Можно, если поезда не видно", "Нельзя", "Можно, только грузовика"], correct=1, wrong=0,
        say={
            "hook": "До железнодорожного переезда восемьдесят метров. Впереди медленно едет грузовик. Можно начать обгон?",
            "wrong": "Восемьдесят метров — это уже зона запрета. Выезд на обгон здесь — нарушение. Это ошибка.",
            "right": "Правильно — нельзя. Едешь за грузовиком, проезжаешь переезд, и только потом думаешь об обгоне.",
            "rule": "Правило: обгон запрещён на железнодорожных переездах и ближе чем за сто метров перед ними.",
            "trick": "Как запомнить: видишь знак переезда — забудь про обгон. Сто метров до рельсов — только за другими.",
        },
        wrong_title="Если обгонять перед переездом…", right_title="Правильно: обгон запрещён",
        rule_title="Обгон перед ж/д переездом",
        rule_body="Обгон запрещён на железнодорожных переездах и ближе чем за 100 метров перед ними. ПДД РК, п. 81",
        trick="Переезд ближе 100 м — никаких обгонов.",
        crash=None, wrong_sfx="bad",
    )
    return with_cta(beats, cta)


# ======================================================================= 7. Стрелка направо при красном (п. 96)
def scene_arrow(cta=True):
    turn_r = [(YOU_X, STOP_S), (YOU_X, CY + RW / 2 - 10), (YOU_X + 50, EAST_Y + 10), (CX + RW / 2, EAST_Y), (1300, EAST_Y)]
    WAIT = 0.12

    def world(cr, ph, t, sec):
        background(cr)
        crossroads(cr)
        header(cr)
        traffic_light(cr, CX + RW / 2 + 60, CY + RW / 2 + 40, "red", arrow=True)
        traffic_light(cr, CX - RW / 2 - 90, CY + RW / 2 + 40, "green")
        you = path_point(turn_r, 0)
        ox = STOP_W
        glow = None
        if ph == "hook":
            you = (YOU_X, lerp(1500, STOP_S, ease(t)), 0)
            ox = lerp(-200, STOP_W, ease(t))
        elif ph == "q":
            arrow(cr, turn_r[:4] + [(1000, EAST_Y)], C_YOU, progress=ease(t / 0.5), alpha=0.7)
            arrow(cr, [(STOP_W + 100, EAST_Y), (1000, EAST_Y + 4)], C_OTHER, progress=ease(t / 0.5), alpha=0.7)
        elif ph == "wrong":
            you = path_point(turn_r, 0.5 * seg(t, 0, 0.5))
            ox = lerp(STOP_W, CX + RW / 2 - 150, seg(t, 0, 0.5))
        elif ph == "right":
            p = WAIT * seg(t, 0, 0.15) if t < 0.6 else lerp(WAIT, 1, seg(t, 0.6, 1))
            you = path_point(turn_r, p)
            ox = lerp(STOP_W, 1500, seg(t, 0.05, 0.55))
            glow = C_OK if 0.15 < t < 0.6 else None
        car(cr, ox, EAST_Y, 90, C_OTHER)
        car(cr, you[0], you[1], you[2], C_YOU, "ТЫ", glow=glow, blink=sec)

    beats = quiz(
        world,
        hook="Красный, но горит зелёная стрелка направо. Слева машина на зелёный.",
        question="Как поворачиваешь по стрелке?",
        opts=["Еду — стрелка даёт приоритет", "Уступаю машинам с других сторон", "Стою до зелёного основного"], correct=1, wrong=0,
        say={
            "hook": "У тебя красный, но горит зелёная стрелка направо. А слева на свой зелёный едет машина. Что делаешь?",
            "wrong": "Стрелка разрешает ехать, но не даёт приоритета. Если повернуть, не пропустив, — столкновение. Это ошибка.",
            "right": "Правильно — поворачивать можно, но сначала уступи машине слева. Она проехала — поворачиваешь.",
            "rule": "Правило: если едешь по стрелке дополнительной секции, включённой вместе с красным или жёлтым, уступи транспорту с других направлений.",
            "trick": "Как запомнить: стрелка при красном — это «можно, но осторожно». Ты не главный.",
        },
        wrong_title="Если стрелка = «я главный»…", right_title="Правильно: уступить и повернуть",
        rule_title="Стрелка дополнительной секции",
        rule_body="Водитель, который едет по стрелке, включённой одновременно с жёлтым или красным сигналом, уступает дорогу транспорту с других направлений. ПДД РК, п. 96",
        trick="Стрелка при красном — «можно, но ты не главный».",
        crash=(CX + RW / 2 - 40, EAST_Y),
    )
    return with_cta(beats, cta)


# ======================================================================= 8. Поворот направо и пешеходы (п. 91)
def scene_right_ped(cta=True):
    ZX = CX + RW / 2 + 130
    turn_r = [(YOU_X, STOP_S), (YOU_X, CY + RW / 2 - 10), (YOU_X + 50, EAST_Y + 10), (CX + RW / 2, EAST_Y), (1300, EAST_Y)]
    # точка ожидания: перед «зеброй» на повёрнутой дороге
    wait_p = 0.36
    ped_from, ped_to = CY + RW / 2 + 45, CY - RW / 2 - 45

    def world(cr, ph, t, sec):
        background(cr)
        crossroads(cr)
        zebra_h(cr, ZX, CY)
        header(cr)
        traffic_light(cr, CX + RW / 2 + 260, CY + RW / 2 + 60, "green")
        you = path_point(turn_r, 0)
        py, walking = ped_from - 40, False
        glow = None
        if ph == "hook":
            you = (YOU_X, lerp(1500, STOP_S, ease(t)), 0)
        elif ph == "q":
            arrow(cr, turn_r[:4] + [(1040, EAST_Y)], C_YOU, progress=ease(t / 0.5), alpha=0.7)
            py, walking = lerp(ped_from - 40, EAST_Y + 90, ease(t)), True
        elif ph == "wrong":
            you = path_point(turn_r, 0.55 * seg(t, 0, 0.5))
            py, walking = lerp(EAST_Y + 90, EAST_Y + 20, seg(t, 0, 0.5)), t < 0.5
        elif ph == "right":
            p = wait_p * seg(t, 0, 0.25) if t < 0.72 else lerp(wait_p, 1, seg(t, 0.72, 1))
            you = path_point(turn_r, p)
            py, walking = lerp(EAST_Y + 90, ped_to, seg(t, 0.1, 0.68)), 0.1 < t < 0.68
            glow = C_OK if 0.25 < t < 0.72 else None
        elif ph == "rule":
            py = ped_to
        pedestrian(cr, ZX, py, phase=sec * 1.6 if walking else 0, glow=ph == "q")
        car(cr, you[0], you[1], you[2], C_YOU, "ТЫ", glow=glow, blink=sec)

    beats = quiz(
        world,
        hook="Поворачиваешь направо на зелёный. На «зебре» — пешеход.",
        question="Твои действия?",
        opts=["Поворачиваю — у меня зелёный", "Уступаю пешеходам", "Объезжаю их сзади"], correct=1, wrong=0,
        say={
            "hook": "Ты поворачиваешь направо на зелёный. А по переходу на той дороге, куда ты поворачиваешь, идёт пешеход.",
            "wrong": "У пешехода в этот момент тоже зелёный. Если поворачивать, не пропустив, — наезд. Это ошибка.",
            "right": "Правильно — повернуть и остановиться перед переходом. Пропускаешь пешехода и только потом едешь.",
            "rule": "Правило: при повороте направо или налево уступаем пешеходам, которые переходят дорогу, на которую мы поворачиваем.",
            "trick": "Как запомнить: поворачиваешь — смотри на «зебру» за углом. Там люди идут на свой зелёный.",
        },
        wrong_title="Если «у меня же зелёный»…", right_title="Правильно: уступить пешеходу",
        rule_title="Поворот и пешеходы",
        rule_body="При повороте направо или налево водитель уступает дорогу пешеходам, которые переходят проезжую часть дороги, на которую он поворачивает. ПДД РК, п. 91",
        trick="Повернул — смотри на «зебру» за углом.",
        crash=(ZX - 20, EAST_Y - 10), wrong_sfx="bad",
    )
    return with_cta(beats, cta)


# ======================================================================= 9. Оба налево — разъезд правыми бортами (п. 95-1)
def scene_left_left(cta=True):
    you_ok = [(YOU_X, STOP_S), (YOU_X, 1025), (362, 710), (CX - RW / 2, WEST_Y), (-220, WEST_Y)]
    opp_ok = [(OPP_X, STOP_N), (OPP_X, 535), (718, 850), (CX + RW / 2, EAST_Y), (1300, EAST_Y)]
    you_bad = [(YOU_X, STOP_S), (YOU_X, 950)]
    opp_bad = [(OPP_X, STOP_N), (OPP_X, EAST_Y), (560, EAST_Y)]

    def world(cr, ph, t, sec):
        background(cr)
        crossroads(cr)
        header(cr)
        you = path_point(you_ok, 0)
        opp = path_point(opp_ok, 0)
        glow = None
        if ph == "hook":
            you = (YOU_X, lerp(1500, STOP_S, ease(t)), 0)
            opp = (OPP_X, lerp(180, STOP_N, ease(t)), 180)
        elif ph == "q":
            arrow(cr, you_ok[:4] + [(150, WEST_Y)], C_YOU, progress=ease(t / 0.5), alpha=0.7)
            arrow(cr, opp_ok[:4] + [(930, EAST_Y)], C_OTHER, progress=ease(t / 0.5), alpha=0.7)
        elif ph == "wrong":
            arrow(cr, [(YOU_X, 950), (YOU_X, 650), (360, 650)], C_BAD, alpha=0.5)
            you = path_point(you_bad, seg(t, 0, 0.5))
            opp = path_point(opp_bad, seg(t, 0, 0.5))
        elif ph == "right":
            k = seg(t, 0.05, 0.95)
            you = path_point(you_ok, k)
            opp = path_point(opp_ok, k)
            if 0.3 < t < 0.7:
                side_label(cr, "правыми бортами", CX, 1250, C_OK, 36)
            glow = C_OK
        car(cr, opp[0], opp[1], opp[2], C_OTHER, blink=-sec)
        car(cr, you[0], you[1], you[2], C_YOU, "ТЫ", glow=glow, blink=-sec)

    beats = quiz(
        world,
        hook="Ты налево. Встречный тоже налево. Как разъезжаетесь?",
        question="Как разъезжаетесь?",
        opts=["Левыми бортами — объезжая", "Правыми бортами", "Кто первый въехал"], correct=1, wrong=0,
        say={
            "hook": "Ты поворачиваешь налево, и встречный тоже поворачивает налево. Как вы разъезжаетесь?",
            "wrong": "Если объезжать друг друга по большому кругу, ваши траектории пересекаются. Можно столкнуться. Это ошибка.",
            "right": "Правильно — правыми бортами. Каждый поворачивает перед другим, по короткой траектории, и вы не мешаете друг другу.",
            "rule": "Правило: при повороте налево на перекрёстке встречные машины разъезжаются правыми сторонами, кроме перекрёстков с особой геометрией.",
            "trick": "Как запомнить: оба налево — поворачиваете перед друг другом, правым боком к правому боку.",
        },
        wrong_title="Если объезжать по кругу…", right_title="Правильно: правыми бортами",
        rule_title="Встречный левый поворот",
        rule_body="При повороте налево на перекрёстках встречные транспортные средства разъезжаются правыми сторонами (бортами), за исключением перекрёстков с особыми геометрическими параметрами. ПДД РК, п. 95-1",
        trick="Оба налево — правым боком к правому боку.",
        crash=(605, EAST_Y - 10),
    )
    return with_cta(beats, cta)


# ======================================================================= 10. Разворот на перекрёстке (п. 104)
def scene_uturn(cta=True):
    u = [(YOU_X, STOP_S), (YOU_X, CY - 20), (YOU_X - 25, CY - 75), (CX, CY - 95), (OPP_X + 25, CY - 75), (OPP_X, CY - 20), (OPP_X, 1700)]
    def frac(i):
        L = [math.dist(u[k], u[k + 1]) for k in range(len(u) - 1)]
        return sum(L[:i]) / sum(L)
    WAIT = frac(1)
    WRONG = frac(5) + 0.02

    def world(cr, ph, t, sec):
        background(cr)
        crossroads(cr)
        header(cr)
        you = path_point(u, 0)
        oy = STOP_N
        glow = None
        if ph == "hook":
            you = (YOU_X, lerp(1500, STOP_S, ease(t)), 0)
            oy = lerp(180, STOP_N, ease(t))
        elif ph == "q":
            arrow(cr, u[:6] + [(OPP_X, 1200)], C_YOU, progress=ease(t / 0.5), alpha=0.7)
            arrow(cr, [(OPP_X - 40, STOP_N + 100), (OPP_X - 40, 1250)], C_OTHER, progress=ease(t / 0.5), alpha=0.6)
        elif ph == "wrong":
            you = path_point(u, WRONG * seg(t, 0, 0.5))
            oy = lerp(STOP_N, CY - 250, seg(t, 0, 0.5))
        elif ph == "right":
            p = WAIT * seg(t, 0, 0.18) if t < 0.62 else lerp(WAIT, 1, seg(t, 0.62, 1))
            you = path_point(u, p)
            oy = lerp(STOP_N, 1700, seg(t, 0.08, 0.6))
            glow = C_OK if 0.18 < t < 0.62 else None
        car(cr, OPP_X, oy, 180, C_OTHER)
        car(cr, you[0], you[1], you[2], C_YOU, "ТЫ", glow=glow, blink=-sec)

    beats = quiz(
        world,
        hook="Разворачиваешься на перекрёстке. Навстречу машина — прямо.",
        question="Кто проезжает первым?",
        opts=["Я — я уже в центре перекрёстка", "Встречная машина", "Кто быстрее"], correct=1, wrong=0,
        say={
            "hook": "Ты разворачиваешься на перекрёстке. Навстречу прямо едет машина. Кто проезжает первым?",
            "wrong": "Разворачиваешься прямо в её полосу. Если не пропустить — столкновение. Это ошибка.",
            "right": "Правильно — выехать на перекрёсток, подождать и пропустить встречную. Проехала — заканчиваешь разворот.",
            "rule": "Правило: при повороте налево или развороте уступаем встречным, которые едут прямо или направо.",
            "trick": "Как запомнить: разворот — это тот же поворот налево, только длиннее. Сначала встречные.",
        },
        wrong_title="Если разворачиваться сразу…", right_title="Правильно: пропустить встречную",
        rule_title="Разворот на перекрёстке",
        rule_body="При повороте налево или развороте водитель уступает дорогу встречному транспорту, который едет прямо или направо. ПДД РК, п. 104",
        trick="Разворот = поворот налево. Сначала встречные.",
        crash=(OPP_X, CY - 150),
    )
    return with_cta(beats, cta)


SCENES2 = {
    "tram": scene_tram, "left_right": scene_left_right, "light_left": scene_light_left,
    "adjacent": scene_adjacent, "overtake_zebra": scene_overtake_zebra, "rail": scene_rail,
    "arrow": scene_arrow, "right_ped": scene_right_ped, "left_left": scene_left_left, "uturn": scene_uturn,
}
