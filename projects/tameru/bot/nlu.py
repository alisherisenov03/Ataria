"""Разбор сообщений на русском и казахском: суммы, даты, намерения. Без внешнего ИИ — правила.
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
# казахские числа («төрт мың бес жүз» = 4500)
UNITS.update({"бір": 1, "екі": 2, "үш": 3, "төрт": 4, "бес": 5, "алты": 6, "жеті": 7, "сегіз": 8, "тоғыз": 9})
TENS.update({"жиырма": 20, "отыз": 30, "қырық": 40, "елу": 50, "алпыс": 60, "жетпіс": 70, "сексен": 80, "тоқсан": 90})
THOUSAND = re.compile(r"^(тысяч\w*|тыс\.?|т\.?|к|мың\w*)$")
MILLION = re.compile(r"^(миллион\w*|млн\.?)$")

MONTHS = {"январ": 1, "феврал": 2, "март": 3, "апрел": 4, "ма": 5, "июн": 6, "июл": 7, "август": 8,
          "сентябр": 9, "октябр": 10, "ноябр": 11, "декабр": 12,
          "қаңтар": 1, "ақпан": 2, "наурыз": 3, "сәуір": 4, "мамыр": 5, "маусым": 6, "шілде": 7, "тамыз": 8,
          "қыркүйек": 9, "қазан": 10, "қараша": 11, "желтоқсан": 12}
MONTH_RE = "|".join(sorted(MONTHS, key=len, reverse=True))  # длинные первыми: «маусым» раньше «ма»

CATEGORIES = [
    ("Продукты", "продукт магнум magnum galmart anvar анвар metro arbuz арбуз spar toimart магазин супермаркет small смолл галмарт хлеб молоко мясо овощ фрукт базар рынок еда домой азық түлік дүкен ~нан ~сүт ~ет көкөніс жеміс"),
    ("Кафе и доставка", "kfc starbucks coffee cafe burger pizza кафе кофе ресторан обед ужин завтрак доставк wolt вольт glovo глово яндекс.еда шаурм бургер пицц суши кофейн мейрамхана түскі кешкі"),
    ("Транспорт", "транспорт taxi yandex.go uber onay онай такси яндекс.го индрайв indrive автобус метро бензин заправк азс парковк проезд жанармай көлік"),
    ("Дом и связь", "~дом коммунал свет газ вода интернет телефон связь аренд квартир ремонт коммуналдық жарық ~су байланыс пәтер жалға"),
    ("Дети", "дети садик детск ребён ребен игрушк школ кружок памперс балабақша ~бала мектеп ойыншық"),
    ("Здоровье", "здоров аптек лекарств врач клиник стоматолог анализ дәріхана ~дәрі дәрігер емхана ~тіс"),
    ("Одежда", "одежд обув куртк кроссовк платье джинс киім күрте етік"),
    ("Развлечения", "развлеч кино игр подписк netflix spotify концерт боулинг ойын жазылым"),
    ("Подарки", "подар цвет праздник ~той свадьб сыйлық гүл"),
    ("Красота", "красот салон маникюр стрижк барбер косметик шаштараз"),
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
        elif t == "он" and i + 1 < len(tokens) and (tokens[i + 1] in UNITS or THOUSAND.match(tokens[i + 1])):
            cur += 10; seen = True  # «он» = 10 только внутри числа (иначе это русское «он»)
        elif t == "жүз":
            cur = (cur or 1) * 100 if cur < 10 else cur + 100; seen = True
        elif t == "жарым" and seen:
            cur += 0.5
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
        um = re.match(r"\s*(млн|миллион\w*|тысяч\w*|тыс\.?|мың\w*)|(к|т)(?![а-яa-zәғқңөұүһі])", t[end:])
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
        if re.match(r"\s*(числа|число|го\b|-го|месяц|мес\b|раз|платеж|шт|дн|недел|год|лет"
                    r"|-\s*(і|ы|сі|сы|інде|ында|нде|нда|не|на)\b|күн|ай\b(?!\s*сайын)|айға|айда|айлық|рет|апта|жыл|төлем)", after):
            continue
        if re.match(r"\s*из\b", after) and val < 100:
            continue
        if re.match(r"\s*(" + MONTH_RE + ")", after) and val <= 31:
            continue
        if (re.search(r"(осталось|из|қалды)\s*$", before) or re.match(r"\s*(қалды|ай қалды)", after)) and val < 100:
            continue
        if best is None or val > best:
            best = val
    if best is not None and best < 50:
        best *= 1000  # «четыре с половиной» в разговоре = 4 500 ₸
    return int(round(best)) if best is not None else None


def day_of_month(text):
    t = norm(text)
    m = re.search(r"(\d{1,2})\s*(?:-?го\s*)?(?:числа|число)", t) or \
        re.search(r"(\d{1,2})\s*(?:-\s*(?:і|ы|сі|сы|інде|ында|нде|нда|не|на)\b|күні)", t)
    return int(m.group(1)) if m and 1 <= int(m.group(1)) <= 31 else None


def count_months(text):
    t = norm(text)
    m = re.search(r"(?:на|из)\s*(?<!\d)(\d{1,2})(?!\d)\s*(?:мес|платеж|раз)?", t) or re.search(r"(?<!\d)(\d{1,2})\s*(?:мес|месяц|ай\b|айға|айлық)", t)
    total = int(m.group(1)) if m else None
    m2 = re.search(r"осталось\s*(\d{1,2})", t) or re.search(r"(\d{1,2})\s*(?:ай\s*)?қалды", t) or re.search(r"қалды\s*(\d{1,2})", t)
    left = int(m2.group(1)) if m2 else None
    return total, left


def deadline(text, today):
    t = norm(text)
    m = re.search(r"(?<!\w)(?:к|до)\s*(\d{1,2})\s*(" + MONTH_RE + r")\w*", t) or \
        re.search(r"(\d{1,2})\s*-?\s*(" + MONTH_RE + r")\w*\s*(?:дейін|қарай)", t)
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
            if k.startswith("~"):  # короткое казахское слово: только целым словом (с окончанием)
                mm = re.search(rf"(?<!\w){k[1:]}(?:\w{{0,4}})(?!\w)", t)
                p = mm.start() if mm else -1
            else:
                p = t.find(k)
            if 0 <= p < pos:
                best, pos = name, p
    return best


def strip_noise(text):
    """Название из фразы: «рассрочка телефон 12400 12 месяцев» -> «телефон»."""
    t = norm(text)
    t = re.sub(r"\d[\d\s.,]*\s*(тысяч\w*|тыс\.?|к\b|₸|тг|тенге)?", " ", t)
    for w in ["рассрочка", "рассрочку", "рассрочки", "кредит", "копилка", "копилку", "цель", "коплю", "на", "за", "из",
              "напомни", "напоминай", "каждый", "каждого", "каждое", "ежемесячно", "месяц", "месяцев", "месяца", "мес", "числа", "число", "осталось",
              "платеж", "платежей", "платежа", "оплата", "ежемесячно", "в", "к", "по", "го", "-го", "отложила", "отложил",
              "положила", "положил",
              "бөліп", "төлеу", "төлеуге", "төлеумен", "несие", "несиеге", "жинақ", "мақсат", "жинаймын", "жинау",
              "ай", "айға", "айына", "сайын", "күні", "қалды", "төлем", "төлеймін", "салдым", "қойдым",
              "тенге", "теңге", "дейін", "үшін", "еске", "сал", "салшы", "әр", "айдың", "жұмсадым", "төледім", "алдым",
              "кетті", "сатып", "депозит", "депозита", "депозиту", "депозите", "вклад", "вклада", "вкладе", "салым",
              "открыл", "открыла", "лежит", "под", "годовых", "есть", "мың", "жүз", "жарым", *UNITS, *TENS]:
        t = re.sub(rf"(?<!\w){re.escape(w)}(?!\w)", " ", t)
    for mon in MONTHS:  # «ма» — только «мая/май», иначе пропадут «машина», «магнум»
        t = re.sub(r"(?<!\w)ма[яй](?!\w)" if mon == "ма" else rf"(?<!\w){mon}\w*", " ", t)
    t = re.sub(r"(?<=\w{3})-?(ға|ге|қа|ке)(?!\w)", "", t)  # казахский дательный падеж: «телефонға» -> «телефон»
    t = re.sub(r"\s-[іыа-я]+\b", " ", t)
    t = re.sub(r"[^\w\s-]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def intent(text):
    t = norm(text)
    # «оплатил Plus», «перевела за подписку», «оплатил семья до 5» — клиент сообщает об оплате Qazna
    if re.search(r"(оплатил|оплатила|перев[её]л|перевела|скинул|скинула|төледім|аудардым|я оплатил)", t) and \
            re.search(r"(plus|плюс|подписк|qazna|казна|тариф|семь|жазылым|отбасы|1 ?999|3 ?990|5 ?990)", t) and \
            not re.search(r"(рассрочк|кредит|netflix|интернет|коммунал)", t):
        return "plus_paid"
    if re.fullmatch(r"(вход|войти|сайт|приложение|ссылка|личный кабинет|кіру|қосымша|сілтеме|сайтқа кіру)[.!?]*", t):
        return "login"
    if re.fullmatch(r"(пригласи\w*( в семью)?|(общий|семейный) бюджет|отбасын шақыр\w*|отбасылық бюджет)[.!?]*", t):
        return "fam_invite"
    if re.fullmatch(r"(семья|отбасы)\s*\d{6}", t):
        return "fam_join"
    if re.fullmatch(r"(выйти из семьи|выйти из общего бюджета|отбасыдан шығу)[.!?]*", t):
        return "fam_leave"
    if re.fullmatch(r"((моя )?семья|отбасым|отбасы)[.!?]*", t):
        return "fam_list"
    if re.match(r"^(удали|убери)\w* из семьи|^отбасыдан (өшір|алып таста)", t):
        return "fam_del"
    if re.match(r"^(добав\w* в семью|в семью|отбасыға қос\w*)", t):
        return "fam_add"
    if re.fullmatch(r"((мои )?долги|кто мне должен|кому я должн\w*|қарыздар\w*)[.!?]*", t):
        return "debt_list"
    if re.fullmatch(r"((мои )?подписки|жазылымдар\w*)[.!?]*", t):
        return "sub_list"
    if re.match(r"^(отмени|удали|отключи|убери)\w* подписк|жазылым\w* (өшір|тоқтат)", t):
        return "sub_del"
    if re.fullmatch(r"((мои )?(депозиты|вклады)|депозиттер\w*|салымдар\w*)[.!?]*", t):
        return "dep_list"
    if re.search(r"(депозит|вклад|салым)", t) and money(t) is not None:
        if re.search(r"(снял|сняла|забрал|забрала|вывел|вывела|алдым|шештім|шығардым)", t):
            return "dep_take"
        if re.search(r"(пополн|положил|положила|доложил|доложила|перевел|перевела|отложил|отложила|салдым|қостым|толықтыр)", t):
            return "dep_top"
        return "dep_add"
    if money(t) is not None and re.search(r"(вернул|вернула|вернули|отдал долг|отдала долг|қайтарды|қайтардым)", t):
        return "debt_ret"
    if money(t) is not None and re.search(r"(в долг|одолжил|одолжила|занял|заняла|қарызға|қарыз ал|қарыз бер)", t):
        return "debt_add"
    if money(t) is not None and re.search(r"(подписк|жазылым)", t):
        return "sub_add"
    if t in ("/start", "start", "старт") or re.match(r"^(привет|салем|сәлем|здравствуй|помощь|помоги|что ты умеешь|меню|\?|көмек|мәзір|не істей)", t):
        return "help"
    # название в кавычках присылает форма приложения: слова внутри («кредит», «ремонт») на смысл не влияют
    if re.match(r"(семейная )?копилка «", t):
        return "goal_add"
    if re.search(r"отложил\w* \d+ на «", t):
        return "goal_dep"
    if re.match(r"^(отмена|отмени|удали последн|ошибся|ошиблась|болдырма|жой|қате)", t):
        return "undo"
    if re.search(r"(сколько можно|можно тратить|бюджет на сегодня|на сегодня|хватит ли|до зарплаты|бүгін қанша|қанша жұмса|бүгінге|жалақыға дейін|айлыққа дейін)", t):
        return "today"
    if re.search(r"(отчет|итог|за неделю|неделя\b|куда ушли|есеп|апта|қайда кетті)", t) and money(t) is None:
        return "week"
    if re.search(r"^((мои )?(рассрочки|кредиты)|(бөліп төлеулер|несиелер)\w*)$", t):
        return "inst_list"
    if re.search(r"(кешб|кэшб|cashback|кешбек)", t) and re.search(r"^(удали|убери|сотри|жой)", t):
        return "cb_del"
    if re.search(r"(кешб|кэшб|cashback|кешбек)", t) and "%" in t:
        return "cb_add"
    if re.search(r"(кешб|кэшб|cashback|кешбек|какой картой|какую карту|қай картамен|қай карта)", t):
        return "cb_list"
    if re.search(r"^((мои )?(цели|копилки)|(мақсаттар|жинақтар)\w*)$", t):
        return "goals_list"
    if re.search(r"^((мои )?(платежи|календарь|напоминания)|(төлемдер|күнтізбе)\w*)$", t):
        return "bills_list"
    if re.search(r"(төледім|өтедім|жаптым)", t) and money(t) is None:
        return "paid"
    if re.search(r"(оплатил|оплатила|заплатил|заплатила|погасил|погасила|төледім|өтедім)", t) and re.search(r"(рассрочк|кредит|бөліп төлеу|несие)", t) is None and money(t) is None:
        return "paid"
    if re.search(r"(рассрочк|кредит|бөліп төлеу|несие)", t):
        return "inst_add"
    if re.search(r"(копилк|коплю на|цель\b|накопить|жинаймын|мақсат|жинағым|жинау)", t) and not re.search(r"(отложил|положил|в копилку|салдым|қойдым)", t):
        return "goal_add"
    if re.search(r"(отложил|положил|в копилку|салдым|қойдым|жинаққа)", t):
        return "goal_dep"
    if re.search(r"(зарплат|зп\b|аванс|доход|пришл|получил|получила|премия|стипенди|жалақы|айлық\b|айлығым|табыс|түсті|сыйақы)", t):
        return "income"
    if re.search(r"(напомни|каждый месяц|ежемесячно|еске сал|ай сайын|әр ай)", t):
        return "bill_add"
    # «платёж интернет 5000 15 числа», «коммуналка 20000 каждого 5 числа» — регулярный платёж, а не разовая трата
    if day_of_month(t) and re.search(r"(плат[её]ж|платежи|каждого|ежемесячн|коммуналк|абонплат|төлем)", t):
        return "bill_add"
    if money(t) is not None:
        return "expense"
    return "unknown"


KK_LETTERS = set("әғқңөұүһі")
KK_WORDS = re.compile(r"(?<!\w)(жалақы|салдым|қойдым|жинаймын|есеп|апта|көмек|теңге|айлық|рахмет|бүгін)")


def lang(text):
    """'kk' — казахский, 'ru' — русский, None — не понять (только цифры/латиница): берём язык пользователя."""
    t = norm(text)
    if any(c in KK_LETTERS for c in t) or KK_WORDS.search(t):
        return "kk"
    if re.search(r"[а-я]{3,}", t):
        return "ru"
    return None
