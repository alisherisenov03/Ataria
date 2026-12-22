"""Картинки-отчёты Qazna (1080×1080 PNG) в фирменном стиле: Ночь / Нефрит / Золото на песочном фоне."""
import math
import os
import uuid

import cairo

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("TAMERU_IMG", os.path.join(HERE, "out"))
BRAND = os.path.join(HERE, "..", "brand")
MASCOT = os.path.join(BRAND, "mascot-256.png")
# эмоции гуся Qaz (3D, без фона): hi — обычная поза
EMO = {"hi": "qaz.png", "joy": "qaz-joy.png", "remind": "qaz-remind.png", "praise": "qaz-praise.png", "concern": "qaz-concern.png"}

INK = (0x0F / 255, 0x1B / 255, 0x33 / 255)
JADE = (0x19 / 255, 0xB8 / 255, 0x84 / 255)
GOLD = (0xF2 / 255, 0xB5 / 255, 0x44 / 255)
SAND = (0xEE / 255, 0xF2 / 255, 0xF8 / 255)  # фон карточек — тот же светлый, что на сайте
WHITE = (1, 1, 1)
MUTED = (0x56 / 255, 0x62 / 255, 0x7C / 255)
TRACK = (0xDF / 255, 0xE5 / 255, 0xEF / 255)
INK2 = (0x1C / 255, 0x2B / 255, 0x4A / 255)
# оттенки для категорий: та же гамма, разная светлота
CAT_COLORS = [JADE, GOLD, (0x6F / 255, 0x8B / 255, 0xC9 / 255), (0x9A / 255, 0xDF / 255, 0xC6 / 255),
              (0xF7 / 255, 0xD8 / 255, 0x95 / 255), (0x3A / 255, 0x4C / 255, 0x72 / 255), (0xB8 / 255, 0xC0 / 255, 0xCF / 255)]
S = 1080


LANG = "ru"  # язык карточек; Assistant выставляет перед отрисовкой
KK = {
    "Можно тратить сегодня": "Бүгін жұмсауға болады", "Денег хватит до зарплаты": "Ақша жалақыға дейін жетеді",
    "Записывайте траты — посчитаю, на сколько дней хватит": "Шығындарды жазыңыз — қанша күнге жететінін есептеймін",
    "Ближайшие платежи": "Жақын төлемдер", "Платежей до зарплаты нет": "Жалақыға дейін төлем жоқ",
    "Расходы за неделю": "Апталық шығындар", "неделя": "апта", "Отличная неделя — так держать!": "Тамаша апта — осылай жалғастырыңыз!",
    "Со следующей недели покажу сравнение": "Келесі аптадан бастап салыстырып көрсетемін",
    "Рассрочки и кредиты": "Бөліп төлеулер мен несиелер", "Платить в месяц": "Айына төлеу", "Мои копилки": "Менің жинақтарым", "Новая копилка": "Жаңа жинақ",
    "ежемесячно": "ай сайын", "Деньги под присмотром · Qazna": "Ақшаңыз бақылауда · Qazna",
    "Продукты": "Азық-түлік", "Кафе и доставка": "Кафе және жеткізу", "Транспорт": "Көлік", "Дом и связь": "Үй және байланыс",
    "Дети": "Балалар", "Здоровье": "Денсаулық", "Одежда": "Киім", "Развлечения": "Ойын-сауық", "Подарки": "Сыйлықтар",
    "Красота": "Сұлулық", "Другое": "Басқа", "Рассрочки": "Бөліп төлеулер", "Обязательные": "Міндетті төлемдер",
    "Копилка": "Жинақ", "Доход": "Табыс",
}
KK_RE = [
    (r"^До зарплаты (\d+) дн\. · свободно (.+)$", r"Жалақыға дейін \1 күн · бос \2"),
    (r"^При текущих тратах хватит на (\d+) дн\. из (\d+)$", r"Қазіргі шығынмен \2 күннің \1 күніне жетеді"),
    (r"^([−+])(\d+)% к прошлой неделе$", r"Өткен аптамен салыстырғанда \1\2%"),
    (r"^(\d+) шт\.$", r"\1 дана"),
    (r"^оплачено (\d+) из (\d+) · (\d+) числа$", r"төленді: \1 / \2 · төлем күні: \3"),
    (r"^(\d+)-й платёж из (\d+)$", r"төлем \1 / \2"),
    (r"^(.+ ₸) из (.+ ₸)$", r"\1 / \2"),
]


def T(s):
    """Перевод текста карточки на казахский (если LANG == 'kk')."""
    if LANG != "kk" or not isinstance(s, str):
        return s
    if s in KK:
        return KK[s]
    import re
    m = re.match(r"^Больше всего выросло: (.+) \(\+(.+)\)$", s)
    if m:
        return f"Ең көп өскені: {KK.get(m.group(1), m.group(1))} (+{m.group(2)})"
    for a, b in KK_RE:
        if re.match(a, s):
            return re.sub(a, b, s)
    return s


