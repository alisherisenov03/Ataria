"""Instagram-посты «Жолдас»: карусели 1080x1350 + аватар + обложки «Актуального».
python3 posts.py → ../media/instagram/
Все цифры — из docs/research (с источниками). Пункты ПДД — приказ МВД РК № 534.
"""
import math
import os
import cairo
import gfx
from gfx import *  # noqa

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "media", "instagram")
PW, PH = 1080, 1350


def surface(w=PW, h=PH):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    return s, cairo.Context(s)


def logo(cr, x, y, r=26, a=1.0):
    cr.set_source_rgba(*C_ACCENT, a)
    cr.set_line_width(r * 0.3)
    cr.new_path()
    cr.arc(x, y, r, 0, 2 * math.pi)
    cr.stroke()
    cr.arc(x, y, r * 0.27, 0, 2 * math.pi)
    cr.fill()
    for ang in (90, 210, 330):
        cr.move_to(x, y)
        cr.line_to(x + r * math.cos(math.radians(ang)), y + r * math.sin(math.radians(ang)))
        cr.stroke()


def frame(cr, page=None, total=None, tag="ПДД РК 2026"):
    cr.set_source_rgb(*C_BG)
    cr.paint()
    logo(cr, 90, 92)
    text(cr, "Жолдас", 132, 108, 42, C_WHITE, align="left")
    text(cr, tag, 990, 104, 30, (0.7, 0.75, 0.85), weight="normal", align="right")
    if page:
        for i in range(total):
            cr.set_source_rgba(1, 1, 1, 0.9 if i == page - 1 else 0.25)
            cr.new_path()
            cr.arc(540 - (total - 1) * 14 + i * 28, 1290, 7, 0, 2 * math.pi)
            cr.fill()


def save(s, name):
    os.makedirs(OUT, exist_ok=True)
    s.write_to_png(os.path.join(OUT, name))


def mini(cr, kind, x, y, w, h):
    """Мини-схема ситуации из движка видео (масштабированная)."""
    cr.save()
    rrect(cr, x, y, w, h, 30)
    cr.clip()
    sc = w / 1080
    cr.translate(x, y - 300 * sc + (h - 960 * sc) / 2)
    cr.scale(sc, sc)
    if kind == "right":
        crossroads(cr, 0, 1600)
        arrow(cr, [(630, 900), (630, 420)], C_YOU, alpha=0.8)
        arrow(cr, [(760, 690), (100, 690)], C_OTHER, alpha=0.8)
        car(cr, 830, 690, 270, C_OTHER)
        car(cr, 630, 1070, 0, C_YOU, "ТЫ")
    elif kind == "left":
        crossroads(cr, 0, 1600)
        arrow(cr, [(630, 980), (630, 820), (540, 700), (140, 690)], C_YOU, alpha=0.8)
        arrow(cr, [(450, 420), (450, 1250)], C_OTHER, alpha=0.8)
        car(cr, 450, 360, 180, C_OTHER)
        car(cr, 630, 1070, 0, C_YOU, "ТЫ")
    elif kind in ("ped", "ped2", "overtake"):
        straight_road(cr, 0, 1600, zebra_y=640, solid_center=False)
        sign_pedestrian(cr, 310, 770)
        pedestrian(cr, 500 if kind != "ped" else 420, 640, glow=True)
        if kind == "ped":
            car(cr, 630, 900, 0, C_YOU, "ТЫ")
        elif kind == "ped2":
            # одностороннее движение: обе полосы — вверх (стрелки разметки)
            for lx in (450, 630):
                for ly in (1000, 1450):
                    cr.set_source_rgba(1, 1, 1, 0.85)
                    cr.rectangle(lx - 8, ly, 16, 90)
                    cr.fill()
                    cr.move_to(lx, ly - 50)
                    cr.line_to(lx + 34, ly + 4)
                    cr.line_to(lx - 34, ly + 4)
                    cr.close_path()
                    cr.fill()
            car(cr, 630, 830, 0, (0.55, 0.58, 0.62))
            car(cr, 450, 1150, 0, C_YOU, "ТЫ")
            arrow(cr, [(450, 1040), (450, 720)], C_BAD, alpha=0.8)
        else:
            car(cr, 630, 1000, 0, (0.55, 0.58, 0.62))
            car(cr, 630, 1260, 0, C_YOU, "ТЫ")
            arrow(cr, [(630, 1150), (450, 980), (450, 640), (630, 450)], C_BAD, alpha=0.8)
    cr.restore()


