"""Что человек имеет в виду в названии копилки: «пс5», «плойка», «зы5» → PlayStation 5 и её картинка.

Порядок строк важен: частное раньше общего («ремонт квартиры» — ремонт, «Турция» — раньше «отпуска»).
Картинка берётся из brand/goals/<ключ>.webp; пока её нет — показываем значок. Нарисовали файл — подхватится сам.
Слова — это начала слов («велосипед» ловит «велосипеда»); «=» в начале — только целое слово.
"""
import difflib
import os
import re

ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "brand", "goals")

TABLE = [
    # техника и игры
    ("tv", "📺", "телевизор =тв =tv телик теледидар проектор кинотеатр"),
    ("console", "🎮", "плейстейш плейстешн плэйстейш плейстейн playstation плойк сонька =сони =sony приставк иксбокс икс-бокс xbox хбокс"),
    ("switch", "🎮", "нинтендо nintendo свитч =switch стимдек steam"),
    ("iphone", "📱", "айфон iphone ифон афон"),
    ("headphones", "🎧", "наушник airpods эйрподс аирподс құлаққап колонк"),
    ("watch", "⌚", "часы часов apple-watch эпл-вотч smart-watch смарт-часы =сағат ролекс rolex"),
    ("phone", "📱", "телефон смартфон самсунг samsung галакси galaxy xiaomi сяоми ксиоми redmi редми pixel пиксель huawei хуавей honor"),
    ("laptop", "💻", "ноут макбук macbook компьютер комп =пк =pc =мак ipad айпад планшет видеокарт монитор ноутбук"),
    ("camera", "📷", "фотоаппарат фотик камер gopro гопро canon объектив =дрон квадрокоптер"),
    ("appliance", "🧺", "холодильник стирал стиральн посудомо пылесос кондиционер кондер микроволнов духовк dyson дайсон тоңазытқыш кір-жуғыш техник"),
    # страны и поездки
    ("turkey", "🇹🇷", "турци туреци стамбул анталь анталия алань түркия turkey istanbul каппадоки бодрум"),
    ("uae", "🇦🇪", "оаэ дубай дубаи эмират абу-даби dubai"),
    ("thailand", "🇹🇭", "таиланд тайланд =тай пхукет бангкок паттай самуи thai phuket"),
    ("georgia", "🇬🇪", "грузи батуми тбилиси"),
    ("egypt", "🇪🇬", "егип мысыр шарм хургад"),
    ("japan", "🇯🇵", "япони жапони токио киото japan"),
    ("korea", "🇰🇷", "корея кореи корею сеул korea"),
    ("china", "🇨🇳", "китай пекин шанха қытай гуанчжоу хайнань china"),
    ("italy", "🇮🇹", "итали =рим =риме венеци милан italy"),
    ("france", "🇫🇷", "франци париж paris диснейленд"),
    ("maldives", "🏝️", "мальдив maldives"),
    ("bali", "🌴", "=бали индонези bali"),
    ("vietnam", "🇻🇳", "вьетнам нячанг фукуок дананг"),
    ("usa", "🇺🇸", "=сша америк нью-йорк лос-анджелес майами =usa"),
    ("uk", "🇬🇧", "англи лондон британи великобритани london"),
    ("umrah", "🕋", "умра хадж мекк медин қажылық =қажы"),
    ("kz", "🏔️", "бурабай боров алаколь алакөл балхаш чарын шымбулак медеу каинды кольсай"),
    # дом, транспорт
    ("repair", "🛠️", "ремонт жөндеу"),
    ("furniture", "🛋️", "мебель диван кроват матрас шкаф кухн жиһаз =стол =кресло"),
    ("moto", "🏍️", "мотоцикл =мото мопед скутер"),
    ("bike", "🚲", "велосипед велик велик самокат"),
    ("car", "🚗", "машин =авто автомоб тачк тачил көлік toyota тойот камри camry бмв bmw мерс mercedes лексус lexus хендай hyundai киа =kia шевроле кобальт =джип tesla тесла прадо крузак =лада =права шины"),
    ("home", "🏠", "квартир ипотек жиль =үй =дом =дома =домик пәтер баспана первоначальн отбасы-банк =дача =дачу =участок"),
    # жизнь
    ("wedding", "💍", "свадьб =той =тойға үйлену қыз-ұзату кыз-узату беташар кольц помолвк"),
    ("birthday", "🎂", "=др день-рожд юбиле туған-күн тусау"),
    ("jewelry", "💎", "золот украшен серьг серёжк браслет цепочк алтын бриллиант"),
    ("baby", "🍼", "ребён ребен детск детей =детям малыш =бала =балам =балаға коляск роды садик балабақша"),
    ("health", "🦷", "зубы зубн =зуб лечен операц здоров брекет виниры стоматолог денсаулық тіс емдел"),
    ("beauty", "💄", "косметик космето салон парфюм =духи духов маникюр"),
    ("fitness", "🏋️", "спортзал =зал фитнес абонемент тренаж"),
    ("clothes", "👟", "кроссов одежд обув куртк пуховик шуба шубу =пальто платье =костюм сумк киім nike найк jordan джордан"),
    ("study", "🎓", "учёб учеб универ курсы =курс оқу образован контракт магистр ielts =ент репетитор автошкол"),
    ("pet", "🐶", "собак щен =кот =кота =кошка кошку котён котен =пёс =пес питом мысық"),
    ("concert", "🎫", "концерт фестивал билет-на-концерт"),
    ("music", "🎸", "гитар пианин синтезатор домбыр"),
    ("business", "💼", "бизнес стартап =дело кәсіп =ип"),
    ("reserve", "🛟", "подушк запас резерв чёрный-день черный-день на-всякий қор"),
    ("debt", "🧾", "=долг =долги =долга =қарыз закрыть-кредит =кредит"),
    ("gift", "🎁", "подар сыйлық =маме =папе новый-год жаңа-жыл"),
    ("plane", "✈️", "самол билет перел =авиа авиабилет =виза =визу загран"),
    ("beach", "🏖️", "путешеств отпуск отдых поездк =тур =море =моря пляж саяхат демалыс каникул"),
]


