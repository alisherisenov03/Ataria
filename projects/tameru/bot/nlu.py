"""Разбор сообщений на русском: суммы, даты, намерения. Без внешнего ИИ — правила.
Позже сюда можно подключить LLM как «второе мнение» для фраз, которые правила не поняли.
"""
import re
from datetime import date

UNITS = {"ноль": 0, "один": 1, "одна": 1, "одну": 1, "два": 2, "две": 2, "три": 3, "четыре": 4, "пять": 5,
         "шесть": 6, "семь": 7, "восемь": 8, "девять": 9, "десять": 10, "одиннадцать": 11, "двенадцать": 12,
         "тринадцать": 13, "четырнадцать": 14, "пятнадцать": 15, "шестнадцать": 16, "семнадцать": 17,
         "восемнадцать": 18, "девятнадцать": 19, "полторы": 1.5, "полтора": 1.5}
TENS = {"двадцать": 20, "тридцать": 30, "сорок": 40, "пятьдесят": 50, "шестьдесят": 60, "семьдесят": 70,
        "восемьдесят": 80, "девяносто": 90}
HUNDREDS = {"сто": 100, "двести": 200, "триста": 300, "четыреста": 400, "пятьсот": 500, "шестьсот": 600,
            "семьсот": 700, "восемьсот": 800, "девятьсот": 900}
THOUSAND = re.compile(r"^(тысяч\w*|тыс\.?|т\.?|к)$")
MILLION = re.compile(r"^(миллион\w*|млн\.?)$")

MONTHS = {"январ": 1, "феврал": 2, "март": 3, "апрел": 4, "ма": 5, "июн": 6, "июл": 7, "август": 8,
          "сентябр": 9, "октябр": 10, "ноябр": 11, "декабр": 12}

CATEGORIES = [
    ("Продукты", "продукт магнум магазин супермаркет small смолл галмарт хлеб молоко мясо овощ фрукт базар рынок еда домой"),
    ("Кафе и доставка", "кафе кофе ресторан обед ужин завтрак доставк wolt вольт glovo глово яндекс.еда шаурм бургер пицц суши кофейн"),
    ("Транспорт", "такси яндекс.го индрайв indrive автобус метро бензин заправк азс парковк проезд"),
    ("Дом и связь", "коммунал свет газ вода интернет телефон связь аренд квартир ремонт"),
    ("Дети", "садик детск ребён ребен игрушк школ кружок памперс"),
    ("Здоровье", "аптек лекарств врач клиник стоматолог анализ"),
    ("Одежда", "одежд обув куртк кроссовк платье джинс"),
    ("Развлечения", "кино игр подписк netflix spotify концерт боулинг"),
    ("Подарки", "подар цвет праздник той тойға свадьб"),
    ("Красота", "салон маникюр стрижк барбер косметик"),
]


def norm(text):
    return re.sub(r"\s+", " ", text.lower().replace("ё", "е")).strip()


def words_to_number(tokens):
    """['четыре','с','половиной','тысячи'] -> 4500. Возвращает (число|None, сколько токенов съедено)."""
    total, cur, used, seen = 0, 0, 0, False
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if t in UNITS:
            cur += UNITS[t]; seen = True
        elif t in TENS:
            cur += TENS[t]; seen = True
        elif t in HUNDREDS:
            cur += HUNDREDS[t]; seen = True
        elif t == "с" and i + 1 < len(tokens) and tokens[i + 1].startswith("половин") and seen:
            cur += 0.5; i += 1
        elif seen and THOUSAND.match(t):
            total += (cur or 1) * 1000; cur = 0
        elif seen and MILLION.match(t):
            total += (cur or 1) * 1_000_000; cur = 0
        else:
            break
        i += 1
        used = i
    if not seen:
        return None, 0
    return total + cur, used


def amounts(text):
    """Все суммы в тексте по порядку: [(значение, позиция_начала, позиция_конца)]."""
    t = norm(text)
    out = []
    toks = list(re.finditer(r"\d+(?:[.,]\d+)?", t))
    i = 0
    while i < len(toks):
        m = toks[i]
        num, start, end = m.group(0), m.start(), m.end()
        # «350 000»: следующая группа ровно из 3 цифр через один пробел — продолжение числа
        while i + 1 < len(toks) and t[end:toks[i + 1].start()] == " " and len(toks[i + 1].group(0)) == 3 \
                and "," not in num and "." not in num:
            i += 1
            num += toks[i].group(0)
            end = toks[i].end()
        val = float(num.replace(",", "."))
        um = re.match(r"\s*(млн|миллион\w*|тысяч\w*|тыс\.?)|(к|т)(?![а-яa-z])", t[end:])
        if um:
            unit = um.group(1) or um.group(2)
            val *= 1_000_000 if unit.startswith(("млн", "миллион")) else 1000
            end += um.end()
        out.append((val, start, end))
        i += 1
    # словами
    toks = t.split(" ")
    pos = 0
    i = 0
    while i < len(toks):
        v, used = words_to_number(toks[i:])
        if v is not None and used:
            start = len(" ".join(toks[:i])) + (1 if i else 0)
            out.append((v, start, start + len(" ".join(toks[i:i + used]))))
            i += used
        else:
            i += 1
    out.sort(key=lambda a: a[1])
    return out


