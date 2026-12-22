"""Сценарий-тест: месяц жизни пользователя. Запуск: python3 test_assistant.py"""
import os
import re
import tempfile
from datetime import datetime, timedelta

import nlu
from assistant import Assistant
from store import Store


def check(cond, msg):
    assert cond, msg
    print("ok ", msg)


def test_nlu():
    check(nlu.money("Потратила четыре с половиной на продукты") == 4500, "сумма словами")
    check(nlu.money("кофе 1 200") == 1200, "сумма с пробелом")
    check(nlu.money("такси 2,5к") == 2500, "сумма с «к»")
    check(nlu.money("зарплата 350 000") == 350000, "зарплата")
    check(nlu.money("рассрочка телефон 12400 из 12 осталось 3 21 числа") == 12400, "платёж рассрочки")
    check(nlu.count_months("рассрочка телефон 12400 из 12 осталось 3") == (12, 3), "месяцы рассрочки")
    check(nlu.money("копилка iphone 500000 к 1 марта") == 500000, "цель не путает «к 1 марта»")
    check(nlu.intent("сколько можно тратить сегодня") == "today", "вопрос о бюджете")
    check(nlu.intent("отложила 16000 на iphone") == "goal_dep", "пополнение копилки")
    check(nlu.intent("оплатила телефон") == "paid", "отметка оплаты")
    check(nlu.category("такси домой 2000") == "Транспорт", "категория такси")


def test_month():
    tmp = tempfile.mkdtemp()
    a = Assistant(Store(os.path.join(tmp, "t.sqlite3")), out_dir=os.path.join(tmp, "img"))
    u = "77010000000"
    t0 = datetime(2026, 12, 10, 9, 0)
    say = lambda txt, t: a.handle(u, txt, t)
    r = say("привет", t0)
    check(any("image" in x for x in r), "приветствие с картинкой")
    r = say("зарплата 350000, 10 числа", t0)
    check("10 числа" in r[0]["text"], "день зарплаты запомнен")
    say("рассрочка телефон 12400 из 12 осталось 3, 21 числа", t0)
    say("напомни садик 25000 24 числа", t0)
    say("копилка iPhone 500000 к 1 марта", t0)
    for d in range(10):
        t = t0 + timedelta(days=d, hours=3)
        say("продукты 6500", t)
        say("такси 2000", t)
        if d % 3 == 0:
            say("кафе 4800", t)
    t = t0 + timedelta(days=10, hours=4)
    b = a.budget(u, t)
    check(b["obl_sum"] == 37400, f"обязательные платежи до зарплаты: {b['obl_sum']}")
    rem = a.reminders(u, datetime(2026, 12, 19, 10))
    check(any("телефон" in (x.get("text") or x.get("caption")).lower() and "image" in x for x in rem), "напоминание за 2 дня")
    check(a.reminders(u, datetime(2026, 12, 19, 11)) == [], "напоминание не повторяется")
    r = say("оплатила телефон", datetime(2026, 12, 21, 12))
    check("Осталось 2 из 12" in r[0]["text"], "оплата рассрочки отмечена")
    r = say("отложила 16000 на iphone", datetime(2026, 12, 21, 13))
    check("3%" in r[0]["text"], "копилка пополнена")
    for q in ("сколько можно тратить", "отчёт", "рассрочки", "цели", "платежи"):
        r = say(q, datetime(2026, 12, 21, 14))
        check(r and ("image" in r[0] or "text" in r[0]), f"ответ на «{q}»")
    r = say("отмена", datetime(2026, 12, 21, 15))
    check("Удалил" in r[0]["text"], "отмена последней записи")
    st = a.state(u, datetime(2026, 12, 21, 15))
    check(st["goals"] and st["installments"], "данные для приложения")
    return a, u