def fmt(n):
    return f"{int(round(n)):,}".replace(",", " ") + " ₸"


def _new():
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S)
    cr = cairo.Context(surf)
    cr.set_source_rgb(*SAND)
    cr.paint()
    return surf, cr


def _save(surf, out, prefix):
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, f"{prefix}-{uuid.uuid4().hex[:10]}.png")
    surf.write_to_png(path)
    return path


def rrect(cr, x, y, w, h, r):
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    cr.close_path()


def card(cr, x, y, w, h, color=WHITE, r=40, shadow=True):
    if shadow:
        for i, a in ((18, 0.025), (10, 0.035), (4, 0.04)):
            rrect(cr, x, y + i / 2, w, h, r)
            cr.set_source_rgba(*INK, a)
            cr.fill()
    rrect(cr, x, y, w, h, r)
    cr.set_source_rgb(*color)
    cr.fill()


def font(cr, size, bold=False, display=False):
    cr.select_font_face("Inter Display" if display else "Inter", cairo.FONT_SLANT_NORMAL,
                        cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    cr.set_font_size(size)


def text(cr, s, x, y, size, color=INK, bold=False, display=False, align="left", maxw=None):
    s = T(s)
    font(cr, size, bold, display)
    while maxw and cr.text_extents(s).x_advance > maxw and size > 18:
        size -= 2
        font(cr, size, bold, display)
    w = cr.text_extents(s).x_advance
    if align == "center":
        x -= w / 2
    elif align == "right":
        x -= w
    cr.move_to(x, y)
    cr.set_source_rgb(*color)
    cr.show_text(s)
    return w


def wrap(cr, s, x, y, size, maxw, color=INK, bold=False, lh=1.35):
    s = T(s)
    font(cr, size, bold)
    line, lines = "", []
    for wd in s.split():
        t = (line + " " + wd).strip()
        if cr.text_extents(t).x_advance > maxw and line:
            lines.append(line)
            line = wd
        else:
            line = t
    if line:
        lines.append(line)
    for i, ln in enumerate(lines):
        text(cr, ln, x, y + i * size * lh, size, color, bold)
    return y + len(lines) * size * lh


def mascot(cr, x, y, size):
    if not os.path.exists(MASCOT):
        return
    img = cairo.ImageSurface.create_from_png(MASCOT)
    cr.save()
    cr.translate(x, y)
    k = size / img.get_width()
    cr.scale(k, k)
    cr.set_source_surface(img, 0, 0)
    cr.paint()
    cr.restore()


def pose(cr, emo, cx, bottom, h):
    """Гусь Qaz в нужной эмоции: по центру cx, нижний край на bottom, высота до h."""
    p = os.path.join(BRAND, EMO.get(emo, "qaz.png"))
    if not os.path.exists(p):
        return
    img = cairo.ImageSurface.create_from_png(p)
    iw, ih = img.get_width(), img.get_height()
    k = min(h / ih, h * 1.1 / iw)
    cr.save()
    cr.translate(cx - iw * k / 2, bottom - ih * k)
    cr.scale(k, k)
    cr.set_source_surface(img, 0, 0)
    cr.paint()
    cr.restore()


def header(cr, title, sub=None):
    mascot(cr, 64, 56, 112)
    text(cr, "Qazna", 196, 104, 30, MUTED, bold=True)
    text(cr, title, 196, 150, 46, INK, bold=True, display=True, maxw=820)
    if sub:
        text(cr, sub, S - 64, 104, 28, MUTED, align="right")


def bar(cr, x, y, w, h, frac, color=JADE, track=TRACK):
    rrect(cr, x, y, w, h, h / 2)
    cr.set_source_rgb(*track)
    cr.fill()
    if frac > 0:
        rrect(cr, x, y, max(h, w * min(1, frac)), h, h / 2)
        cr.set_source_rgb(*color)
        cr.fill()


def footer(cr, s="Деньги под присмотром · Qazna"):
    text(cr, s, S / 2, S - 40, 24, MUTED, align="center")


# ---------------------------------------------------------------------------- карточки
def mascot_card(out, title, sub, emo="hi"):
    surf, cr = _new()
    card(cr, 90, 90, S - 180, S - 180, INK, r=64)
    cr.arc(S / 2, 410, 230, 0, 2 * math.pi)
    cr.set_source_rgb(*JADE)
    cr.fill()
    pose(cr, emo, S / 2, 650, 520)
    text(cr, title, S / 2, 720, 64, WHITE, bold=True, display=True, align="center", maxw=820)
    font(cr, 34)
    text(cr, sub, S / 2, 790, 34, (0.75, 0.9, 0.85), align="center", maxw=820)
    return _save(surf, out, "hello")


def today_card(out, b, now):
    surf, cr = _new()
    header(cr, "Можно тратить сегодня", now.strftime("%d.%m"))
    card(cr, 64, 230, S - 128, 420, INK, r=48)
    per = b["per_day"]
    runway0 = b["runway"]
    emo = "hi" if runway0 is None else ("praise" if runway0 >= b["days_left"] else "concern")
    pose(cr, emo, S - 64 - 140, 648, 360)
    text(cr, fmt(per), 112, 380, 120, WHITE, bold=True, display=True, maxw=S - 470)
    days, runway = b["days_left"], b["runway"]
    text(cr, f"До зарплаты {days} дн. · свободно {fmt(max(0, b['available']))}", 112, 450, 32, (0.75, 0.9, 0.85), maxw=S - 500)
    frac = 1 if runway is None else min(1, runway / days)
    bar(cr, 112, 500, S - 224 - 270, 28, frac, JADE if frac >= 1 else GOLD, INK2)
    if runway is not None:
        msg = "Денег хватит до зарплаты" if runway >= days else f"При текущих тратах хватит на {runway} дн. из {days}"
    else:
        msg = "Записывайте траты — посчитаю, на сколько дней хватит"
    text(cr, msg, 112, 590, 30, WHITE, maxw=S - 470)
    # ближайшие платежи
    card(cr, 64, 690, S - 128, 330)
    text(cr, "Ближайшие платежи", 112, 760, 36, INK, bold=True)
    obl = b["obligations"][:3]
    if not obl:
        text(cr, "Платежей до зарплаты нет", 112, 830, 30, MUTED)
    for i, o in enumerate(obl):
        y = 800 + i * 72
        rrect(cr, 112, y, 64, 56, 16)
        cr.set_source_rgb(*SAND)
        cr.fill()
        text(cr, o["date"].strftime("%d"), 144, y + 40, 28, INK, bold=True, align="center")
        text(cr, o["name"], 200, y + 26, 30, INK, bold=True, maxw=520)
        text(cr, o["note"], 200, y + 56, 22, MUTED)
        text(cr, fmt(o["sum"]), S - 112, y + 38, 30, INK, bold=True, align="right")
    return _save(surf, out, "today")


def week_card(out, w, now):
    surf, cr = _new()
    header(cr, "Расходы за неделю", now.strftime("%d.%m"))
    card(cr, 64, 230, S - 128, 780)
    total = w["total"] or 1
    cx, cy, r = 300, 520, 170
    a0 = -math.pi / 2
    cats = w["cats"][:6]
    rest = sum(v for _, v in w["cats"][6:])
    if rest:
        cats = cats + [("Другое", rest)]
    for i, (name, v) in enumerate(cats):
        a1 = a0 + 2 * math.pi * v / total
        cr.set_line_width(64)
        cr.set_source_rgb(*CAT_COLORS[i % len(CAT_COLORS)])
        cr.arc(cx, cy, r, a0 + 0.012, a1 - 0.012)
        cr.stroke()
        a0 = a1
    text(cr, "неделя", cx, cy - 16, 28, MUTED, align="center")
    text(cr, fmt(w["total"]).replace(" ₸", ""), cx, cy + 34, 50, INK, bold=True, display=True, align="center")
    for i, (name, v) in enumerate(cats):
        y = 340 + i * 62
        rrect(cr, 560, y - 22, 26, 26, 8)
        cr.set_source_rgb(*CAT_COLORS[i % len(CAT_COLORS)])
        cr.fill()
        text(cr, name, 604, y, 28, INK, maxw=260)
        text(cr, f"{v * 100 / total:.0f}%", S - 112, y, 28, INK, bold=True, align="right")
    # сравнение с прошлой неделей
    y = 790
    if w["prev_total"]:
        diff = (w["total"] - w["prev_total"]) * 100 / w["prev_total"]
        good = diff <= 0
        rrect(cr, 112, y, S - 224, 160, 32)
        cr.set_source_rgb(*((0xDD / 255, 0xF5 / 255, 0xEA / 255) if good else (0xFC / 255, 0xEE / 255, 0xCF / 255)))
        cr.fill()
        text(cr, f"{'−' if good else '+'}{abs(diff):.0f}% к прошлой неделе", 152, y + 66, 38, INK, bold=True)
        top = max(w["cats"], key=lambda kv: kv[1] - w["prev"].get(kv[0], 0))
        grow = top[1] - w["prev"].get(top[0], 0)
        msg = "Отличная неделя — так держать!" if good else (f"Больше всего выросло: {top[0]} (+{fmt(grow)})" if grow > 0 else "")
        text(cr, msg, 152, y + 118, 28, INK, maxw=S - 300)
    else:
        text(cr, "Со следующей недели покажу сравнение", 112, y + 80, 30, MUTED)
    footer(cr)
    return _save(surf, out, "week")


def inst_card(out, items, now):
    surf, cr = _new()
    total = sum(i["monthly"] for i in items)
    header(cr, "Рассрочки и кредиты", now.strftime("%d.%m"))
    card(cr, 64, 230, S - 128, 150, GOLD, r=40)
    text(cr, "Платить в месяц", 112, 290, 30, INK)
    text(cr, fmt(total), 112, 352, 60, INK, bold=True, display=True)
    text(cr, f"{len(items)} шт.", S - 112, 340, 34, INK, bold=True, align="right")
    y = 410
    h = min(150, (S - 60 - y) // max(1, len(items)) - 16)
    for i in items[:4]:
        card(cr, 64, y, S - 128, h, r=32)
        text(cr, i["name"], 104, y + 52, 34, INK, bold=True, maxw=560)
        text(cr, fmt(i["monthly"]), S - 104, y + 52, 34, INK, bold=True, align="right")
        bar(cr, 104, y + 76, S - 208, 20, i["paid"] / i["total"])
        text(cr, f"оплачено {i['paid']} из {i['total']} · {i['day']} числа", 104, y + 128, 24, MUTED)
        y += h + 16
    return _save(surf, out, "inst")


def picture(cr, path, x, y, w, h, r):
    """Картинка цели в скруглённой рамке, обрезка по центру."""
    img = cairo.ImageSurface.create_from_png(path)
    iw, ih = img.get_width(), img.get_height()
    k = max(w / iw, h / ih)
    cr.save()
    rrect(cr, x, y, w, h, r)
    cr.clip()
    cr.translate(x + (w - iw * k) / 2, y + (h - ih * k) / 2)
    cr.scale(k, k)
    cr.set_source_surface(img, 0, 0)
    cr.paint()
    cr.restore()


def goal_card(out, name, target, pic):
    surf, cr = _new()
    header(cr, "Новая копилка")
    card(cr, 64, 230, S - 128, 740, r=48)
    picture(cr, pic, 96, 262, S - 192, 500, 36)
    text(cr, name, S / 2, 845, 54, INK, bold=True, display=True, align="center", maxw=S - 220)
    text(cr, fmt(target), S / 2, 915, 38, JADE, bold=True, align="center")
    footer(cr)
    return _save(surf, out, "goal")


def goals_card(out, goals):
    import goals as G
    surf, cr = _new()
    header(cr, "Мои копилки")
    n = min(3, len(goals))
    gw = (S - 128 - (n - 1) * 24) / n
    for k, g in enumerate(goals[:3]):
        x = 64 + k * (gw + 24)
        card(cr, x, 240, gw, 600)
        frac = min(1, g["saved"] / g["target"]) if g["target"] else 0
        pic = G.png(g["name"])
        if pic:
            ph = min(300, (gw - 32) * 0.95)
            picture(cr, pic, x + 16, 256, gw - 32, ph, 28)
            bar(cr, x + 24, 590, gw - 48, 22, frac, [JADE, GOLD, CAT_COLORS[2]][k])
            goal_text(cr, g, frac, x, gw)
            continue
        jx, jy, jw, jh = x + gw / 2 - 90, 300, 180, 300
        rrect(cr, jx + 40, jy - 30, 100, 26, 10)
        cr.set_source_rgb(*INK)
        cr.fill()
        rrect(cr, jx, jy, jw, jh, 40)
        cr.set_source_rgb(0xEE / 255, 0xF7 / 255, 0xF3 / 255)
        cr.fill_preserve()
        cr.set_source_rgb(*INK)
        cr.set_line_width(6)
        cr.stroke()
        fh = (jh - 16) * frac
        if fh > 0:
            rrect(cr, jx + 8, jy + jh - 8 - fh, jw - 16, fh, min(32, fh / 2))
            cr.set_source_rgb(*[JADE, GOLD, CAT_COLORS[2]][k])
            cr.fill()
        goal_text(cr, g, frac, x, gw)
    footer(cr)
    return _save(surf, out, "goals")


def goal_text(cr, g, frac, x, gw):
    text(cr, f"{frac * 100:.0f}%", x + gw / 2, 680, 48, INK, bold=True, display=True, align="center")
    text(cr, g["name"], x + gw / 2, 740, 32, INK, bold=True, align="center", maxw=gw - 30)
    text(cr, f"{fmt(g['saved'])} из {fmt(g['target'])}", x + gw / 2, 790, 22, MUTED, align="center", maxw=gw - 30)