def _norm(s):
    return re.sub(r"\s+", " ", str(s or "").lower().replace("ё", "е")).strip()


def _rx(words):
    parts = []
    for w in _norm(words).split():
        whole, w = w.startswith("="), w.lstrip("=")
        parts.append(re.escape(w).replace(r"\-", r"[\s-]?") + (r"(?!\w)" if whole else ""))
    return re.compile(r"(?<!\w)(?:" + "|".join(parts) + ")")


RULES = [(k, e, _rx(w)) for k, e, w in TABLE]
EMOJI = {k: e for k, e, _ in TABLE}
# слова для поиска опечаток: «велосепед», «плейстешен», «квортира»
FUZZY = {w: k for k, _, ws in TABLE for w in _norm(ws).replace("=", "").split() if len(w) >= 5 and "-" not in w}

PS = re.compile(r"(?<!\w)(?:пс|ps|зы|плейстейш\w*|плейстешн|плэйстейш\w*|playstation|плойк\w*|сонька|сони|sony)(?:\s?(?:пс|ps))?[\s-]?([345])?(?:\s?(pro|про|slim|слим))?(?!\w)")
XBOX = re.compile(r"(?<!\w)(?:xbox|хбокс|икс-?\s?бокс)(?!\w)")


def _ps(n):
    """«пс5», «ps 5 pro», «зы5» (забыли сменить раскладку), просто «пс» → PlayStation."""
    m = PS.search(n)
    if not m or (m.group(0).startswith("зы") and not m.group(1)):
        return None
    if m.group(0).split()[0] in ("сони", "sony") and not m.group(1):  # Sony — это и телевизор, и камера
        return None
    return " ".join(["PlayStation"] + ([m.group(1)] if m.group(1) else [])
                    + ([{"pro": "Pro", "про": "Pro"}.get(m.group(2), "Slim")] if m.group(2) else []))


def understand(name):
    """{'key','emoji','art','title'}: art — есть ли картинка, title — понятное имя (или None, если менять не нужно)."""
    n = _norm(name)
    key = title = None
    title = _ps(n)
    if title:
        key = "console"
    else:
        key = next((k for k, _, rx in RULES if rx.search(n)), None)
        if XBOX.fullmatch(n):
            title = "Xbox"
    if not key:
        for w in re.findall(r"\w{5,}", n):
            hit = difflib.get_close_matches(w, FUZZY, 1, 0.8)
            if hit:
                key = FUZZY[hit[0]]
                if key == "console" and hit[0].startswith(("пл", "play")):
                    title = "PlayStation"
                break
    art = key if key and os.path.exists(os.path.join(ART, key + ".webp")) else ""
    return {"key": key or "", "emoji": EMOJI.get(key, "🎯"), "art": art, "title": title}


def png(name):
    """Путь к PNG картинки для карточки WhatsApp (cairo не читает webp) или None."""
    k = understand(name)["art"]
    p = os.path.join(ART, "png", k + ".png")
    return p if k and os.path.exists(p) else None


def same(a, b):
    """Одна и та же цель, названная по-разному: «пс5» и «PlayStation 5»."""
    ka, kb = understand(a), understand(b)
    return 2 if ka["title"] and ka["title"] == (kb["title"] or b) else 1 if ka["key"] and ka["key"] == kb["key"] else 0
