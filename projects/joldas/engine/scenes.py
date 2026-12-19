"""Сценарии видео-разборов ПДД РК. Каждый сценарий = список Beat.
Тексты правил сверены с ПДД РК (см. docs/research/pdd_rules.md); номера пунктов — в RULES.
"""
import math
from gfx import *  # noqa
from timeline import Beat

# Номера пунктов ПДД РК (приказ МВД РК № 534 от 30.06.2023, ред. 2026) — сверено по тексту на prg.kz
RULES = {
    "right": "ПДД РК, п. 103",
    "ped": "ПДД РК, п. 106",
    "left": "ПДД РК, п. 104",
}

YOU_X = CX + LANE          # 630 — правая полоса вверх
OPP_X = CX - LANE          # 450 — встречная полоса вниз
WEST_Y = CY - LANE         # 690 — полоса на запад (верхняя половина)
EAST_Y = CY + LANE         # 870 — полоса на восток


def fade_in(t, k=0.15):
    return min(1, t / k) if k else 1


def top_question(cr, s, alpha=1.0, y=300, size=66, color=C_WHITE):
    lines = wrap(cr, s, size, 940)
    hh = len(lines) * size * 1.2 + 50
    rrect(cr, 50, y - 10, 980, hh, 28)
    cr.set_source_rgba(0, 0, 0, 0.55 * alpha)
    cr.fill()
    for i, ln in enumerate(lines):
        text(cr, ln, W / 2, y + 30 + size * 0.85 + i * size * 1.2 - 14, size, color, alpha=alpha)


def subs_for(beat, sec):
    """Субтитр-кусок по времени внутри бита: режем по знакам препинания, куски до ~8 слов,
    время каждого куска пропорционально числу символов."""
    import re
    s = beat.sub or ""
    if not s.strip():
        return ""
    parts = [p.strip() for p in re.split(r"(?<=[.,!?—:])\s+", s) if p.strip()]
    chunks = []
    for p in parts:
        w = p.split()
        while len(w) > 9:
            chunks.append(" ".join(w[:7]))
            w = w[7:]
        if chunks and not chunks[-1].endswith((".", "!", "?")) and len(chunks[-1].split()) + len(w) <= 6:
            chunks[-1] = chunks[-1] + " " + " ".join(w)
        else:
            chunks.append(" ".join(w))
    span = max(0.1, beat.audio_dur or beat.dur)
    total = sum(len(c) for c in chunks)
    acc = 0.0
    for c in chunks:
        acc += len(c) / total * span
        if sec < acc:
            return c
    return chunks[-1]


def cta_beat(product_line="Разбор каждой ошибки — в «Жолдас»", extra="Подписка 1000 ₸ / месяц · ссылка в профиле"):
    def draw(cr, t, sec, b):
        background(cr)
        header(cr)
        a = fade_in(t, 0.2)
        cr.save()
        cr.translate(W / 2, 760)
        s = 0.9 + 0.1 * ease_out(t * 3)
        cr.scale(s, s)
        # «руль»-логотип крупно
        cr.set_source_rgba(*C_ACCENT, a)
        cr.set_line_width(26)
        cr.new_path()
        cr.arc(0, 0, 150, 0, 2 * math.pi)
        cr.stroke()
        cr.arc(0, 0, 36, 0, 2 * math.pi)
        cr.fill()
        for ang in (90, 210, 330):
            cr.move_to(0, 0)
            cr.line_to(150 * math.cos(math.radians(ang)), 150 * math.sin(math.radians(ang)))
            cr.stroke()
        cr.restore()
        text(cr, "Жолдас", W / 2, 1060, 110, C_WHITE, alpha=a)
        text_block(cr, product_line, W / 2, 1160, 50, 900, (0.85, 0.9, 1), weight="normal", alpha=a)
        rrect(cr, 120, 1330, 840, 120, 60)
        cr.set_source_rgba(*C_ACCENT, a)
        cr.fill()
        text(cr, "Попробовать бесплатно", W / 2, 1408, 50, (0.05, 0.05, 0.05), alpha=a)
        text(cr, extra, W / 2, 1530, 38, (0.7, 0.75, 0.85), weight="normal", alpha=a)
    return Beat(draw, say="Разбирай каждую свою ошибку вместе с «Жолдас». Первые вопросы — бесплатно, ссылка в профиле.",
                sub="", min_dur=4.0)


