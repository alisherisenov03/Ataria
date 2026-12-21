"""Логика помощника Qazna. Канал-независимо: handle() получает текст, возвращает список ответов
[{"text": ...} | {"image": путь, "caption": ...}]. Используется WhatsApp-вебхуком, Telegram, симулятором и приложением.
"""
import calendar
from datetime import date, datetime, timedelta

import nlu
import render
from store import Store


def fmt(n):
    return f"{int(round(n)):,}".replace(",", " ") + " ₸"


def due_date(day, ref):
    """Ближайшая дата с числом day начиная с ref (включительно)."""
    y, m = ref.year, ref.month
    for _ in range(3):
        d = date(y, m, min(day, calendar.monthrange(y, m)[1]))
        if d >= ref:
            return d
        m += 1
        if m > 12:
            y, m = y + 1, 1
    return ref


HELP = ("Я *Qaz* — ваш помощник по деньгам в Qazna.\n\n"
        "Пишите или говорите как удобно:\n"
        "• «продукты 4500», «такси 2к», «кофе 1 200»\n"
        "• «зарплата 350000» и «зарплата 10 числа»\n"
        "• «рассрочка телефон 12400 из 12 осталось 3, 21 числа»\n"
        "• «напомни садик 25000 24 числа»\n"
        "• «копилка iPhone 500000 к 1 марта», потом «отложила 16000 на iPhone»\n\n"
        "Спросите: «сколько можно тратить», «отчёт», «рассрочки», «цели», «платежи».\n"
        "Ошиблись — напишите «отмена».")


