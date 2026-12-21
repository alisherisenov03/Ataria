"""Сценарий-тест: месяц жизни пользователя. Запуск: python3 test_assistant.py"""
import os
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


if __name__ == "__main__":
    test_nlu()
    test_month()
    test_kazakh()
    test_login_and_pay()
    print("\nВсе проверки пройдены.")