# --------------------------------------------------------------- Карусель 1: 5 ситуаций
def carousel_situations():
    slides = [
        ("right", "1. Равнозначный перекрёсток",
         "Нет знаков и светофора — уступаешь тому, кто приближается справа.", "ПДД РК, п. 103"),
        ("left", "2. Поворот налево",
         "Уступаешь встречным, которые едут прямо или направо.", "ПДД РК, п. 104 (на светофоре — п. 95)"),
        ("ped", "3. Нерегулируемый переход",
         "Уступаешь пешеходам, которые переходят дорогу по «зебре».", "ПДД РК, п. 106"),
        ("ped2", "4. Соседняя встала перед «зеброй»",
         "Две полосы в одну сторону: едешь, только убедившись, что перед ней нет пешеходов.", "ПДД РК, п. 107"),
        ("overtake", "5. Обгон на переходе",
         "Запрещён, если на переходе есть пешеходы.", "ПДД РК, п. 81"),
    ]
    total = len(slides) + 2
    s, cr = surface()
    frame(cr, 1, total)
    text_block(cr, "5 ситуаций,", 540, 330, 100, 960, C_WHITE)
    text_block(cr, "где на экзамене нужна логика, а не зубрёжка", 540, 450, 70, 900, C_ACCENT)
    mini(cr, "right", 140, 700, 800, 470)
    text(cr, "Листай →", 540, 1240, 40, (0.7, 0.75, 0.85), weight="normal")
    save(s, "post1_slide1.png")
    for i, (kind, title, body, ref) in enumerate(slides):
        s, cr = surface()
        frame(cr, i + 2, total)
        mini(cr, kind, 60, 170, 960, 640)
        text_block(cr, title, 80, 900, 60, 920, C_ACCENT, align="left")
        lines_h = len(wrap(cr, title, 60, 920)) * 60 * 1.22
        bh = text_block(cr, body, 80, 900 + lines_h + 30, 42, 920, C_WHITE, weight="normal", align="left")
        py = max(1150, int(900 + lines_h + 30 + bh))
        rrect(cr, 80, py, 560, 60, 30)
        cr.set_source_rgba(1, 1, 1, 0.1)
        cr.fill()
        text(cr, ref, 110, py + 41, 30, (0.8, 0.85, 0.95), weight="normal", align="left")
        save(s, f"post1_slide{i + 2}.png")
    s, cr = surface()
    frame(cr, total, total)
    text_block(cr, "Ошибся хотя бы в одной?", 540, 380, 78, 940, C_WHITE)
    text_block(cr, "В «Жолдас» каждая ошибка — это короткий видео-разбор: что будет на дороге и почему.",
               540, 560, 48, 900, (0.85, 0.9, 1), weight="normal")
    rrect(cr, 140, 860, 800, 130, 65)
    cr.set_source_rgb(*C_ACCENT)
    cr.fill()
    text(cr, "20 вопросов бесплатно", 540, 943, 52, (0.05, 0.05, 0.05))
    text(cr, "Ссылка в профиле · 1000 ₸ / месяц", 540, 1080, 40, C_WHITE, weight="normal")
    text(cr, "Сохрани, чтобы повторить перед экзаменом", 540, 1170, 34, (0.6, 0.65, 0.75), weight="normal")
    save(s, f"post1_slide{total}.png")


# --------------------------------------------------------------- Карусель 2: экзамен 2026
def carousel_exam():
    total = 5
    s, cr = surface()
    frame(cr, 1, total, tag="экзамен на права")
    text_block(cr, "Экзамен на права", 540, 380, 96, 960, C_WHITE)
    text_block(cr, "в Казахстане: что важно знать в 2026", 540, 500, 66, 900, C_ACCENT)
    for i, (n, l) in enumerate([("40", "вопросов"), ("40", "минут"), ("32", "верных — минимум")]):
        yy = 720 + i * 150
        rrect(cr, 150, yy, 780, 120, 30)
        cr.set_source_rgba(1, 1, 1, 0.07)
        cr.fill()
        text(cr, n, 270, yy + 88, 84, C_ACCENT)
        text(cr, l, 370, yy + 78, 46, C_WHITE, weight="normal", align="left")
    save(s, "post2_slide1.png")
    facts = [
        ("Можно ошибиться 8 раз", "Из 40 вопросов нужно ответить верно минимум на 32. Вопрос без ответа считается ошибкой. Языки — казахский, русский, английский.",
         "Правила приёма экзаменов, приказ МВД № 862"),
        ("Автошкола обязательна", "С 23.04.2024 самоподготовку для категорий A, B, A1, B1 убрали: к экзамену допускают со справкой об окончании автошколы.",
         "kolesa.kz, gov.kz"),
        ("Пересдача", "После первой неудачи — со следующего рабочего дня, после второй — не раньше чем через 10 дней. Сданная теория действует 2 года.",
         "Правила приёма экзаменов; zakon.kz"),
        ("Теория онлайн — пилот", "С ноября 2026 в eGov Mobile можно сдать теорию из дома, пока только с регистрацией в Астане. Формат тот же: 40 / 40 / 32.",
         "nur.kz, inform.kz"),
    ]
    for i, (t_, b_, src) in enumerate(facts):
        s, cr = surface()
        frame(cr, i + 2, total, tag="экзамен на права")
        text(cr, f"0{i + 1}", 80, 330, 140, C_ACCENT, align="left")
        h_ = text_block(cr, t_, 80, 470, 76, 920, C_WHITE, align="left")
        text_block(cr, b_, 80, 470 + h_ + 40, 48, 920, (0.85, 0.9, 1), weight="normal", align="left")
        text(cr, "Источник: " + src, 80, 1200, 28, (0.55, 0.6, 0.7), weight="normal", align="left")
        save(s, f"post2_slide{i + 2}.png")


