"""Рекламные Reels «Жолдас». python3 ads.py <ad1|ad2|all>
Структура: хук (0–2 с) → проблема → решение (демо в телефоне) → доказательство/оффер → призыв.
Только проверенные факты: экзамен 40 вопросов / 40 минут / нужно ≥32 правильных (Правила приёма экзаменов, приказ МВД № 862).
"""
import math
import os
import sys
from gfx import *  # noqa
from timeline import Beat, render
from scenes import scene_left, subs_for, top_question, fade_in, YOU_X, OPP_X, WEST_Y

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "media", "video")


def kinetic(cr, lines, t, y0=700, size=110, gap=1.15, colors=None, stagger=0.12):
    """Крупный текст, строки появляются по очереди с подпрыгиванием."""
    for i, ln in enumerate(lines):
        k = ease_out((t - i * stagger) / 0.18)
        if k <= 0:
            continue
        cr.save()
        yy = y0 + i * size * gap + (1 - k) * 60
        col = colors[i] if colors else C_WHITE
        text(cr, ln, W / 2, yy, size, col, alpha=min(1, k))
        cr.restore()


def phone(cr, x, y, w=620, h=1150, alpha=1.0):
    """Корпус телефона, возвращает внутренний прямоугольник экрана."""
    rrect(cr, x - 14, y - 14, w + 28, h + 28, 80)
    cr.set_source_rgba(0.02, 0.02, 0.03, alpha)
    cr.fill()
    rrect(cr, x, y, w, h, 66)
    cr.set_source_rgba(0.93, 0.94, 0.96, alpha)
    cr.fill()
    # шапка чата
    cr.save()
    rrect(cr, x, y, w, h, 66)
    cr.clip()
    cr.set_source_rgba(0.10, 0.14, 0.22, alpha)
    cr.rectangle(x, y, w, 150)
    cr.fill()
    cr.set_source_rgba(*C_ACCENT, alpha)
    cr.new_path()
    cr.arc(x + 80, y + 95, 34, 0, 2 * math.pi)
    cr.fill()
    text(cr, "Ж", x + 80, y + 110, 40, (0.1, 0.1, 0.1), alpha=alpha)
    text(cr, "Жолдас · ПДД РК", x + 132, y + 92, 34, C_WHITE, align="left", alpha=alpha)
    text(cr, "онлайн", x + 132, y + 128, 26, (0.6, 0.85, 0.65), weight="normal", align="left", alpha=alpha)
    cr.restore()
    return x, y + 150, w, h - 150


def bubble(cr, x, y, w, s, mine=False, size=30, alpha=1.0, color=None):
    lines = wrap(cr, s, size, w - 50, weight="normal")
    h = len(lines) * size * 1.3 + 36
    bx = x if not mine else x
    rrect(cr, bx, y, w, h, 26)
    cr.set_source_rgba(*(color or ((0.83, 0.95, 0.80) if mine else (1, 1, 1))), alpha)
    cr.fill()
    for i, ln in enumerate(lines):
        text(cr, ln, bx + 25, y + 22 + size + i * size * 1.3 - 4, size, (0.1, 0.12, 0.15), weight="normal", align="left", alpha=alpha)
    return h


def mini_scene(cr, x, y, w, h, t, alpha=1.0):
    """Мини-анимация «поворот налево» внутри пузыря (тот же движок, масштаб)."""
    cr.save()
    rrect(cr, x, y, w, h, 22)
    cr.clip()
    sc = w / 1080
    cr.translate(x, y - 260 * sc)
    cr.scale(sc, sc)
    crossroads(cr, top=0, bottom=1600)
    oy = lerp(300, 1500, ease((t % 1.0)))
    car(cr, OPP_X, oy, 180, C_OTHER)
    car(cr, YOU_X, CY + 60, 0, C_YOU, glow=C_OK)
    arrow(cr, [(YOU_X, CY + 20), (CX, WEST_Y + 10), (150, WEST_Y)], C_YOU, alpha=0.8)
    cr.restore()
    # кнопка play
    cr.set_source_rgba(0, 0, 0, 0.35 * alpha)
    cr.new_path()
    cr.arc(x + w - 60, y + h - 60, 34, 0, 2 * math.pi)
    cr.fill()
    cr.set_source_rgba(1, 1, 1, alpha)
    cr.move_to(x + w - 70, y + h - 78)
    cr.line_to(x + w - 42, y + h - 60)
    cr.line_to(x + w - 70, y + h - 42)
    cr.close_path()
    cr.fill()