def test_kazakh():
    """Тот же месяц, но пользователь пишет по-казахски."""
    tmp = tempfile.mkdtemp()
    a = Assistant(Store(os.path.join(tmp, "t.sqlite3")), out_dir=os.path.join(tmp, "img"))
    u = "77020000000"
    t0 = datetime(2026, 12, 10, 9, 0)
    say = lambda txt, t: a.handle(u, txt, t)
    check(nlu.money("төрт мың бес жүз дүкенге") == 4500, "казахская сумма словами")
    check(nlu.money("екі жарым мың кофе") == 2500, "«жарым» = половина")
    check(nlu.intent("он пришёл домой") == "unknown", "русское «он» не число")
    say("сәлем", t0)
    r = say("жалақы 350000, 10-ы", t0)
    check("жалақы күні" in r[0]["text"] and "*10*" in r[0]["text"], "казахская зарплата и день, ответ по-казахски")
    say("телефон бөліп төлеу 12400 ай сайын 21-і, 12 айға, 3 ай қалды", t0)
    say("балабақша 25000 әр айдың 24-і еске сал", t0)
    say("iPhone-ға жинаймын 500000 1 наурызға дейін", t0)
    r = say("Азық түлікке 4500 тенге жұмсадым", t0 + timedelta(hours=2))
    check(r[0]["text"].startswith("Жаздым: *Азық-түлік"), "трата: ответ по-казахски")
    check(a.s.last_tx(u) and a.s.last_tx(u)["amount"] == 4500 and a.s.last_tx(u)["category"] == "Продукты", "казахская трата записана")
    b = a.budget(u, t0 + timedelta(hours=3))
    check(b["obl_sum"] == 37400, f"казахские обязательные платежи: {b['obl_sum']}")
    r = say("телефон төледім", datetime(2026, 12, 21, 12))
    check("2 / 12" in r[0]["text"] and "төлемі белгіленді" in r[0]["text"], "казахская оплата рассрочки")
    r = say("iPhone-ға 16000 салдым", datetime(2026, 12, 21, 13))
    check("3%" in r[0]["text"] and "жинағында" in r[0]["text"], "казахское пополнение копилки")
    rem = a.reminders(u, datetime(2026, 12, 22, 9))
    check(rem and "төлемі" in rem[0]["caption"], "напоминание по-казахски")
    r = say("продукты 1000", datetime(2026, 12, 21, 15))
    check(r[0]["text"].startswith("Записал"), "переход обратно на русский")
    for q in ("бүгін қанша жұмсауға болады", "апталық есеп", "бөліп төлеулерім", "мақсаттарым", "төлемдерім"):
        r = say(q, datetime(2026, 12, 21, 14))
        check(r and ("image" in r[0] or "text" in r[0]), f"ответ на «{q}»")