# --------------------------------------------------------------- Карусель 3: штрафы 2026
def carousel_fines():
    rows = [("Не уступил пешеходу", "10 МРП", "43 250 ₸"), ("Проезд на запрещающий сигнал", "10 МРП", "43 250 ₸"),
            ("Телефон за рулём", "5 МРП", "21 625 ₸"), ("Без ремня", "5 МРП", "21 625 ₸"),
            ("Превышение на 20–40 км/ч", "10 МРП", "43 250 ₸"), ("Превышение более 60 км/ч", "40 МРП", "173 000 ₸")]
    s, cr = surface()
    frame(cr, 1, 2, tag="штрафы 2026")
    text_block(cr, "Сколько стоит ошибка", 540, 330, 76, 1000, C_WHITE)
    text_block(cr, "на дороге в 2026 году", 540, 440, 62, 960, C_ACCENT)
    text(cr, "1 МРП = 4 325 ₸", 540, 560, 44, (0.75, 0.8, 0.9), weight="normal")
    for i, (a, m, tg) in enumerate(rows):
        yy = 640 + i * 100
        rrect(cr, 60, yy, 960, 84, 20)
        cr.set_source_rgba(1, 1, 1, 0.07 if i % 2 == 0 else 0.03)
        cr.fill()
        text(cr, a, 90, yy + 54, 34, C_WHITE, weight="normal", align="left")
        text(cr, tg, 990, yy + 56, 38, C_ACCENT, align="right")
    text(cr, "Источник: kolesa.kz (КоАП РК, ст. 591–600).", 540, 1250, 26,
         (0.55, 0.6, 0.7), weight="normal")
    save(s, "post3_slide1.png")
    s, cr = surface()
    frame(cr, 2, 2, tag="штрафы 2026")
    text_block(cr, "Один штраф за пешехода — 43 250 ₸.", 540, 420, 72, 940, C_WHITE)
    text_block(cr, "Это 43 месяца подготовки в «Жолдас».", 540, 640, 64, 940, C_ACCENT)
    text_block(cr, "Разберись в правилах один раз — и навсегда.", 540, 860, 46, 900, (0.85, 0.9, 1), weight="normal")
    text(cr, "Ссылка в профиле", 540, 1080, 46, C_WHITE)
    save(s, "post3_slide2.png")


# --------------------------------------------------------------- Пост 4: знакомство / оффер
def post_intro():
    s, cr = surface()
    frame(cr, tag="знакомство")
    logo(cr, 540, 400, r=150)
    text(cr, "Жолдас", 540, 680, 130, C_WHITE)
    text_block(cr, "твой попутчик к правам", 540, 780, 56, 900, C_ACCENT, weight="normal")
    items = ["Вопросы по актуальным ПДД РК", "Видео-разбор каждой ошибки", "Режим экзамена 40 / 40", "1000 ₸ в месяц · 20 вопросов бесплатно"]
    for i, it in enumerate(items):
        yy = 920 + i * 80
        big_mark(cr, True, 170, yy - 14, s=0.26)
        text(cr, it, 220, yy, 40, C_WHITE, weight="normal", align="left")
    save(s, "post4_intro.png")


def avatar():
    s, cr = surface(1080, 1080)
    cr.set_source_rgb(*C_BG)
    cr.paint()
    logo(cr, 540, 540, r=330)
    save(s, "avatar.png")


def highlights():
    for name, icon in [("Как это работает", "?"), ("Разборы", "▶"), ("Отзывы", "★"), ("Цена", "₸"), ("Экзамен", "40")]:
        s, cr = surface(1080, 1920)
        cr.set_source_rgb(*C_BG)
        cr.paint()
        cr.set_source_rgb(*C_ACCENT)
        cr.new_path()
        cr.arc(540, 960, 330, 0, 2 * math.pi)
        cr.fill()
        text(cr, icon, 540, 1050, 260, (0.06, 0.09, 0.14))
        save(s, f"highlight_{name.replace(' ', '_')}.png")


if __name__ == "__main__":
    carousel_situations()
    carousel_exam()
    carousel_fines()
    post_intro()
    avatar()
    highlights()
    print("posts ok", OUT)