# ------------------------------------------------------------------ Реклама 1: «8 ошибок»
def ad1():
    def hook(cr, t, sec, b):
        background(cr)
        header(cr, tag="экзамен на права")
        kinetic(cr, ["8 ошибок —", "и экзамен", "не сдан"], t, y0=760, size=130,
                colors=[C_ACCENT, C_WHITE, C_BAD], stagger=0.18)
        subtitle(cr, subs_for(b, sec), y=1420)

    def facts(cr, t, sec, b):
        background(cr)
        header(cr, tag="экзамен на права")
        items = [("40", "вопросов"), ("40", "минут"), ("32", "верных — минимум")]
        for i, (n, lbl) in enumerate(items):
            k = ease_out((t - i * 0.2) / 0.2)
            if k <= 0:
                continue
            yy = 520 + i * 260
            rrect(cr, 90, yy, 900, 210, 40)
            cr.set_source_rgba(1, 1, 1, 0.08 * k)
            cr.fill()
            text(cr, n, 250, yy + 150, 140, C_ACCENT, alpha=k)
            text(cr, lbl, 380, yy + 126, 48, C_WHITE, weight="normal", align="left", alpha=k)
        subtitle(cr, subs_for(b, sec), y=1420)

    def pain(cr, t, sec, b):
        background(cr)
        header(cr, tag="экзамен на права")
        # «зубрёжка»: стопка листов-билетов
        for i in range(6):
            cr.save()
            cr.translate(540 + (i - 2.5) * 14, 820 - i * 18)
            cr.rotate(math.radians((i - 2.5) * 4 + math.sin(sec * 2 + i) * 1.5))
            rrect(cr, -260, -330, 520, 660, 24)
            cr.set_source_rgb(0.92 - i * 0.02, 0.92 - i * 0.02, 0.9)
            cr.fill()
            cr.set_source_rgb(0.7, 0.7, 0.7)
            for j in range(9):
                cr.rectangle(-210, -260 + j * 62, 420 - (j % 3) * 70, 14)
            cr.fill()
            cr.restore()
        k = ease_out((t - 0.35) / 0.2)
        if k > 0:
            text(cr, "Почему?", 540, 870, 150, C_BAD, alpha=k)
        top_question(cr, "Ответ выучил. А почему он такой — непонятно.", size=56)
        subtitle(cr, subs_for(b, sec), y=1420)

    def demo(cr, t, sec, b):
        background(cr)
        px, py, pw, ph = phone(cr, 230, 300, 620, 1150)
        cr.save()
        rrect(cr, px, py, pw, ph, 0)
        cr.clip()
        y = py + 30
        steps = [
            (0.00, lambda yy: bubble(cr, px + 24, yy, 470, "Вопрос 17. Поворот налево, навстречу едут прямо. Кто первый?")),
            (0.12, lambda yy: bubble(cr, px + pw - 330, yy, 300, "Я — я уже на перекрёстке", mine=True, color=(1.0, 0.85, 0.85))),
            (0.24, lambda yy: bubble(cr, px + 24, yy, 520, "Неверно. Смотри, что будет. Видео-разбор, 30 секунд:")),
        ]
        for st, fn in steps:
            if t >= st:
                y += fn(y) + 18
        if t >= 0.34:
            mini_scene(cr, px + 24, y, 540, 330, (sec - 0.34 * b.dur) / 3.0)
            y += 348
        if t >= 0.55:
            y += bubble(cr, px + 24, y, 540, "ПДД РК п. 104: при повороте налево уступаем встречным, кто едет прямо или направо.",
                        color=(0.95, 0.98, 1.0)) + 18
        cr.restore()
        text(cr, "Вот как это выглядит", 540, 230, 54, C_ACCENT)
        subtitle(cr, subs_for(b, sec), y=1500, size=46)

    def offer(cr, t, sec, b):
        background(cr)
        header(cr, tag="тренажёр к экзамену")
        a = fade_in(t, 0.15)
        text(cr, "Каждая ошибка —", 540, 520, 78, C_WHITE, alpha=a)
        text(cr, "видео-разбор", 540, 620, 96, C_ACCENT, alpha=a)
        rows = ["Свои вопросы по актуальным ПДД РК", "Экзамен 40 вопросов / 40 минут", "Работа над своими ошибками", "Русский и казахский"]
        for i, r in enumerate(rows):
            k = ease_out((t - 0.15 - i * 0.12) / 0.15)
            if k <= 0:
                continue
            yy = 760 + i * 120
            big_mark(cr, True, 150, yy - 14, s=0.32 * k)
            text(cr, r, 210, yy, 42, C_WHITE, weight="normal", align="left", alpha=k)
        subtitle(cr, subs_for(b, sec), y=1420)

    def cta(cr, t, sec, b):
        background(cr)
        header(cr, tag="тренажёр к экзамену")
        a = fade_in(t, 0.12)
        text(cr, "1000 ₸", 540, 700, 190, C_ACCENT, alpha=a)
        text(cr, "в месяц", 540, 800, 70, C_WHITE, weight="normal", alpha=a)
        text(cr, "дешевле одного занятия с инструктором", 540, 890, 42, (0.75, 0.8, 0.88), weight="normal", alpha=a)
        pulse = 1 + 0.04 * math.sin(sec * 6)
        cr.save()
        cr.translate(540, 1080)
        cr.scale(pulse, pulse)
        rrect(cr, -400, -70, 800, 140, 70)
        cr.set_source_rgba(*C_ACCENT, a)
        cr.fill()
        text(cr, "20 вопросов бесплатно", 0, 18, 52, (0.05, 0.05, 0.05), alpha=a)
        cr.restore()
        text(cr, "Ссылка в профиле", 540, 1250, 50, C_WHITE, alpha=a)
        text(cr, "Тренажёр — дополнение к автошколе", 540, 1330, 34, (0.6, 0.65, 0.75), weight="normal", alpha=a)

    return [
        Beat(hook, say="Восемь ошибок — и экзамен на права не сдан.", min_dur=2.6, sfx=("bad", 1.2)),
        Beat(facts, say="Сорок вопросов, сорок минут. Нужно минимум тридцать два правильных ответа."),
        Beat(pain, say="Большинство просто зубрит ответы. А почему ответ именно такой — никто не объясняет."),
        Beat(demo, say="В «Жолдас» на каждую ошибку ты получаешь короткий видео-разбор: что произойдёт на дороге и какое правило сработало.",
             min_dur=9.0),
        Beat(offer, say="Свои вопросы по актуальным ПДД, режим экзамена и работа над ошибками. На русском и казахском."),
        Beat(cta, say="Всего тысяча тенге в месяц. Первые двадцать вопросов — бесплатно. Ссылка в профиле.", min_dur=4.5, sfx=("ok", 0.3)),
    ]