def test_login_and_pay():
    """WhatsApp ↔ приложение: вход по личной ссылке, номер не виден, оплаты Apple Pay, закрытый API."""
    import json
    import threading
    import urllib.error
    import urllib.request
    tmp = tempfile.mkdtemp()
    import server
    server.A = Assistant(Store(os.path.join(tmp, "s.sqlite3")), out_dir=os.path.join(tmp, "img"))
    srv = server.ThreadingHTTPServer(("127.0.0.1", 0), server.H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"

    def call(path, body=None, token=None):
        req = urllib.request.Request(base + path, data=None if body is None else json.dumps(body).encode(),
                                     headers={"Authorization": f"Bearer {token}"} if token else {})
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    a, u = server.A, "77011234567"
    a.handle(u, "привет", datetime(2026, 12, 10, 9), name="Айгерим")
    check(a.s.user(u)["name"] == "Айгерим", "имя взято из профиля WhatsApp")
    r = a.handle(u, "вход", datetime(2026, 12, 10, 9, 5))
    link = r[0]["text"].split("\n")[1]
    check("/app/?t=" in link and u not in link, "личная ссылка без номера")
    tok = link.split("t=")[1]
    check(a.handle(u, "кіру", datetime(2026, 12, 10, 9, 6))[0]["text"].startswith("Қосымшаға"), "ссылка по-казахски")

    check(call(f"/api/state?user={u}")[0] == 401, "по номеру без входа данные не открываются")
    check(call("/api/msg", {"user": u, "text": "кофе 900"})[0] == 401, "от чужого имени не записать")
    code, st = call("/api/state", token=tok)
    check(code == 200 and st["name"] == "Айгерим" and st["whatsapp"] and u not in json.dumps(st, ensure_ascii=False),
          "приложение по ссылке: имя есть, номера нет")
    code, st = call("/api/profile", {"name": "  Айгерим  С. ", "avatar": {"id": 3, "skin": 2, "glasses": 1, "acc": 99}}, tok)
    check(st["name"] == "Айгерим С." and st["profile"] == {"id": 3, "skin": 2, "glasses": 1}, "имя и аватар сохранены, мусор отброшен")
    check(call("/api/msg", {"text": "продукты 4500"}, tok)[1]["replies"][0]["text"].startswith("Записал"), "трата из приложения")

    code, k = call("/api/paykey", {}, tok)
    key_url = k["url"]
    check(code == 200 and "/api/pay?key=" in key_url and u not in key_url, "ключ Apple Pay выдан")
    pay = key_url.split(base)[-1] if key_url.startswith(base) else "/api/pay?key=" + key_url.split("key=")[1]
    code, r = call(pay, {"amount": "4 590,00 ₸", "merchant": "MAGNUM CASH&CARRY"})
    check(code == 200 and "Продукты" in r["text"] and "MAGNUM" in r["text"], "оплата Apple Pay записана с категорией")
    last = a.s.last_tx(u)
    check(last["amount"] == 4590 and last["category"] == "Продукты" and "Apple Pay" in last["note"], "оплата в базе")
    check(call(pay, {"amount": "₸1,250.50", "merchant": "Starbucks"})[0] == 200 and a.s.last_tx(u)["amount"] == 1250.5, "сумма в формате 1,250.50")
    check(call("/api/pay?key=wrong", {"amount": 100})[0] == 403, "чужой ключ отклонён")
    check(call(pay, {"amount": "abc"})[0] == 400, "пустая сумма отклонена")
    call("/api/paykey", {}, tok)
    check(call(pay, {"amount": 100})[0] == 403, "старый ключ перестаёт работать после замены")
    check(server.parse_amount("12 400") == 12400 and server.parse_amount("1.234,5") == 1234.5, "разбор сумм")
    code, st = call("/api/state?user=demo")
    check(code == 200, "демо открыто без входа")
    srv.shutdown()


def make_receipt(path):
    """Синтетический чек, как из кассы: проверяем распознавание фото."""
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 30)
    lines = ['ТОО "MAGNUM CASH&CARRY"', "БИН 123456789012", "Кассовый чек 18.12.2026 14:32",
             "Молоко 2,5%      1 x 690,00", "Хлеб             1 x 250,00", "Курица           1 x 3 650,00",
             "------------------------------", "ИТОГО:              4 590,00", "Наличные/Карта:     4 590,00", "Спасибо за покупку!"]
    im = Image.new("RGB", (640, 60 + 44 * len(lines)), "white")
    d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        d.text((24, 24 + 44 * i), l, fill="black", font=f)
    im.save(path)


def make_statement(path):
    """Синтетическая выписка в формате Kaspi Gold (PDF)."""
    import cairo
    rows = ["Выписка по Kaspi Gold за период с 01.11.26 по 30.11.26",
            "Дата        Сумма            Операция      Детали",
            "03.11.26    - 4 990,00 ₸     Покупка       NETFLIX.COM",
            "05.11.26    - 12 300,00 ₸    Покупка       MAGNUM CASH&CARRY",
            "07.11.26    + 350 000,00 ₸   Пополнение    Зарплата",
            "09.11.26    - 20 000,00 ₸    Перевод       Ерлан Б.",
            "12.11.26    - 1 800,00 ₸     Покупка       YANDEX.GO"]
    sf = cairo.PDFSurface(path, 700, 400)
    c = cairo.Context(sf)
    c.select_font_face("DejaVu Sans Mono")
    c.set_font_size(11)
    for i, r in enumerate(rows):
        c.move_to(30, 40 + 22 * i)
        c.show_text(r)
    sf.finish()