# ---------------------------------------------------------------- 1. Помеха справа
def scene_right(with_cta=True):
    you_in = [(YOU_X, 1500), (YOU_X, CY + RW / 2 + 110)]
    red_in = [(1250, WEST_Y), (CX + RW / 2 + 110, WEST_Y)]
    you_stop = you_in[-1]
    red_stop = red_in[-1]

    def base(cr, sec, b, you=None, red=None, you_glow=None, red_glow=None, arrows=0.0):
        background(cr)
        crossroads(cr)
        header(cr)
        if arrows > 0:
            arrow(cr, [(YOU_X, you_stop[1] - 100), (YOU_X, 420)], C_YOU, progress=arrows, alpha=0.75)
            arrow(cr, [(red_stop[0] - 100, WEST_Y), (60, WEST_Y)], C_OTHER, progress=arrows, alpha=0.75)
        ry = red or (red_stop[0], red_stop[1], 270)
        yy = you or (you_stop[0], you_stop[1], 0)
        car(cr, ry[0], ry[1], ry[2], C_OTHER, glow=red_glow)
        car(cr, yy[0], yy[1], yy[2], C_YOU, "ТЫ", glow=you_glow)

    def b_hook(cr, t, sec, b):
        p = ease(t / 0.8)
        x, y, _ = path_point(you_in, p)
        rx, ry_, _ = path_point(red_in, p)
        base(cr, sec, b, you=(x, y, 0), red=(rx, ry_, 270))
        top_question(cr, "Перекрёсток без знаков. Кто едет первым?", alpha=fade_in(t, 0.1))
        subtitle(cr, subs_for(b, sec))

    def b_setup(cr, t, sec, b):
        base(cr, sec, b, arrows=ease(t / 0.6), you_glow=C_YOU)
        top_question(cr, "Ты — прямо. Справа — красная, тоже прямо.", size=56)
        subtitle(cr, subs_for(b, sec))

    def b_question(cr, t, sec, b):
        base(cr, sec, b, arrows=1.0)
        top_question(cr, "Кто проезжает первым?", color=C_ACCENT)
        option_buttons(cr, ["Я — я же еду прямо", "Красная машина", "Кто первый подъехал"], alpha=fade_in(t, 0.1))
        # таймер «пауза»
        cr.set_source_rgba(*C_ACCENT, 0.9)
        cr.set_line_width(10)
        cr.new_path()
        cr.arc(940, 330, 40, -math.pi / 2, -math.pi / 2 + 2 * math.pi * (1 - t))
        cr.stroke()

    def b_wrong(cr, t, sec, b):
        k = ease(min(1, t / 0.45))
        yy = (YOU_X, lerp(you_stop[1], CY + 40, k), 0)
        rx = (lerp(red_stop[0], YOU_X + 95, k), WEST_Y, 270 - 18 * ease(max(0, (t - 0.45) / 0.1)))
        base(cr, sec, b, you=yy, red=rx)
        if t > 0.45:
            crash_burst(cr, YOU_X + 30, WEST_Y + 60, min(1, (t - 0.45) / 0.25))
            big_mark(cr, False, W / 2, 1060, s=ease_out((t - 0.45) / 0.2))
        top_question(cr, "Если поехать первым…", color=C_BAD)
        option_buttons(cr, ["Я — я же еду прямо"], chosen=0, correct=-1)
        subtitle(cr, subs_for(b, sec), y=1520, size=46)

    def b_right(cr, t, sec, b):
        # красная проезжает, «ты» ждёшь, затем едешь
        k1 = ease(min(1, t / 0.5))
        rx = (lerp(red_stop[0], -150, k1), WEST_Y, 270)
        k2 = ease(max(0, (t - 0.55) / 0.4))
        yy = (YOU_X, lerp(you_stop[1], 380, k2), 0)
        base(cr, sec, b, you=yy, red=rx, you_glow=C_OK if t < 0.55 else None)
        top_question(cr, "Правильно: уступить тому, кто справа", color=C_OK, size=56)
        option_buttons(cr, ["Красная машина"], correct=0)
        if t > 0.1:
            big_mark(cr, True, 900, 1100, s=0.7 * ease_out((t - 0.1) / 0.15))
        subtitle(cr, subs_for(b, sec), y=1520, size=46)

    def b_rule(cr, t, sec, b):
        base(cr, sec, b)
        card(cr, "Правило «помеха справа»",
             "На перекрёстке равнозначных дорог водитель уступает дорогу транспорту, "
             f"который приближается справа. {RULES['right']}", alpha=fade_in(t, 0.12), y=360)
        subtitle(cr, subs_for(b, sec))

    def b_trick(cr, t, sec, b):
        background(cr)
        header(cr)
        a = fade_in(t, 0.12)
        text(cr, "Как запомнить", W / 2, 420, 60, C_ACCENT, alpha=a)
        # правая рука
        cr.save()
        cr.translate(W / 2, 800)
        cr.set_source_rgba(1, 0.85, 0.7, a)
        rrect(cr, -110, -60, 220, 240, 60)
        cr.fill()
        for i, (dx, hgt) in enumerate([(-85, 150), (-30, 190), (25, 180), (78, 140)]):
            rrect(cr, dx - 24, -60 - hgt, 48, hgt + 20, 24)
            cr.fill()
        rrect(cr, 100, 10, 140, 54, 27)  # большой палец вправо
        cr.fill()
        cr.restore()
        arrow(cr, [(700, 830), (960, 830)], C_OK, progress=ease(t / 0.4))
        text_block(cr, "Справа кто-то есть — ждёшь. Справа пусто — едешь.", W / 2, 1180, 58, 900, C_WHITE, alpha=a)
        subtitle(cr, subs_for(b, sec), y=1420)

    beats = [
        Beat(b_hook, say="Перекрёсток без знаков и светофора. Кто проезжает первым?", min_dur=3.0),
        Beat(b_setup, say="Ты едешь прямо. Справа подъезжает красная машина — тоже прямо."),
        Beat(b_question, say="Подумай и выбери ответ.", sub="", min_dur=3.5),
        Beat(b_wrong, say="Если поехать первым, получится вот так. Это ошибка.", sfx=("crash", 1.3), min_dur=3.2),
        Beat(b_right, say="Правильно — уступить. Красная машина приближается справа, у неё преимущество. Пропускаешь — и только потом едешь.",
             sfx=("ok", 0.4), min_dur=5.0),
        Beat(b_rule, say="Правило помехи справа: на перекрёстке равнозначных дорог уступаем тому, кто приближается справа."),
        Beat(b_trick, say="Как запомнить: справа кто-то есть — ждёшь. Справа пусто — едешь."),
    ]
    if with_cta:
        beats.append(cta_beat())
    return beats


