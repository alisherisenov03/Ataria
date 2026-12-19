"""Ядро тренажёра «Жолдас»: вопросы, прогресс, подписки. Без внешних зависимостей (stdlib + sqlite).

Каналы (telegram_bot.py, whatsapp_webhook.py) вызывают только функции этого модуля:
    handle(user_id, text) -> list[Reply]
Reply — что отправить: текст, кнопки (≤3) и/или видео-разбор.
"""
import json
import os
import random
import sqlite3
import time
from dataclasses import dataclass, field

HERE = os.path.dirname(os.path.abspath(__file__))
QUESTIONS = os.environ.get("JOLDAS_QUESTIONS", os.path.join(HERE, "..", "content", "questions.json"))
DB = os.environ.get("JOLDAS_DB", os.path.join(HERE, "joldas.sqlite3"))
FREE_LIMIT = int(os.environ.get("JOLDAS_FREE", "20"))     # бесплатных вопросов
PRICE = 1000
LETTERS = "АБВ"


@dataclass
class Reply:
    text: str
    buttons: list = field(default_factory=list)   # подписи кнопок (≤3, ≤20 символов для WhatsApp)
    video: str = ""                                 # имя файла видео-разбора


def load_questions():
    with open(QUESTIONS, encoding="utf-8") as f:
        return json.load(f)["questions"]


Q = load_questions()
QBY = {q["id"]: q for q in Q}


def db():
    c = sqlite3.connect(DB)
    c.execute("""create table if not exists users(
        id text primary key, answered int default 0, correct int default 0,
        paid_until real default 0, current int, mistakes text default '[]', created real)""")
    c.execute("create table if not exists answers(user text, qid int, ok int, ts real)")
    return c


def get_user(c, uid):
    r = c.execute("select id, answered, correct, paid_until, current, mistakes from users where id=?", (uid,)).fetchone()
    if not r:
        c.execute("insert into users(id, created) values(?, ?)", (uid, time.time()))
        c.commit()
        return get_user(c, uid)
    return {"id": r[0], "answered": r[1], "correct": r[2], "paid_until": r[3], "current": r[4], "mistakes": json.loads(r[5])}


def save_user(c, u):
    c.execute("update users set answered=?, correct=?, paid_until=?, current=?, mistakes=? where id=?",
              (u["answered"], u["correct"], u["paid_until"], u["current"], json.dumps(u["mistakes"]), u["id"]))
    c.commit()


def has_access(u):
    return u["answered"] < FREE_LIMIT or u["paid_until"] > time.time()


def grant(uid, days=30):
    """Открыть доступ после оплаты (вызывает админ: /grant <id> 30)."""
    c = db()
    u = get_user(c, uid)
    u["paid_until"] = max(time.time(), u["paid_until"]) + days * 86400
    save_user(c, u)
    return u["paid_until"]


def next_question(c, u):
    """Сначала ошибки, которым пора на повтор (через 3 вопроса), затем ни разу не решённые,
    затем те, что решались давнее всего."""
    due = [m for m in u["mistakes"] if m["after"] <= u["answered"]]
    if due:
        return due[0]["qid"]
    last = dict(c.execute("select qid, max(ts) from answers where user=? group by qid", (u["id"],)).fetchall())
    pending = {m["qid"] for m in u["mistakes"]}
    fresh = [q["id"] for q in Q if q["id"] not in last and q["id"] not in pending]
    if fresh:
        return random.choice(fresh)
    pool = [q["id"] for q in Q if q["id"] not in pending] or [q["id"] for q in Q]
    return min(pool, key=lambda i: last.get(i, 0))


def ask(u):
    q = QBY[u["current"]]
    lines = [f"Вопрос · {q['topic']}", "", q["q"], ""]
    lines += [f"{LETTERS[i]}) {o}" for i, o in enumerate(q["options"])]
    return Reply("\n".join(lines), buttons=[f"{LETTERS[i]}" for i in range(len(q["options"]))])


def paywall(u):
    return Reply(f"Бесплатные {FREE_LIMIT} вопросов закончились — ты ответил верно на {u['correct']} из {u['answered']}.\n\n"
                 f"Полный доступ на 30 дней — {PRICE} ₸: все вопросы, режим экзамена 40/40 и видео-разбор каждой ошибки.\n"
                 f"Напиши «оплата» — пришлём счёт Kaspi.", buttons=["оплата"])


HELP = ("«Жолдас» — тренажёр к теории на права (ПДД РК).\n"
        "Команды: «старт» — следующий вопрос, «статистика» — твой результат, «оплата» — подписка 1000 ₸/мес.\n"
        "Я отвечаю только по ПДД РК и экзамену на права.")


def handle(uid, text):
    t = (text or "").strip().lower().lstrip("/")
    c = db()
    u = get_user(c, uid)
    out = []
    if t in ("start", "старт", "начать", "привет", "сәлем", "next", "далее", "следующий"):
        if not has_access(u):
            return [paywall(u)]
        u["current"] = next_question(c, u)
        save_user(c, u)
        return [ask(u)]
    if t in ("статистика", "stats"):
        acc = round(u["correct"] / u["answered"] * 100) if u["answered"] else 0
        left = max(0, int((u["paid_until"] - time.time()) / 86400))
        return [Reply(f"Ответов: {u['answered']}, верных: {u['correct']} ({acc}%). На экзамене нужно ≥ 80% (32 из 40).\n"
                      f"Ошибок в повторе: {len(u['mistakes'])}. Подписка: {'ещё ' + str(left) + ' дн.' if left else 'нет'}.",
                      buttons=["старт"])]
    if t in ("оплата", "pay", "подписка"):
        return [Reply("Подписка на 30 дней — 1000 ₸. Сейчас администратор пришлёт счёт Kaspi в этот чат. "
                      "После оплаты доступ откроется автоматически, напомним за 2 дня до конца. Автосписаний нет.")]
    if t in ("help", "помощь", "?"):
        return [Reply(HELP, buttons=["старт"])]
    # ответ на вопрос
    letter = {"A": "А", "B": "Б", "C": "В", "V": "В"}.get(t.upper()[:1], t.upper()[:1])
    if u["current"] and letter in LETTERS:
        q = QBY[u["current"]]
        k = LETTERS.index(letter)
        if k >= len(q["options"]):
            return [Reply("Выбери вариант кнопкой.", buttons=[LETTERS[i] for i in range(len(q["options"]))])]
        ok = k == q["answer"]
        u["answered"] += 1
        u["correct"] += int(ok)
        u["mistakes"] = [m for m in u["mistakes"] if m["qid"] != q["id"]]
        if not ok:
            u["mistakes"].append({"qid": q["id"], "after": u["answered"] + 3})
        c.execute("insert into answers values(?,?,?,?)", (uid, q["id"], int(ok), time.time()))
        head = "✅ Верно!" if ok else f"❌ Неверно. Правильный ответ: {LETTERS[q['answer']]}) {q['options'][q['answer']]}"
        out.append(Reply(f"{head}\n\n{q['explain']}\n\nПДД РК (приказ МВД № 534), {q['rule']}"))
        if not ok and q.get("video"):
            out.append(Reply("Видео-разбор этой ситуации:", video=q["video"]))
        u["current"] = None
        save_user(c, u)
        out.append(Reply("Дальше?", buttons=["далее", "статистика"]))
        return out
    return [Reply("Я отвечаю только по ПДД РК и экзамену на права. Нажми «старт», чтобы получить вопрос.", buttons=["старт"])]