def test_family_subs_debts_files():
    tmp = tempfile.mkdtemp()
    a = Assistant(Store(os.path.join(tmp, "f.sqlite3")), out_dir=os.path.join(tmp, "img"))
    me, wife = "77010000001", "77010000002"
    t0 = datetime(2026, 12, 10, 9)
    say = lambda txt, t=t0, who=me, name=None: a.handle(who, txt, t, name=name)
    say("привет", name="Ерлан")
    say("зарплата 300000, 10 числа")
    base = a.budget(me, t0)["income"]
    r = say("добавь в семью Тимур сын")
    check("Тимур" in r[0]["text"], "в семью добавлен сын")
    r = say("добавь в семью Мама доход 120000, 5 числа")
    check(a.budget(me, t0)["income"] == base + 120000, "доход мамы в общем бюджете")
    r = say("кроссовки 25000 для Тимура", t0 + timedelta(hours=1))
    check(a.s.last_tx(me)["member"] == "Тимур" and "Тимур" in r[0]["text"], "трата на сына подписана")
    r = say("фото чека для сына... шучу: сыну секция 15000", t0 + timedelta(hours=2))
    check(a.s.last_tx(me)["member"] == "Тимур", "трата «сыну» по слову-родству")
    fam = a.family(me, t0 + timedelta(hours=3))
    check(next(p for p in fam["people"] if p["name"] == "Тимур")["spent"] == 40000, "траты по человеку")
    check("Тимур" in say("семья")[0]["text"], "список семьи")

    # общий бюджет с другим номером
    code = re.search(r"\*(\d{6})\*", say("пригласить в семью")[0]["text"]).group(1)
    a.handle(wife, "привет", t0, name="Айгерим")
    a.handle(wife, "такси 1500", t0)
    r = a.handle(wife, f"семья {code}", t0 + timedelta(hours=4))
    check("общий бюджет" in r[0]["text"], "второй номер подключён к семье")
    a.handle(wife, "продукты 8000", t0 + timedelta(hours=5))
    last = a.s.last_tx(me)
    check(last["amount"] == 8000 and last["member"] == "Айгерим", "трата жены попала в общий бюджет с подписью")
    check(a.s.q("select count(*) c from tx where user=?", wife)[0]["c"] == 0, "личные записи жены перенесены")
    check(a.state(wife)["name"] == "Айгерим" and a.state(wife)["family"]["shared"], "приложение жены видит семью")
    check(a.recipients(me) == [me, wife], "напоминания идут обоим")
    check(a.reminders(wife, t0) == [], "у жены нет отдельных напоминаний")

    # подписки
    r = say("подписка Netflix 4990 15 числа")
    check("4 990" in r[0]["text"] and "59 880" in r[0]["text"], "подписка и сумма за год")
    check("Netflix" in say("мои подписки")[0]["text"], "список подписок")
    rem = a.reminders(me, datetime(2026, 12, 13, 9))
    check(any("Netflix" in x["caption"] for x in rem), "напоминание о подписке за 2 дня")
    for m in ("2026-09-03", "2026-10-03", "2026-11-03"):
        a.s.add_tx(me, datetime.fromisoformat(m + "T10:00"), 2990, "exp", "Развлечения", "Spotify (Apple Pay)")
    cand = a.sub_candidates(me, t0)
    check(any(c["name"].lower() == "spotify" for c in cand), "найдена повторяющаяся подписка")
    check("Убрал" in say("отключи подписку netflix")[0]["text"] and not a.subs(me), "подписка отключена")

    # долги
    r = say("дал в долг Ерлану 20000 до 25 числа")
    check("Ерлан" in r[0]["text"] and "должен вам" in r[0]["text"], "мне должны")
    r = say("занял у Айгуль 15000")
    check("вы должны" in r[0]["text"] and "Айгуль" in r[0]["text"], "я должен")
    r = say("Ерлан вернул 5000")
    check("Осталось 15 000" in r[0]["text"], "частичный возврат")
    r = say("вернул Айгуль 15000")
    check("закрыт" in r[0]["text"], "свой долг закрыт")
    check("Ерлан: 15 000" in say("мои долги")[0]["text"], "список долгов")
    rem = a.reminders(me, datetime(2026, 12, 24, 9))
    check(any("Ерлан" in (x.get("text") or "") for x in rem), "напоминание о долге накануне")
    check(nlu.intent("Ерланға 20000 қарызға бердім") == "debt_add", "долг по-казахски")

    # чек и выписка
    img, pdf = os.path.join(tmp, "r.png"), os.path.join(tmp, "s.pdf")
    make_receipt(img)
    r = a.handle_file(me, img, "image/jpeg", datetime(2026, 12, 18, 15))
    t = a.s.last_tx(me)
    check(t["amount"] == 4590 and t["category"] == "Продукты" and "MAGNUM" in t["note"].upper(), f"фото чека распознано: {t['amount']} {t['note']}")
    check(r[0]["text"].startswith("По чеку"), "ответ по чеку")
    make_statement(pdf)
    r = a.handle_file(me, pdf, "application/pdf", t0)
    check("4 списаний" in r[0]["text"] and "новых записал 4" in r[0]["text"], "выписка Kaspi: 4 списания")
    r = a.handle_file(me, pdf, "application/pdf", t0)
    check("новых записал 0" in r[0]["text"], "повторная выписка без дублей")
    check(any(c["name"].lower() == "netflix" for c in a.sub_candidates(me, t0)), "Netflix из выписки предложен как подписка")