class Assistant:
    def __init__(self, store=None, out_dir=None):
        self.s = store or Store()
        self.out = out_dir or render.OUT

    # ------------------------------------------------------------------ расчёты
    def period(self, u, today):
        pd = u.get("payday")
        if pd:
            nxt = due_date(pd, today + timedelta(days=1))
            # начало периода — предыдущая зарплата
            prev_month = (nxt.replace(day=1) - timedelta(days=1))
            start = date(prev_month.year, prev_month.month, min(pd, calendar.monthrange(prev_month.year, prev_month.month)[1]))
        else:
            start = today.replace(day=1)
            nxt = (start + timedelta(days=32)).replace(day=1)
        return start, nxt

    def obligations(self, uid, today, until):
        items = []
        for i in self.s.q("select * from inst where user=? and active=1", uid):
            d = due_date(i["day"], today)
            if d < until and not self.is_paid(uid, "inst", i["id"], d):
                items.append({"kind": "inst", "id": i["id"], "name": i["name"], "sum": i["monthly"], "date": d,
                              "note": f"{i['paid'] + 1}-й платёж из {i['total']}"})
        for b in self.s.q("select * from bills where user=? and active=1", uid):
            d = due_date(b["day"], today)
            if d < until and not self.is_paid(uid, "bill", b["id"], d):
                items.append({"kind": "bill", "id": b["id"], "name": b["name"], "sum": b["amount"], "date": d, "note": "ежемесячно"})
        return sorted(items, key=lambda x: x["date"])

    def is_paid(self, uid, kind, oid, d):
        return bool(self.s.q("select 1 from sent where user=? and key=?", uid, f"paid:{kind}:{oid}:{d:%Y-%m}"))

    def budget(self, uid, now):
        u = self.s.user(uid)
        today = now.date()
        start, nxt = self.period(u, today)
        a, b = datetime.combine(start, datetime.min.time()), datetime.combine(nxt, datetime.min.time())
        income = sum(t["amount"] for t in self.s.tx_between(uid, a, b, "inc")) or (u.get("income") or 0)
        spent = sum(t["amount"] for t in self.s.tx_between(uid, a, b, "exp"))
        saved = sum(t["amount"] for t in self.s.tx_between(uid, a, b, "save"))
        obl = self.obligations(uid, today, nxt)
        obl_sum = sum(o["sum"] for o in obl)
        available = income - spent - saved - obl_sum
        days_left = max(1, (nxt - today).days)
        last14 = self.s.tx_between(uid, now - timedelta(days=14), now + timedelta(seconds=1), "exp")
        first = self.s.q("select min(ts) m from tx where user=? and kind='exp'", uid)[0]["m"]
        span = min(14, max(1, (now - datetime.fromisoformat(first)).days + 1)) if first else 14
        # рассрочки/счета в среднем не учитываем — они уже в обязательствах
        avg = sum(t["amount"] for t in last14 if t["category"] not in ("Рассрочки", "Обязательные")) / span
        runway = int(available // avg) if avg > 0 else None
        return {"income": income, "spent": spent, "saved": saved, "obligations": obl, "obl_sum": obl_sum,
                "available": available, "per_day": max(0, available) / days_left, "days_left": days_left,
                "avg": avg, "runway": runway, "payday": nxt, "has_income": income > 0}

    def week(self, uid, now):
        end = now + timedelta(seconds=1)
        cur = self.s.tx_between(uid, now - timedelta(days=7), end, "exp")
        prev = self.s.tx_between(uid, now - timedelta(days=14), now - timedelta(days=7), "exp")
        cats = {}
        for t in cur:
            cats[t["category"]] = cats.get(t["category"], 0) + t["amount"]
        pcats = {}
        for t in prev:
            pcats[t["category"]] = pcats.get(t["category"], 0) + t["amount"]
        return {"total": sum(cats.values()), "prev_total": sum(pcats.values()),
                "cats": sorted(cats.items(), key=lambda kv: -kv[1]), "prev": pcats}

    # ------------------------------------------------------------------ диалог
    def handle(self, uid, text, now=None, name=None):
        now = now or datetime.now()
        u = self.s.user(uid, name)
        self.s.log(uid, "in", text)
        it = nlu.intent(text)
        out = getattr(self, "on_" + it)(uid, text, now, u)
        for r in out:
            self.s.log(uid, "out", r.get("text") or r.get("caption") or r.get("image"))
        return out

    def on_help(self, uid, text, now, u):
        first = not self.s.q("select 1 from tx where user=? limit 1", uid)
        msg = HELP
        if first:
            msg += "\n\nДля старта напишите сумму зарплаты и день, когда она приходит. Например: «зарплата 350000, 10 числа»."
        return [{"image": render.mascot_card(self.out, "Сәлем! Я Qaz", "Помогу держать деньги под присмотром"), "caption": ""},
                {"text": msg}]

    def on_unknown(self, uid, text, now, u):
        return [{"text": "Не понял сумму. Напишите, например: «продукты 4500» или «такси 2000». "
                         "Список команд — «помощь»."}]

    def on_undo(self, uid, text, now, u):
        t = self.s.last_tx(uid)
        if not t:
            return [{"text": "Пока нечего отменять."}]
        self.s.del_tx(t["id"])
        return [{"text": f"Удалил: {t['note'] or t['category']} {fmt(t['amount'])}."}]

    def on_expense(self, uid, text, now, u):
        amount = nlu.money(text)
        cat = nlu.category(text)
        self.s.add_tx(uid, now, amount, "exp", cat, text.strip()[:120])
        b = self.budget(uid, now)
        msg = f"Записал: *{cat} −{fmt(amount)}*."
        if b["has_income"]:
            if b["available"] >= 0:
                msg += f"\nДо зарплаты {b['days_left']} дн. Можно тратить *{fmt(b['per_day'])} в день*."
            else:
                msg += f"\nВнимание: с учётом платежей не хватает *{fmt(-b['available'])}* до зарплаты. Напишите «сколько можно тратить» — подскажу, где сократить."
        else:
            msg += "\nЧтобы я считал, сколько можно тратить в день, напишите зарплату и её день: «зарплата 350000, 10 числа»."
        if cat == "Другое":
            msg += "\n(Категорию не узнал — записал в «Другое».)"
        return [{"text": msg}]

    def on_income(self, uid, text, now, u):
        amount = nlu.money(text)
        day = nlu.day_of_month(text)
        out = []
        if day:
            self.s.set_user(uid, payday=day)
        if amount:
            if day:
                self.s.set_user(uid, income=amount)
            self.s.add_tx(uid, now, amount, "inc", "Доход", text.strip()[:120])
            out.append(f"Доход *+{fmt(amount)}* записал.")
        if day:
            out.append(f"Запомнил: зарплата приходит *{day} числа*. Буду считать бюджет от зарплаты до зарплаты.")
        if not out:
            return [{"text": "Напишите сумму: «зарплата 350000» и день: «зарплата 10 числа»."}]
        b = self.budget(uid, now)
        if b["has_income"]:
            out.append(f"С учётом обязательных платежей ({fmt(b['obl_sum'])}) можно тратить *{fmt(b['per_day'])} в день*.")
        return [{"text": "\n".join(out)}]

    def on_inst_add(self, uid, text, now, u):
        monthly = nlu.money(text)
        total, left = nlu.count_months(text)
        day = nlu.day_of_month(text)
        name = nlu.strip_noise(text).capitalize() or "Рассрочка"
        if not monthly or not total:
            return [{"text": "Чтобы добавить рассрочку, напишите так: «рассрочка телефон 12400 из 12 осталось 3, 21 числа». "
                             "Где 12400 — платёж в месяц, 12 — всего платежей."}]
        left = left if left is not None else total
        day = day or now.day
        self.s.x("insert into inst(user,name,monthly,total,paid,day) values(?,?,?,?,?,?)", uid, name, monthly, total, total - left, day)
        d = due_date(day, now.date())
        end = d
        for _ in range(left - 1):
            end = due_date(day, end + timedelta(days=1))
        return [{"text": f"Добавил рассрочку *{name}*: {fmt(monthly)} в месяц, осталось {left} из {total}.\n"
                         f"Следующий платёж {d:%d.%m}, последний — {end:%m.%Y}. Напомню за 2 дня и в день оплаты."}]

    def on_bill_add(self, uid, text, now, u):
        amount = nlu.money(text)
        day = nlu.day_of_month(text)
        name = nlu.strip_noise(text).capitalize() or "Платёж"
        if not amount or not day:
            return [{"text": "Напишите так: «напомни садик 25000 24 числа»."}]
        self.s.x("insert into bills(user,name,amount,day) values(?,?,?,?)", uid, name, amount, day)
        return [{"text": f"Буду напоминать: *{name}* {fmt(amount)} каждый месяц {day} числа."}]

    def on_goal_add(self, uid, text, now, u):
        target = nlu.money(text)
        dl = nlu.deadline(text, now.date())
        name = self.orig_case(nlu.strip_noise(text), text) or "Копилка"
        if name == name.lower():
            name = name[:1].upper() + name[1:]
        if not target:
            return [{"text": "Напишите цель и сумму: «копилка iPhone 500000 к 1 марта»."}]
        self.s.x("insert into goals(user,name,target,saved,deadline) values(?,?,?,?,?)", uid, name, target, 0,
                 dl.isoformat() if dl else None)
        msg = f"Создал копилку *{name}* на {fmt(target)}."
        if dl:
            weeks = max(1, (dl - now.date()).days / 7)
            msg += f"\nЧтобы успеть к {dl:%d.%m.%Y}, откладывайте *{fmt(target / weeks)} в неделю*."
        return [{"text": msg}]

    @staticmethod
    def orig_case(name, text):
        """Вернуть слова названия в том написании, как их ввёл человек (iPhone, а не iphone)."""
        import re
        out = []
        for w in name.split():
            m = re.search(re.escape(w), text.replace("ё", "е"), re.I)
            out.append(m.group(0) if m else w)
        return " ".join(out)

    def find_goal(self, uid, text):
        goals = self.s.q("select * from goals where user=?", uid)
        t = nlu.norm(text)
        for g in goals:
            if nlu.norm(g["name"]) in t or any(w in t for w in nlu.norm(g["name"]).split() if len(w) > 2):
                return g
        return goals[0] if len(goals) == 1 else None

    def on_goal_dep(self, uid, text, now, u):
        amount = nlu.money(text)
        g = self.find_goal(uid, text)
        if not amount:
            return [{"text": "Сколько отложить? Например: «отложила 16000 на iPhone»."}]
        if not g:
            return [{"text": "Не нашёл копилку. Создайте: «копилка отпуск 300000 к 1 июня»."}]
        self.s.x("update goals set saved=saved+? where id=?", amount, g["id"])
        self.s.add_tx(uid, now, amount, "save", "Копилка", g["name"])
        g = self.s.q("select * from goals where id=?", g["id"])[0]
        pct = min(100, int(g["saved"] * 100 / g["target"]))
        out = [{"text": f"В копилке *{g['name']}*: {fmt(g['saved'])} из {fmt(g['target'])} — *{pct}%*."}]
        if pct >= 100:
            out.append({"image": render.mascot_card(self.out, "Цель достигнута!", f"{g['name']}: {fmt(g['saved'])}", "joy"), "caption": "Поздравляю!"})
        return out

    def on_paid(self, uid, text, now, u):
        t = nlu.norm(text)
        today = now.date()
        for i in self.s.q("select * from inst where user=? and active=1", uid):
            if nlu.norm(i["name"]) in t:
                d = due_date(i["day"], today - timedelta(days=10))
                if self.s.once(uid, f"paid:inst:{i['id']}:{d:%Y-%m}"):
                    paid = i["paid"] + 1
                    self.s.x("update inst set paid=?, active=? where id=?", paid, 0 if paid >= i["total"] else 1, i["id"])
                    self.s.add_tx(uid, now, i["monthly"], "exp", "Рассрочки", i["name"])
                    left = i["total"] - paid
                    msg = f"Отметил платёж *{i['name']}* {fmt(i['monthly'])}. Осталось {left} из {i['total']}."
                    if left == 0:
                        msg += f"\nРассрочка закрыта! Освободилось {fmt(i['monthly'])} в месяц — предлагаю направить их в копилку."
                        return [{"image": render.mascot_card(self.out, "Рассрочка закрыта!", i["name"], "joy"), "caption": msg}]
                    return [{"text": msg}]
                return [{"text": "Этот платёж уже отмечен в этом месяце."}]
        for b in self.s.q("select * from bills where user=? and active=1", uid):
            if nlu.norm(b["name"]) in t:
                d = due_date(b["day"], today - timedelta(days=10))
                if self.s.once(uid, f"paid:bill:{b['id']}:{d:%Y-%m}"):
                    self.s.add_tx(uid, now, b["amount"], "exp", "Обязательные", b["name"])
                    return [{"text": f"Отметил: *{b['name']}* {fmt(b['amount'])} оплачено."}]
                return [{"text": "Уже отмечено в этом месяце."}]
        return [{"text": "Не нашёл такой платёж. Посмотрите список: «платежи» или «рассрочки»."}]

    def on_today(self, uid, text, now, u):
        b = self.budget(uid, now)
        if not b["has_income"]:
            return [{"text": "Сначала напишите зарплату и её день: «зарплата 350000, 10 числа»."}]
        img = render.today_card(self.out, b, now)
        tip = ""
        if b["runway"] is not None and b["runway"] < b["days_left"]:
            wk = self.week(uid, now)
            top = next((c for c in wk["cats"] if c[0] not in ("Рассрочки", "Обязательные", "Продукты")), None)
            tip = f"Если тратить как сейчас, денег хватит на {b['runway']} дн. из {b['days_left']}."
            if top:
                tip += f" Больше всего ушло на «{top[0]}» ({fmt(top[1])} за неделю) — здесь проще всего сэкономить."
        return [{"image": img, "caption": tip or f"До зарплаты {b['days_left']} дн. Держимся плана!"}]

    def on_week(self, uid, text, now, u):
        w = self.week(uid, now)
        if not w["total"]:
            return [{"text": "За неделю расходов пока нет. Записывайте траты — в воскресенье пришлю отчёт."}]
        cap = f"Неделя: {fmt(w['total'])}."
        if w["prev_total"]:
            diff = (w["total"] - w["prev_total"]) * 100 / w["prev_total"]
            cap += f" {'Больше' if diff > 0 else 'Меньше'} прошлой на {abs(diff):.0f}%."
        return [{"image": render.week_card(self.out, w, now), "caption": cap}]

    def on_inst_list(self, uid, text, now, u):
        items = self.s.q("select * from inst where user=? and active=1", uid)
        if not items:
            return [{"text": "Рассрочек нет. Добавить: «рассрочка телефон 12400 из 12 осталось 3, 21 числа»."}]
        return [{"image": render.inst_card(self.out, items, now), "caption": f"В месяц: {fmt(sum(i['monthly'] for i in items))}."}]

    def on_goals_list(self, uid, text, now, u):
        goals = self.s.q("select * from goals where user=?", uid)
        if not goals:
            return [{"text": "Копилок нет. Создайте: «копилка отпуск 300000 к 1 июня»."}]
        return [{"image": render.goals_card(self.out, goals), "caption": "Ваши копилки."}]

    def on_bills_list(self, uid, text, now, u):
        b = self.budget(uid, now)
        obl = self.obligations(uid, now.date(), now.date() + timedelta(days=31))
        if not obl:
            return [{"text": "Платежей не запланировано. Добавить: «напомни интернет 6000 5 числа»."}]
        lines = [f"{o['date']:%d.%m} — {o['name']}: {fmt(o['sum'])}" for o in obl]
        return [{"text": "*Платежи на 30 дней:*\n" + "\n".join(lines) + f"\n\nДо зарплаты из них: {fmt(b['obl_sum'])}."}]

    # ------------------------------------------------------------------ напоминания
    def reminders(self, uid, now):
        """Что отправить пользователю сейчас: платежи за 2 дня и в день оплаты, воскресный отчёт."""
        out = []
        today = now.date()
        for o in self.obligations(uid, today, today + timedelta(days=3)):
            delta = (o["date"] - today).days
            if delta in (0, 2) and self.s.once(uid, f"rem:{o['kind']}:{o['id']}:{o['date']}:{delta}"):
                when = "Сегодня" if delta == 0 else "Через 2 дня"
                out.append({"image": render.mascot_card(self.out, f"{when}: {o['name']}", f"{fmt(o['sum'])} · {o['note']}", "remind"),
                            "caption": f"{when} платёж *{o['name']}* — {fmt(o['sum'])} ({o['note']}). "
                                       f"Когда оплатите, напишите «оплатила {o['name'].lower()}»."})
        if now.weekday() == 6 and now.hour >= 19 and self.s.once(uid, f"weekly:{today}"):
            w = self.week(uid, now)
            if w["total"]:
                out.append({"image": render.week_card(self.out, w, now), "caption": "Воскресный отчёт за неделю."})
        return out

    # ------------------------------------------------------------------ данные для приложения
    def state(self, uid, now=None):
        now = now or datetime.now()
        u = self.s.user(uid)
        b = self.budget(uid, now)
        w = self.week(uid, now)
        return {
            "name": u.get("name") or "",
            "budget": {k: (v.isoformat() if isinstance(v, date) else v) for k, v in b.items() if k != "obligations"},
            "upcoming": [{**o, "date": o["date"].isoformat()} for o in b["obligations"]],
            "week": w,
            "installments": self.s.q("select * from inst where user=? and active=1", uid),
            "goals": self.s.q("select * from goals where user=?", uid),
            "recent": self.s.q("select * from tx where user=? order by id desc limit 20", uid),
        }