def money(text):
    """Главная сумма в сообщении. Числа при «числа», «месяц», «из N» не считаем деньгами."""
    t = norm(text)
    best = None
    for val, s, e in amounts(t):
        after = t[e:e + 12]
        before = t[max(0, s - 6):s]
        if re.match(r"\s*(числа|число|го\b|-го|месяц|мес\b|раз|платеж|шт|дн|недел|год|лет)", after):
            continue
        if re.match(r"\s*из\b", after) and val < 100:
            continue
        if re.search(r"(из|по|к|на)\s*$", before) and re.match(r"\s*(" + "|".join(MONTHS) + ")", after):
            continue
        if re.search(r"(осталось|из)\s*$", before) and val < 100:
            continue
        if best is None or val > best:
            best = val
    if best is not None and best < 50:
        best *= 1000  # «четыре с половиной» в разговоре = 4 500 ₸
    return int(round(best)) if best is not None else None


def day_of_month(text):
    m = re.search(r"(\d{1,2})\s*(?:-?го\s*)?(?:числа|число)", norm(text))
    return int(m.group(1)) if m and 1 <= int(m.group(1)) <= 31 else None


def count_months(text):
    t = norm(text)
    m = re.search(r"(?:на|из)\s*(\d{1,2})\s*(?:мес|платеж|раз)?", t) or re.search(r"(\d{1,2})\s*(?:мес|месяц)", t)
    total = int(m.group(1)) if m else None
    m2 = re.search(r"осталось\s*(\d{1,2})", t)
    left = int(m2.group(1)) if m2 else None
    return total, left


def deadline(text, today):
    t = norm(text)
    m = re.search(r"к\s*(\d{1,2})\s*(" + "|".join(MONTHS) + r")\w*", t)
    if not m:
        return None
    mon = MONTHS[m.group(2)]
    y = today.year + (1 if mon < today.month or (mon == today.month and int(m.group(1)) < today.day) else 0)
    try:
        return date(y, mon, int(m.group(1)))
    except ValueError:
        return None


def category(text):
    t = norm(text)
    best, pos = "Другое", 10 ** 6
    for name, keys in CATEGORIES:
        for k in keys.split():
            p = t.find(k)
            if 0 <= p < pos:
                best, pos = name, p
    return best


def strip_noise(text):
    """Название из фразы: «рассрочка телефон 12400 12 месяцев» -> «телефон»."""
    t = norm(text)
    t = re.sub(r"\d[\d\s.,]*\s*(тысяч\w*|тыс\.?|к\b|₸|тг|тенге)?", " ", t)
    for w in ["рассрочка", "рассрочку", "рассрочки", "кредит", "копилка", "копилку", "цель", "коплю", "на", "за", "из",
              "напомни", "напоминай", "каждый", "месяц", "месяцев", "месяца", "мес", "числа", "число", "осталось",
              "платеж", "платежей", "платежа", "оплата", "ежемесячно", "в", "к", "по", "го", "-го", "отложила", "отложил",
              "положила", "положил"]:
        t = re.sub(rf"(?<!\w){re.escape(w)}(?!\w)", " ", t)
    for mon in MONTHS:
        t = re.sub(rf"(?<!\w){mon}\w*", " ", t)
    t = re.sub(r"[^\w\s-]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def intent(text):
    t = norm(text)
    if t in ("/start", "start", "старт") or re.match(r"^(привет|салем|сәлем|здравствуй|помощь|помоги|что ты умеешь|меню|\?)", t):
        return "help"
    if re.match(r"^(отмена|отмени|удали последн|ошибся|ошиблась)", t):
        return "undo"
    if re.search(r"(сколько можно|можно тратить|бюджет на сегодня|на сегодня|хватит ли|до зарплаты)", t):
        return "today"
    if re.search(r"(отчет|итог|за неделю|неделя\b|куда ушли)", t) and money(t) is None:
        return "week"
    if re.search(r"^(мои )?(рассрочки|кредиты)$", t):
        return "inst_list"
    if re.search(r"^(мои )?(цели|копилки)$", t):
        return "goals_list"
    if re.search(r"^(мои )?(платежи|календарь|напоминания)$", t):
        return "bills_list"
    if re.search(r"(оплатил|оплатила|заплатил|заплатила|погасил|погасила)", t) and re.search(r"(рассрочк|кредит)", t) is None and money(t) is None:
        return "paid"
    if re.search(r"(рассрочк|кредит)", t):
        return "inst_add"
    if re.search(r"(копилк|коплю на|цель\b|накопить)", t) and not re.search(r"(отложил|положил|в копилку)", t):
        return "goal_add"
    if re.search(r"(отложил|положил|в копилку)", t):
        return "goal_dep"
    if re.search(r"(зарплат|зп\b|аванс|доход|пришл|получил|получила|премия|стипенди)", t):
        return "income"
    if re.search(r"(напомни|каждый месяц|ежемесячно)", t):
        return "bill_add"
    if money(t) is not None:
        return "expense"
    return "unknown"