def test_cashback_jars_banks_offline():
    import receipt, tempfile, json, threading, urllib.request
    a = Assistant(Store(tempfile.mktemp()))
    me, now = "app-cb", datetime(2026, 12, 21, 12)
    a.handle(me, "зарплата 400000, 10 числа", now)
    a.handle(me, "добавь в семью Ерлан муж", now)
    check(nlu.strip_noise("копилка машина 3000000 к 1 мая") == "машина", "«машина» — не месяц «мая»")
    r = a.handle(me, "семейная копилка отпуск 600000 к 1 июня", now)
    check("семейную копилку *Отпуск*" in r[0].get("text", r[0].get("caption")), "семейная копилка создана")
    a.handle(me, "Ерлан отложил 50000 на отпуск", now)
    a.handle(me, "отложила 30000 на отпуск", now)
    st = a.state(me, now)
    check({b["name"]: b["sum"] for b in st["family"]["goals"][0]["by"]} == {"Ерлан": 50000, "Я": 30000}, "вклады в копилку по людям")
    r = a.handle(me, "кешбэк Freedom такси 10%, кафе 5%, всё остальное 1%", now)
    check("Транспорт 10%" in r[0]["text"] and "Все покупки 1%" in r[0]["text"], "кешбэк Freedom записан")
    a.handle(me, "кешбэк Halyk постоянно на все 1,5%", now)
    check(a.cb_best(me, now, "Одежда")["bank"] == "Halyk", "1,5% на всё — Halyk лучше для одежды")
    r = a.handle(me, "такси 2000", now)
    check("Freedom* — 10%" in r[0]["text"], "подсказка по кешбэку после траты")
    check("Freedom" in a.handle(me, "какой картой платить в кафе", now)[0]["text"], "какой картой платить")
    check(nlu.category("какой картой платить") != "Подарки", "«какой» — не «той»")
    rem = a.reminders(me, datetime(2027, 1, 1, 10))
    check(any("кешбэк" in (x.get("text") or "").lower() for x in rem), "1-го числа — напомнить обновить кешбэк")

    halyk = """АО Народный Банк Казахстана (Halyk Bank)
05.12.2024  06.12.2024  Оплата  SMALL ALMATY KZ          -3 450,00    KZT
06.12.2024  07.12.2024  Зачисление заработной платы      400 000,00   KZT
07.12.2024  08.12.2024  Оплата  YANDEX.GO                -1 890,00    KZT"""
    rows = receipt.parse_statement(halyk)
    check([(x["bank"], x["amount"]) for x in rows] == [("Halyk", 3450), ("Halyk", 1890)], "выписка Halyk: только списания")
    freedom = "Freedom Bank\nДата;Описание;Сумма;Валюта\n10.12.2024 14:22;Покупка STARBUCKS;-2 100,00;KZT\n11.12.2024 09:01;Кешбэк за ноябрь;+1 250,00;KZT\n12.12.2024 18:40;Перевод между своими счетами;-50 000,00;KZT"
    rows = receipt.parse_statement(freedom)
    check(len(rows) == 1 and rows[0]["amount"] == 2100, "CSV Freedom: кешбэк и свои переводы пропущены")
    p = tempfile.mktemp(suffix=".csv"); open(p, "w").write(freedom)
    r = a.handle_file(me, p, "text/csv", now)
    check("Выписка Freedom" in r[0]["text"], "CSV-выписка принята")

    # офлайн: повтор с тем же cid не задваивает, ts ставит время записи
    import server
    server.A = a
    srv = server.ThreadingHTTPServer(("127.0.0.1", 0), server.H) if hasattr(server, "H") else None
    if srv:
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{srv.server_port}/api/msg"
        ts = (datetime.now() - timedelta(hours=3)).replace(microsecond=0)
        body = json.dumps({"user": me, "text": "хлеб 350", "cid": "abc123", "ts": ts.isoformat()}).encode()
        for _ in range(2):
            urllib.request.urlopen(urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}))
        n = a.s.q("select count(*) c, max(ts) t from tx where user=? and amount=350", me)[0]
        check(n["c"] == 1 and n["t"].startswith(ts.isoformat()[:16]), "офлайн-запись: без дублей и со своим временем")
        srv.shutdown()