# ---------------------------------------------------------------- 2. Пешеходный переход
def scene_ped(with_cta=True):
    ZY = 640                       # центр «зебры»
    stop_y = ZY + 50 + 88 + 40     # машина останавливается перед переходом
    ped_from, ped_to = (CX - RW / 2 - 45, ZY), (CX + RW / 2 + 45, ZY)

    def base(cr, sec, b, you_y, ped_x, ped_glow=False, you_glow=None, walking=True):
        background(cr)
        straight_road(cr, zebra_y=ZY)
        sign_pedestrian(cr, CX - RW / 2 - 50, ZY + 130, 1.0)
        sign_pedestrian(cr, CX + RW / 2 + 50, ZY - 60, 1.0)
        header(cr)
        car(cr, OPP_X, 520, 180, (0.55, 0.58, 0.62))  # стоящая встречная (для контекста)
        pedestrian(cr, ped_x, ZY, phase=sec * 1.6 if walking else 0, glow=ped_glow)
        car(cr, YOU_X, you_y, 0, C_YOU, "ТЫ", glow=you_glow)

    def b_hook(cr, t, sec, b):
        y = lerp(1500, stop_y + 220, ease(t))
        base(cr, sec, b, y, ped_from[0] + 60, walking=False)
        top_question(cr, "Пешеход уже шагнул на «зебру». Успеешь проехать?", size=58)
        subtitle(cr, subs_for(b, sec))

    def b_question(cr, t, sec, b):
        x = lerp(ped_from[0], ped_from[0] + 60, ease(t))
        base(cr, sec, b, stop_y + 220, x, ped_glow=True)
        top_question(cr, "Что делаешь?", color=C_ACCENT)
        option_buttons(cr, ["Проеду — он ещё на встречной", "Остановлюсь и пропущу", "Посигналю, чтобы он ждал"], alpha=fade_in(t, 0.1))

    def b_wrong(cr, t, sec, b):
        k = ease(min(1, t / 0.5))
        y = lerp(stop_y + 220, ZY + 40, k)
        px = ped_from[0] + 60 + 90 * ease(min(1, t / 0.5))
        base(cr, sec, b, y, px, walking=t < 0.5)
        if t > 0.5:
            crash_burst(cr, YOU_X - 60, ZY, min(1, (t - 0.5) / 0.3))
            big_mark(cr, False, W / 2, 1060, s=ease_out((t - 0.5) / 0.2))
        top_question(cr, "Пешеход уже на переходе", color=C_BAD, size=58)
        option_buttons(cr, ["Проеду — он ещё на встречной"], chosen=0, correct=-1)
        subtitle(cr, subs_for(b, sec), y=1520, size=46)

    def b_right(cr, t, sec, b):
        y = lerp(stop_y + 220, stop_y, ease(min(1, t / 0.25)))
        k = ease(max(0, min(1, (t - 0.15) / 0.6)))
        px = lerp(ped_from[0] + 60, ped_to[0], k)
        if t > 0.8:
            y = lerp(stop_y, 300, ease((t - 0.8) / 0.2))
        base(cr, sec, b, y, px, you_glow=C_OK if 0.25 < t < 0.8 else None, walking=0.15 < t < 0.75)
        top_question(cr, "Правильно: остановиться и пропустить", color=C_OK, size=56)
        option_buttons(cr, ["Остановлюсь и пропущу"], correct=0)
        if t > 0.1:
            big_mark(cr, True, 900, 1100, s=0.7 * ease_out((t - 0.1) / 0.15))
        subtitle(cr, subs_for(b, sec), y=1520, size=46)

    def b_rule(cr, t, sec, b):
        base(cr, sec, b, stop_y, ped_to[0], walking=False)
        card(cr, "Нерегулируемый переход",
             "Водитель обязан уступить дорогу пешеходам, которые переходят проезжую часть "
             f"по нерегулируемому пешеходному переходу. {RULES['ped']}", alpha=fade_in(t, 0.12), y=360)
        subtitle(cr, subs_for(b, sec))

    beats = [
        Beat(b_hook, say="Нерегулируемый пешеходный переход. Пешеход уже шагнул на зебру. Твои действия?", min_dur=3.0),
        Beat(b_question, say="Выбери ответ.", sub="", min_dur=3.5),
        Beat(b_wrong, say="Если ехать дальше — пешеход оказывается прямо перед машиной. Это опасно, и это штраф.", sfx=("bad", 1.5), min_dur=3.4),
        Beat(b_right, say="Правильно — остановиться перед переходом и пропустить пешехода. Он прошёл — можно ехать.",
             sfx=("ok", 0.4), min_dur=5.5),
        Beat(b_rule, say="Запомни: на нерегулируемом переходе уступаем пешеходам, которые переходят дорогу. Даже если они пока на встречной половине."),
    ]
    if with_cta:
        beats.append(cta_beat())
    return beats