# ------------------------------------------------------------------ Реклама 2: «Проверь себя за 5 секунд» (квиз)
def ad2():
    beats = scene_left(with_cta=False)
    hook_draw = beats[0].draw

    def hook(cr, t, sec, b):
        hook_draw(cr, t, sec, b)
        k = ease_out(t / 0.25)
        rrect(cr, 140, 1040, 800, 120, 60)
        cr.set_source_rgba(*C_ACCENT, 0.95 * k)
        cr.fill()
        text(cr, "Проверь себя за 5 секунд", 540, 1120, 50, (0.05, 0.05, 0.05), alpha=k)

    beats[0] = Beat(hook, say="Проверь себя за пять секунд. Ты поворачиваешь налево, навстречу — прямо. Кто первый?", min_dur=3.5)
    beats[1].say = "Пять, четыре, три, два, один."
    beats[1].min_dur = 4.5
    # оставляем: вопрос, ошибка, правильный ответ, правило + CTA
    from scenes import cta_beat
    beats.append(cta_beat(product_line="Такой разбор — на каждую твою ошибку", extra="1000 ₸ / месяц · 20 вопросов бесплатно"))
    return beats


ADS = {"ad1": ad1, "ad2": ad2}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    names = list(ADS) if sys.argv[1] == "all" else [sys.argv[1]]
    for n in names:
        if "--stills" in sys.argv:
            import cairo
            os.makedirs(os.path.join(HERE, "..", "media", "preview"), exist_ok=True)
            for i, b in enumerate(ADS[n]()):
                b.prepare("ru_RU-dmitri-medium", 1.05)
                for tt in (0.5, 0.95):
                    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
                    b.draw(cairo.Context(s), tt, tt * b.dur, b)
                    s.write_to_png(os.path.join(HERE, "..", "media", "preview", f"{n}_{i}_{int(tt*100)}.png"))
            print("stills", n)
        else:
            d = render(ADS[n](), os.path.join(OUT, f"reklama_{n}.mp4"), speed=1.15)
            print("ok", n, round(d, 1))