def test_social():
    d = tempfile.mkdtemp()
    a = Assistant(Store(os.path.join(d, "s.db")), d)
    u1, t1 = a.signup("Алия")
    assert a.s.token_user(t1, "app") == u1
    u2, _ = a.signup("Ерлан", a.ref_code(u1).lower())
    for x in ["продукты 4500", "такси 1200"]:
        a.handle(u2, x)
    a.handle(u2, "кафе 3000")
    assert a.state(u1)["invite"]["joined"] == 0  # записи друга не дают награду — только его оплата
    before = a.s.user(u1)["plus_until"]
    a.activate_plus(a.ref_code(u2), 30)
    s1 = a.state(u1)
    assert s1["invite"]["joined"] == 1 and s1["invite"]["plus_until"] > before
    assert any("неделя Plus" in m["text"] for m in a.take_inbox(u1)) and not a.take_inbox(u1)
    a.activate_plus(a.ref_code(u2), 30)  # повторная оплата друга награду не повторяет
    assert a.s.user(u1)["plus_until"] == s1["invite"]["plus_until"]
    assert a.state(u2)["streak"] == 1 and a.state(u2)["badges"][0]["got"]
    a.set_prefs(u1, {"bills": False, "channel": "bad", "x": True})
    assert a.prefs(u1)["bills"] is False and a.prefs(u1)["channel"] == "app"
    from social import clean_phone
    assert clean_phone("8 (701) 123-45-67") == "77011234567" and clean_phone("123") is None
    out = a.handle("77011234567", "привязать " + a.ref_code(u1))
    assert "привязан" in out[0]["text"] and a.s.user("77011234567")["household"] == u1
    print("ok  регистрация, приглашения, рассылки, привязка WhatsApp")


def test_goal_names():
    import goals
    for n in ("пс5", "ПС 5", "ps5", "зы5", "playstation 5"):
        assert goals.understand(n)["title"] == "PlayStation 5" and goals.understand(n)["art"] == "console", n
    for n, k in {"плойка": "console", "велосепед": "bike", "квортира": "home", "ремонт квартиры": "repair", "стиральная машина": "appliance",
                 "Кореяға саяхат": "korea", "sony телевизор": "tv", "айфон 16": "iphone", "шарм эль шейх": "egypt", "балкон": "", "психолог": "", "мечта": ""}.items():
        assert goals.understand(n)["key"] == k, (n, goals.understand(n))
    a = Assistant(Store(os.path.join(tempfile.mkdtemp(), "g.db")), tempfile.mkdtemp())
    now = datetime(2026, 12, 22, 12)
    u = "77010000099"
    last = lambda: a.s.q("select * from goals where user=? order by id desc limit 1", u)[0]
    a.s.touch(u) if hasattr(a.s, "touch") else a.handle(u, "привет", now)
    for text, name, target in [("копилка пс 5 300 000", "PlayStation 5", 300000), ("хочу накопить на пс5 350000", "PlayStation 5", 350000),
                               ("копилка «iPhone 16» 600000 к 1 марта", "iPhone 16", 600000), ("копилка «Кредит за ремонт» 90000", "Кредит за ремонт", 90000),
                               ("копилка «зы5» 280000", "PlayStation 5", 280000), ("копилка iPhone 500000 к 1 марта", "iPhone", 500000)]:
        a.s.x("delete from goals where user=?", u)
        out = a.handle(u, text, now)
        g = last()
        assert (g["name"], g["target"]) == (name, target), (text, dict(g), out)
    a.s.x("delete from goals where user=?", u)
    a.handle(u, "копилка отпуск 400000", now); a.s.x("insert into goals(user,name,target,saved) values(?,?,?,0)", u, "PlayStation 5", 300000)
    a.handle(u, "отложил 10000 на пс5", now); a.handle(u, "отложил 5 000 на плойку", now); a.handle(u, "отложил 7000 на «Отпуск»", now)
    got = {g["name"]: g["saved"] for g in a.s.q("select * from goals where user=?", u)}
    assert got == {"Отпуск": 7000, "PlayStation 5": 15000}, got
    print("ok  копилки: «пс5», опечатки, картинки, пополнение по-разному названной цели")


if __name__ == "__main__":
    test_goal_names()
    test_nlu()
    test_month()
    test_kazakh()
    test_login_and_pay()
    test_family_subs_debts_files()
    test_cashback_jars_banks_offline()
    test_social()
    print("\nВсе проверки пройдены.")