# ---------------------------------------------------------------- 3. Поворот налево
def scene_left(with_cta=True):
    you_stop = (YOU_X, CY + RW / 2 + 110)
    # траектория поворота налево: заезд в центр перекрёстка, затем на запад по полосе WEST? (движение на запад — верхняя половина)
    turn_path = [(YOU_X, CY + RW / 2 + 110), (YOU_X, CY + 40), (CX + 10, WEST_Y + 10), (CX - RW / 2, WEST_Y), (-200, WEST_Y)]
    wait_t = 0.22  # доля пути до точки ожидания в центре
    opp_path = [(OPP_X, 150), (OPP_X, 1600)]   # встречная прямо (на юг)

    def base(cr, sec, b, you=None, opp=None, arrows=0.0, you_glow=None, blink=None):
        background(cr)
        crossroads(cr)
        header(cr)
        if arrows > 0:
            arrow(cr, turn_path[:4] + [(140, WEST_Y)], C_YOU, progress=arrows, alpha=0.7)
            arrow(cr, [(OPP_X, 380), (OPP_X, 1250)], C_OTHER, progress=arrows, alpha=0.7)
        o = opp or (OPP_X, 360, 180)
        car(cr, o[0], o[1], o[2], C_OTHER)
        y = you or (you_stop[0], you_stop[1], 0)
        car(cr, y[0], y[1], y[2], C_YOU, "ТЫ", glow=you_glow, blink=blink)

    def b_hook(cr, t, sec, b):
        y = (YOU_X, lerp(1500, you_stop[1], ease(t)), 0)
        o = (OPP_X, lerp(150, 360, ease(t)), 180)
        base(cr, sec, b, you=y, opp=o, blink=-sec)
        top_question(cr, "Ты поворачиваешь налево. Навстречу — прямо. Кто первый?", size=56)
        subtitle(cr, subs_for(b, sec))

    def b_question(cr, t, sec, b):
        base(cr, sec, b, arrows=ease(t / 0.5), blink=-sec)
        top_question(cr, "Кто проезжает первым?", color=C_ACCENT)
        option_buttons(cr, ["Я — я уже на перекрёстке", "Встречная машина", "Одновременно"], alpha=fade_in(t, 0.1))

    def b_wrong(cr, t, sec, b):
        k = ease(min(1, t / 0.5))
        x, y, a = path_point(turn_path, lerp(0, 0.4, k))
        o = (OPP_X, lerp(360, CY - 30, k), 180)
        base(cr, sec, b, you=(x, y, a), opp=o)
        if t > 0.5:
            crash_burst(cr, CX - 20, CY - 40, min(1, (t - 0.5) / 0.3))
            big_mark(cr, False, W / 2, 1060, s=ease_out((t - 0.5) / 0.2))
        top_question(cr, "Если поворачивать сразу…", color=C_BAD)
        option_buttons(cr, ["Я — я уже на перекрёстке"], chosen=0, correct=-1)
        subtitle(cr, subs_for(b, sec), y=1520, size=46)

    def b_right(cr, t, sec, b):
        # выезжаешь в центр и ждёшь; встречная проезжает; затем поворачиваешь
        if t < 0.2:
            p = lerp(0, wait_t, ease(t / 0.2))
        elif t < 0.6:
            p = wait_t
        else:
            p = lerp(wait_t, 1, ease((t - 0.6) / 0.4))
        x, y, a = path_point(turn_path, p)
        o = (OPP_X, lerp(360, 1650, ease(min(1, max(0, (t - 0.1) / 0.5)))), 180)
        base(cr, sec, b, you=(x, y, a), opp=o, you_glow=C_OK if 0.2 < t < 0.6 else None, blink=-sec if t < 0.8 else None)
        top_question(cr, "Правильно: пропустить встречную", color=C_OK, size=58)
        option_buttons(cr, ["Встречная машина"], correct=0)
        if t > 0.1:
            big_mark(cr, True, 900, 1100, s=0.7 * ease_out((t - 0.1) / 0.15))
        subtitle(cr, subs_for(b, sec), y=1520, size=46)

    def b_rule(cr, t, sec, b):
        base(cr, sec, b)
        card(cr, "Поворот налево",
             "Поворачивая налево или разворачиваясь, водитель уступает дорогу встречному транспорту, "
             f"который едет прямо или направо. {RULES['left']}", alpha=fade_in(t, 0.12), y=360)
        subtitle(cr, subs_for(b, sec))

    beats = [
        Beat(b_hook, say="Ты поворачиваешь налево. Навстречу едет машина — прямо. Кто первый?", min_dur=3.0),
        Beat(b_question, say="Выбери ответ.", sub="", min_dur=3.5),
        Beat(b_wrong, say="Если поворачивать, не пропустив встречную, — столкновение. Это ошибка.", sfx=("crash", 1.4), min_dur=3.4),
        Beat(b_right, say="Правильно — выехать на перекрёсток, остановиться и пропустить встречную. Она проехала — заканчиваешь поворот.",
             sfx=("ok", 0.4), min_dur=6.0),
        Beat(b_rule, say="Запомни: при повороте налево уступаем встречным, которые едут прямо или направо."),
    ]
    if with_cta:
        beats.append(cta_beat())
    return beats


SCENES = {"right": scene_right, "ped": scene_ped, "left": scene_left}
