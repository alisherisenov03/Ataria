"""Семья (общий бюджет, близкие, их доходы и траты), подписки, долги, чеки и выписки.
Подмешивается в Assistant. Всё работает в «хозяйстве» (household): у одиночки это его номер,
у семьи — номер того, кто пригласил; второй номер пишет в тот же бюджет.
"""
import re
import secrets
from datetime import date, datetime, timedelta

import goals
import nlu
import receipt

RELATIONS = [  # (как показать, основа слова для поиска в тексте)
    ("Муж", r"муж|күйеу"), ("Жена", r"жен[аыуе]|жене|әйел"), ("Сын", r"сын|ұл"), ("Дочь", r"доч|дочь|қыз"),
    ("Мама", r"мам|ана|апа"), ("Папа", r"пап|әке"), ("Брат", r"брат|аға|іні"), ("Сестра", r"сестр|әпке|сіңлі|қарындас"),
    ("Бабушка", r"бабушк|әже"), ("Дедушка", r"дедушк|ата"),
]
KNOWN_SUBS = ["netflix", "spotify", "youtube", "apple", "icloud", "яндекс плюс", "yandex plus", "кинопоиск", "ivi", "okko",
              "megogo", "telegram", "chatgpt", "openai", "beeline", "kcell", "activ", "tele2", "altel", "kaspi гид", "игры"]
STOP = set("в долг дал дала дали одолжил одолжила занял заняла взял взяла у до числа вернул вернула вернули отдал отдала долг "
           "тенге тг к мне я добавь добавить в семью семья доход зарплата зарплату получает числа с и для из удали убери "
           "қарызға қарыз бердім алдым берді қайтарды қайтардым дейін отбасыға қос қосу табыс жалақы".split())


def cap(w):
    return w[:1].upper() + w[1:]


def stem(name):
    n = nlu.norm(name)
    return n[:max(3, len(n) - 1)] if len(n) > 4 else n


# ------------------------------------------------------------------ кешбэк и семейные копилки
ALL_CAT = "Все покупки"
CB_ALL = r"(все покупки|всё|все\b|везде|на все|остальн|любые|барлық|бәріне)"


class CashbackMixin:
    """Кешбэк по своим картам. Ставки клиент вписывает сам (из приложения банка): банки меняют
    категории каждый месяц, поэтому Qaz ничего не выдумывает и раз в месяц просит обновить."""

    def cb_rows(self, hid, now):
        mon = now.strftime("%Y-%m")
        return self.s.q("select * from cashback where user=? and (month is null or month=?) order by pct desc", hid, mon)

    def cb_best(self, hid, now, cat):
        rows = self.cb_rows(hid, now)
        own = [r for r in rows if r["category"] == cat]
        alls = [r for r in rows if r["category"] == ALL_CAT]
        best = max(own + alls, key=lambda r: r["pct"], default=None)
        return best

    def on_cb_add(self, uid, text, now, u):
        bank = receipt.bank_of(text) or (re.search(r"(?i)(?:кешб\w*|кэшб\w*|cashback)\s+(?:в|у|по|от)?\s*([A-Za-zА-Яа-яЁё]+)", text) or [None, ""])[1]
        if not bank or "%" in bank:
            return [{"text": self.L("Какой банк? Например: «кешбэк Freedom такси 10%, кафе 5%».",
                                    "Қай банк? Мысалы: «Freedom кешбэк такси 10%, кафе 5%».")}]
        bank = bank[:1].upper() + bank[1:]
        forever = bool(re.search(r"(постоянн|всегда|каждый месяц|тұрақты)", nlu.norm(text)))
        mon = None if forever else now.strftime("%Y-%m")
        body = re.sub(r"(?i)^.*?(кешб\w*|кэшб\w*|cashback)", "", text)
        added = []
        for seg in re.split(r",(?!\d)|[;\n]+|\s+и\s+", body):
            m = re.search(r"(\d+(?:[.,]\d+)?)\s*%", seg)
            if not m:
                continue
            pct = float(m.group(1).replace(",", "."))
            if not 0 < pct <= 50:
                continue
            words = nlu.norm(seg.replace(m.group(0), " "))
            cat = ALL_CAT if re.search(CB_ALL, words) else nlu.category(words)
            if cat == "Другое":
                continue
            self.s.x("delete from cashback where user=? and bank=? and category=? and (month is ? or month=?)", uid, bank, cat, mon, mon)
            self.s.x("insert into cashback(user,bank,category,pct,month) values(?,?,?,?,?)", uid, bank, cat, pct, mon)
            added.append(f"{cat} {pct:g}%")
        if not added:
            return [{"text": self.L("Не понял категории. Напишите так: «кешбэк Freedom такси 10%, кафе 5%, всё остальное 1%».",
                                    "Санаттарды түсінбедім. Былай жазыңыз: «Freedom кешбэк такси 10%, кафе 5%».")}]
        msg = self.L(f"Записал кешбэк *{bank}*: " + ", ".join(added) + ".",
                     f"*{bank}* кешбэгі жазылды: " + ", ".join(added) + ".")
        msg += self.L(" Действует до конца месяца — 1-го числа напомню обновить." if mon else " Постоянный — не сбрасываю.",
                      " Ай соңына дейін — 1-інде жаңартуды еске салам." if mon else " Тұрақты.")
        return [{"text": msg + self.L("\nКакой картой платить: «кешбэк».", "\nҚай картамен төлеу: «кешбэк».")}]

    def on_cb_del(self, uid, text, now, u):
        bank = receipt.bank_of(text)
        rows = [r for r in self.cb_rows(uid, now) if not bank or r["bank"].lower() == bank.lower()]
        if not rows:
            return [{"text": self.L("Не нашёл такой кешбэк. Список: «кешбэк».", "Мұндай кешбэк жоқ. Тізім: «кешбэк».")}]
        for r in rows:
            self.s.x("delete from cashback where id=?", r["id"])
        return [{"text": self.L(f"Убрал кешбэк{' ' + bank if bank else ''}.", f"{bank + ' ' if bank else ''}кешбэгі өшірілді.")}]

    def cb_state(self, hid, now):
        rows = self.cb_rows(hid, now)
        cats = sorted({r["category"] for r in rows if r["category"] != ALL_CAT})
        best = {c: self.cb_best(hid, now, c) for c in cats}
        if any(r["category"] == ALL_CAT for r in rows):
            best[ALL_CAT] = self.cb_best(hid, now, ALL_CAT)
        start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        txs = self.s.q("select * from tx where user=? and kind='exp' and ts>=?", hid, start.isoformat())
        potential = got = 0.0
        for t in txs:
            b = self.cb_best(hid, now, t["category"])
            if not b:
                continue
            potential += t["amount"] * b["pct"] / 100
            if t.get("card"):  # карта известна (Apple Pay): считаем, сколько реально пришло по её ставке
                own = [r for r in rows if r["bank"].lower() in t["card"].lower() and r["category"] in (t["category"], ALL_CAT)]
                got += t["amount"] * max((r["pct"] for r in own), default=0) / 100
        return {"cards": rows, "best": {k: {"bank": v["bank"], "pct": v["pct"]} for k, v in best.items() if v},
                "potential": round(potential), "got": round(got), "month": now.strftime("%Y-%m")}

    def on_cb_list(self, uid, text, now, u):
        st = self.cb_state(uid, now)
        if not st["cards"]:
            return [{"text": self.L("Кешбэк ещё не записан. Откройте приложение банка, посмотрите категории этого месяца и пришлите, например: "
                                    "«кешбэк Freedom такси 10%, кафе 5%» и «кешбэк Kaspi продукты 5%». Подскажу, какой картой платить.",
                                    "Кешбэк әлі жазылмаған. Банк қосымшасынан осы айдың санаттарын қарап, жіберіңіз: «Freedom кешбэк такси 10%, кафе 5%».")}]
        cat = nlu.category(text)
        if cat != "Другое" and cat in st["best"]:
            b = st["best"][cat]
            return [{"text": self.L(f"За «{cat}» выгоднее всего *{b['bank']}* — {b['pct']:g}%.", f"«{cat}» үшін ең тиімдісі *{b['bank']}* — {b['pct']:g}%.")}]
        lines = [f"{c}: *{b['bank']}* {b['pct']:g}%" for c, b in st["best"].items()]
        msg = self.L("*Какой картой платить в этом месяце:*\n", "*Осы айда қай картамен төлеу керек:*\n") + "\n".join(lines)
        if st["potential"]:
            msg += self.L(f"\n\nЕсли платить лучшей картой, с трат этого месяца кешбэк ≈ {self.fmt(st['potential'])}.",
                          f"\n\nЕң тиімді картамен төлесеңіз, осы айдағы кешбэк ≈ {self.fmt(st['potential'])}.")
        return [{"text": msg + self.L("\nСтавки — из ваших слов; банк считает сам, сверяйте в его приложении.",
                                      "\nМөлшерлер — сіздің айтқаныңыздан; нақтысын банк қосымшасынан тексеріңіз.")}]

    def cb_hint(self, hid, now, cat, amount, card=None):
        """Короткая подсказка после траты: какой картой было бы выгоднее. Не чаще раза в день на категорию."""
        b = self.cb_best(hid, now, cat)
        if not b or not amount:
            return ""
        if card and b["bank"].lower() in card.lower():
            return ""
        if not self.s.once(hid, f"cbhint:{cat}:{now:%Y-%m-%d}"):
            return ""
        gain = amount * b["pct"] / 100
        return self.L(f"\nКешбэк: за «{cat}» выгоднее платить *{b['bank']}* — {b['pct']:g}% (≈ {self.fmt(gain)} с такой траты).",
                      f"\nКешбэк: «{cat}» үшін *{b['bank']}* тиімді — {b['pct']:g}% (≈ {self.fmt(gain)}).")

    def cb_reminders(self, hid, today):
        if today.day != 1 or not self.s.q("select 1 from cashback where user=? and month is not null", hid):
            return []
        if not self.s.once(hid, f"cbmonth:{today:%Y-%m}"):
            return []
        return [{"text": self.L("Новый месяц — у многих банков новые категории кешбэка. Загляните в приложения банков и пришлите: "
                                "«кешбэк Freedom такси 10%, кафе 5%». Тогда подскажу, какой картой платить.",
                                "Жаңа ай — көп банкте кешбэк санаттары жаңарды. Банк қосымшаларын қарап, жіберіңіз: «Freedom кешбэк такси 10%».")}]

    # ------------------------------------------------------------- копилки с вкладами
    def goals_full(self, hid, me=None):
        owner = self.s.user(hid).get("name") or self.L("Я", "Мен")
        out = []
        for g in self.s.q("select * from goals where user=?", hid):
            by = self.s.q("select member, sum(amount) s from tx where user=? and kind='save' and note=? group by member order by s desc", hid, g["name"])
            g = dict(g)
            pic = goals.understand(g["name"])
            g["art"], g["emoji"] = pic["art"], pic["emoji"]
            g["by"] = [{"name": r["member"] or owner, "sum": r["s"]} for r in by]
            out.append(g)
        return out


class MoreMixin(CashbackMixin):
    # ------------------------------------------------------------- хозяйство
    def hid(self, uid):
        u = self.s.user(uid)
        return u.get("household") or uid

    def partners(self, hid):
        return self.s.q("select id, name from users where household=?", hid)

    def shared(self, hid):
        return bool(self.partners(hid))

    def recipients(self, hid):
        return [hid] + [p["id"] for p in self.partners(hid)]

    def members(self, hid):
        return self.s.q("select * from members where user=? order by id", hid)

    def find_member(self, hid, text):
        t = nlu.norm(text)
        for m in self.members(hid):
            if re.search(r"(?<!\w)" + re.escape(stem(m["name"])), t):
                return m
            for rel, pat in RELATIONS:
                if m["relation"] == rel and re.search(r"(?<!\w)(" + pat + r")", t):
                    return m
        return None

    def planned_income(self, hid, u):
        return (u.get("income") or 0) + sum(m["income"] or 0 for m in self.members(hid))

    # ------------------------------------------------------------- семья
    def on_fam_add(self, uid, text, now, u):
        t = nlu.norm(text)
        rel = next((r for r, pat in RELATIONS if re.search(r"(?<!\w)(" + pat + r")", t)), None)
        words = [w for w in re.findall(r"[a-zа-яәғқңөұүһі-]+", t) if w not in STOP and not re.fullmatch(r"(" + "|".join(p for _, p in RELATIONS) + r")\w*", w)]
        name = self.orig_case(words[0], text) if words else (rel or "")
        name = cap(name)
        if not name:
            return [{"text": self.L("Кого добавить? Например: «добавь в семью Ерлан муж доход 300000, 5 числа».",
                                    "Кімді қосамыз? Мысалы: «отбасыға қос Ерлан күйеу табыс 300000, 5-і».")}]
        income, day = nlu.money(text), nlu.day_of_month(text)
        old = next((m for m in self.members(uid) if stem(m["name"]) == stem(name)), None)
        if old:
            self.s.x("update members set relation=coalesce(?,relation), income=coalesce(?,income), payday=coalesce(?,payday) where id=?",
                     rel, income, day, old["id"])
        else:
            self.s.x("insert into members(user,name,relation,income,payday) values(?,?,?,?,?)", uid, name, rel, income, day)
        msg = self.L(f"В семье: *{name}*" + (f" ({rel.lower()})" if rel else "") + ".",
                     f"Отбасында: *{name}*" + (f" ({rel.lower()})" if rel else "") + ".")
        if income:
            msg += self.L(f" Доход {self.fmt(income)}" + (f", {day} числа" if day else "") + " — учитываю в общем бюджете.",
                          f" Табысы {self.fmt(income)}" + (f", {day}-і" if day else "") + " — ортақ бюджетке қосамын.")
        msg += self.L(f"\nТраты на человека: «кроссовки 25000 для {name}».", f"\nАдамға шығын: «кроссовка 25000 {name} үшін».")
        return [{"text": msg}]

    def on_fam_del(self, uid, text, now, u):
        m = self.find_member(uid, text)
        if not m:
            return [{"text": self.L("Не нашёл такого человека в семье. Список: «семья».", "Отбасыдан табылмады. Тізім: «отбасы».")}]
        self.s.x("delete from members where id=?", m["id"])
        return [{"text": self.L(f"Убрал *{m['name']}* из семьи. Записанные траты остались.", f"*{m['name']}* отбасыдан алынды. Шығындар сақталды.")}]

    def on_fam_invite(self, uid, text, now, u):
        if not self.sender.isdigit():
            return [{"text": self.L("Общий бюджет работает в WhatsApp: напишите Qaz там «пригласить в семью».",
                                    "Ортақ бюджет WhatsApp-та жұмыс істейді: Qaz-ға «отбасын шақыру» деп жазыңыз.")}]
        self.s.x("delete from tokens where user=? and kind='fam'", uid)
        code = f"{secrets.randbelow(900000) + 100000}"
        self.s.x("insert or replace into tokens(token,user,kind,created) values(?,?,?,?)", "f" + code, uid, "fam", now.isoformat())
        return [{"text": self.L(f"Код семьи: *{code}*\nПусть муж/жена (или другой член семьи) напишет Qaz в WhatsApp: «семья {code}». "
                                f"После этого траты, доходы, платежи и копилки станут общими, и будет видно, кто что потратил.\n"
                                f"Plus для всей семьи — тариф «Семья»: до 2 человек 3 990 ₸, до 5 человек 5 990 ₸ в месяц.",
                                f"Отбасы коды: *{code}*\nЖұбайыңыз Qaz-ға WhatsApp-та жазсын: «отбасы {code}». "
                                f"Содан кейін шығын, табыс, төлем және жинақ ортақ болады, кім не жұмсағаны көрінеді.\n"
                                f"Бүкіл отбасына Plus — «Отбасы» тарифі: 2 адамға дейін 3 990 ₸, 5 адамға дейін 5 990 ₸ айына.")}]

    def on_fam_join(self, uid, text, now, u):
        code = re.search(r"\d{6}", text).group(0)
        owner = self.s.token_user("f" + code, "fam")
        me = self.sender
        if not owner:
            return [{"text": self.L("Код не подошёл. Попросите новый: «пригласить в семью».", "Код сәйкес келмеді. Жаңасын сұраңыз: «отбасын шақыру».")}]
        if owner == me:
            return [{"text": self.L("Это ваш код — его вводит другой человек.", "Бұл сіздің кодыңыз — оны басқа адам енгізеді.")}]
        name = self.s.user(me).get("name") or "Партнёр"
        for tbl in ("inst", "bills", "goals", "members", "debts"):  # личные записи переносим в общий бюджет
            self.s.x(f"update {tbl} set user=? where user=?", owner, me)
        self.s.x("update tx set member=coalesce(member, ?), user=? where user=?", name, owner, me)
        self.s.set_user(me, household=owner)
        self.s.x("delete from tokens where token=?", "f" + code)
        oname = self.s.user(owner).get("name") or ""
        return [{"text": self.L(f"Готово: у вас общий бюджет{' с ' + oname if oname else ''}. Ваши записи перенесены. "
                                f"Пишите траты как обычно — я подпишу, кто потратил.",
                                f"Дайын: ортақ бюджет{' ' + oname + ' екеуіңізге' if oname else ''}. Жазбаларыңыз көшірілді. "
                                f"Шығынды әдеттегідей жазыңыз — кім жұмсағанын белгілеймін.")}]

    def on_fam_leave(self, uid, text, now, u):
        me = self.sender
        if me == uid:
            if not self.shared(uid):
                return [{"text": self.L("У вас личный бюджет.", "Сізде жеке бюджет.")}]
            return [{"text": self.L("Вы создали общий бюджет. Чтобы отключить человека, пусть он напишет «выйти из семьи».",
                                    "Ортақ бюджетті сіз аштыңыз. Адамды ажырату үшін ол «отбасыдан шығу» деп жазсын.")}]
        self.s.set_user(me, household=None)
        return [{"text": self.L("Вы вышли из общего бюджета. Прежние общие записи остались в семье.",
                                "Ортақ бюджеттен шықтыңыз. Бұрынғы ортақ жазбалар отбасында қалды.")}]

    def family(self, hid, now):
        u = self.s.user(hid)
        start, nxt = self.period(u, now.date())
        a = datetime.combine(start, datetime.min.time())
        spent = {r["member"] or "": r["s"] for r in self.s.q(
            "select member, sum(amount) s from tx where user=? and kind='exp' and ts>=? group by member", hid, a.isoformat())}
        shared = bool(self.partners(hid))
        own = spent.pop(u.get("name") or "", 0) if u.get("name") else 0
        if not shared:  # бюджет на одном телефоне: траты без имени — ваши
            own += spent.pop("", 0)
        people = [{"name": u.get("name") or self.L("Я", "Мен"), "relation": None, "income": u.get("income"), "payday": u.get("payday"),
                   "spent": own, "me": True}]
        for p in self.partners(hid):
            people.append({"name": p["name"] or self.L("Партнёр", "Серіктес"), "relation": None, "income": None, "payday": None,
                           "spent": spent.pop(p["name"] or "", 0), "whatsapp": True})
        for m in self.members(hid):
            people.append({**m, "spent": spent.pop(m["name"], 0)})
        common = spent.pop("", 0) + sum(spent.values())
        return {"people": people, "common": common, "shared": shared,
                "goals": [g for g in self.goals_full(hid) if g.get("family")]}

    def on_fam_list(self, uid, text, now, u):
        f = self.family(uid, now)
        if len(f["people"]) == 1:
            return [{"text": self.L("В семье пока только вы. Добавить: «добавь в семью Ерлан муж доход 300000, 5 числа». "
                                    "Общий бюджет с другим номером WhatsApp: «пригласить в семью».",
                                    "Отбасында әзірге тек сізсіз. Қосу: «отбасыға қос Ерлан күйеу табыс 300000, 5-і». "
                                    "Басқа WhatsApp нөмірімен ортақ бюджет: «отбасын шақыру».")}]
        lines = []
        for p in f["people"]:
            inc = f" · доход {self.fmt(p['income'])}" if p.get("income") else ""
            lines.append(f"{p['name']}{' (' + p['relation'].lower() + ')' if p.get('relation') else ''}: {self.L('потрачено', 'жұмсалды')} {self.fmt(p['spent'])}{inc}")
        if f["common"]:
            lines.append(self.L(f"Общие траты: {self.fmt(f['common'])}", f"Ортақ шығын: {self.fmt(f['common'])}"))
        return [{"text": self.L("*Семья, с начала месяца:*\n", "*Отбасы, ай басынан:*\n") + "\n".join(lines)}]

    # ------------------------------------------------------------- подписки
    def subs(self, hid):
        return self.s.q("select * from bills where user=? and active=1 and kind='sub'", hid)

    def sub_candidates(self, hid, now):
        """Повторяющиеся списания, которые похожи на подписки и ещё не добавлены."""
        have = [nlu.norm(b["name"]) for b in self.s.q("select name from bills where user=? and active=1", hid)]
        txs = self.s.q("select * from tx where user=? and kind='exp' and ts>=?", hid, (now - timedelta(days=100)).isoformat())
        groups = {}
        for t in txs:
            note = nlu.norm(re.sub(r"\((apple pay|чек|выписка)\)", "", t["note"] or ""))
            key = next((k for k in KNOWN_SUBS if k in note), None)
            if not key:
                key = re.sub(r"[\d\s.,₸]+", " ", note).strip()
                if not key or len(key) < 3:
                    continue
                key = " ".join(key.split()[:2])
            groups.setdefault(key, []).append(t)
        out = []
        for key, ts in groups.items():
            if any(key in h or h in key for h in have):
                continue
            months = {t["ts"][:7] for t in ts}
            amts = [t["amount"] for t in ts]
            known = key in KNOWN_SUBS
            regular = len(months) >= 2 and len(ts) == len(months) and max(amts) <= min(amts) * 1.1
            if known or regular:
                last = max(ts, key=lambda t: t["ts"])
                out.append({"name": cap(key), "amount": last["amount"], "day": int(last["ts"][8:10]), "times": len(ts)})
        return sorted(out, key=lambda c: -c["amount"])[:5]

    def on_sub_add(self, uid, text, now, u):
        amount = nlu.money(text)
        day = nlu.day_of_month(text) or now.day
        name = nlu.strip_noise(re.sub(r"(подписк\w*|жазылым\w*)", " ", text, flags=re.I))
        name = cap(self.orig_case(name, text)) or "Подписка"
        self.s.x("insert into bills(user,name,amount,day,active,kind) values(?,?,?,?,1,'sub')", uid, name, amount, day)
        total = sum(b["amount"] for b in self.subs(uid))
        return [{"text": self.L(f"Добавил подписку *{name}* — {self.fmt(amount)}, {day} числа. Напомню за 2 дня, чтобы успели отключить, если не нужна.\n"
                                f"Все подписки: {self.fmt(total)} в месяц, {self.fmt(total * 12)} в год.",
                                f"*{name}* жазылымы қосылды — {self.fmt(amount)}, {day}-і. Керек болмаса өшіріп үлгеру үшін 2 күн бұрын ескертемін.\n"
                                f"Барлық жазылым: айына {self.fmt(total)}, жылына {self.fmt(total * 12)}.")}]

    def on_sub_del(self, uid, text, now, u):
        t = nlu.norm(text)
        for b in self.subs(uid):
            if nlu.norm(b["name"]) in t or any(w in t for w in nlu.norm(b["name"]).split() if len(w) > 2):
                self.s.x("update bills set active=0 where id=?", b["id"])
                return [{"text": self.L(f"Убрал *{b['name']}* из подписок. Экономия {self.fmt(b['amount'] * 12)} в год. "
                                        f"Не забудьте отменить её и в самом сервисе.",
                                        f"*{b['name']}* жазылымдардан алынды. Жылына {self.fmt(b['amount'] * 12)} үнем. Сервистің өзінде де өшіруді ұмытпаңыз.")}]
        return [{"text": self.L("Не нашёл такую подписку. Список: «мои подписки».", "Мұндай жазылым жоқ. Тізім: «жазылымдарым».")}]

    def on_sub_list(self, uid, text, now, u):
        ss, cand = self.subs(uid), self.sub_candidates(uid, now)
        if not ss and not cand:
            return [{"text": self.L("Подписок нет. Добавить: «подписка Netflix 4990 15 числа».", "Жазылым жоқ. Қосу: «Netflix жазылымы 4990 15-і».")}]
        lines = [f"{b['name']}: {self.fmt(b['amount'])}, {b['day']} {self.L('числа', '-і')}" for b in ss]
        total = sum(b["amount"] for b in ss)
        msg = self.L("*Подписки:*\n", "*Жазылымдар:*\n") + ("\n".join(lines) if lines else "—")
        if ss:
            msg += self.L(f"\nИтого {self.fmt(total)} в месяц, {self.fmt(total * 12)} в год.", f"\nБарлығы айына {self.fmt(total)}, жылына {self.fmt(total * 12)}.")
        if cand:
            msg += self.L("\n\nПохоже на подписки:\n", "\n\nЖазылымға ұқсайды:\n") + "\n".join(
                f"{c['name']} — {self.fmt(c['amount'])}" for c in cand)
            msg += self.L(f"\nДобавить: «подписка {cand[0]['name']} {cand[0]['amount']} {cand[0]['day']} числа».",
                          f"\nҚосу: «{cand[0]['name']} жазылымы {cand[0]['amount']} {cand[0]['day']}-і».")
        return [{"text": msg}]

    # ------------------------------------------------------------- долги
    def debts(self, hid):
        return self.s.q("select * from debts where user=? and closed=0 order by id", hid)

    def person(self, text, hid):
        t = nlu.norm(text)
        for d in self.s.q("select distinct person from debts where user=?", hid):
            if re.search(r"(?<!\w)" + re.escape(stem(d["person"])), t):
                return d["person"]
        for rel, pat in RELATIONS:
            if re.search(r"(?<!\w)(" + pat + r")\w*", t):
                return rel
        words = [w for w in re.findall(r"[a-zа-яәғқңөұүһі]+", t) if w not in STOP and w not in ("мая", "май")
                 and not any(w.startswith(m) for m in nlu.MONTHS if len(m) >= 4)]
        if not words:
            return None
        w = words[0]
        w = re.sub(r"(дан|ден|тан|тен|нан|нен|ға|ге|қа|ке)$", "", w) if len(w) > 5 else w  # казахские падежи
        if re.search(r"(?<!\w)у\s+" + re.escape(w), t) and len(w) > 4:  # «у Ерлана» → Ерлан
            w = re.sub(r"[аяыи]$", "", w)
        elif len(w) > 4:  # «Ерлану» → Ерлан
            w = re.sub(r"[ую]$", "", w)
        return cap(self.orig_case(w, text))

    def on_debt_add(self, uid, text, now, u):
        t = nlu.norm(text)
        amount = nlu.money(text)
        took = bool(re.search(r"(занял|заняла|взял|взяла|одолжил\w* у|қарыз ал)", t) or re.search(r"(?<!\w)у\s+\w+", t) and "в долг" in t and not re.search(r"(?<!\w)дал", t))
        who = self.person(text, uid)
        if not who:
            return [{"text": self.L("У кого или кому? Например: «дал в долг Ерлану 20000 до 25 числа».",
                                    "Кімге немесе кімнен? Мысалы: «Ерланға 20000 қарызға бердім 25-іне дейін».")}]
        due = nlu.deadline(text, now.date())
        day = nlu.day_of_month(text)
        if not due and day:
            due = date(now.year, now.month, min(day, 28)) if day >= now.day else (date(now.year, now.month, 1) + timedelta(days=32)).replace(day=min(day, 28))
        self.s.x("insert into debts(user,person,dir,amount,left_,due,created) values(?,?,?,?,?,?,?)",
                 uid, who, "in" if took else "out", amount, amount, due.isoformat() if due else None, now.isoformat())
        when = self.L(f" до {due:%d.%m}", f" {due:%d.%m} дейін") if due else ""
        if took:
            msg = self.L(f"Записал: вы должны *{who}* {self.fmt(amount)}{when}. Напомню заранее.",
                         f"Жаздым: сіз *{who}* алдында {self.fmt(amount)} қарызсыз{when}. Алдын ала ескертемін.")
        else:
            msg = self.L(f"Записал: *{who}* должен вам {self.fmt(amount)}{when}." + (" В срок напомню." if due else ""),
                         f"Жаздым: *{who}* сізге {self.fmt(amount)} қарыз{when}." + (" Мерзімінде ескертемін." if due else ""))
        return [{"text": msg + self.L("\nКогда вернут: «Ерлан вернул 5000». Список: «мои долги».", "\nҚайтарғанда: «Ерлан 5000 қайтарды». Тізім: «қарыздарым».")}]

    def on_debt_ret(self, uid, text, now, u):
        t = nlu.norm(text)
        amount = nlu.money(text)
        i_return = bool(re.match(r"^(вернул|вернула|отдал|отдала|қайтардым)", t) or "қайтардым" in t)
        who = self.person(text, uid)
        cand = [d for d in self.debts(uid) if d["dir"] == ("in" if i_return else "out")]
        d = next((d for d in cand if who and stem(d["person"]) == stem(who)), None) or (cand[0] if len(cand) == 1 else None)
        if not d:
            return [{"text": self.L("Не нашёл такой долг. Список: «мои долги».", "Мұндай қарыз табылмады. Тізім: «қарыздарым».")}]
        left = max(0, d["left_"] - amount)
        self.s.x("update debts set left_=?, closed=? where id=?", left, 1 if left == 0 else 0, d["id"])
        if left == 0:
            return [{"text": self.L(f"Долг с *{d['person']}* закрыт полностью.", f"*{d['person']}* қарызы толық жабылды.")}]
        return [{"text": self.L(f"Отметил {self.fmt(amount)}. Осталось {self.fmt(left)} из {self.fmt(d['amount'])}.",
                                f"{self.fmt(amount)} белгіленді. Қалғаны {self.fmt(left)} / {self.fmt(d['amount'])}.")}]

    def on_debt_list(self, uid, text, now, u):
        ds = self.debts(uid)
        if not ds:
            return [{"text": self.L("Долгов нет. Записать: «дал в долг Ерлану 20000 до 25 числа» или «занял у Айгуль 15000».",
                                    "Қарыз жоқ. Жазу: «Ерланға 20000 қарызға бердім» немесе «Айгүлден 15000 қарыз алдым».")}]
        out = [d for d in ds if d["dir"] == "out"]
        inn = [d for d in ds if d["dir"] == "in"]
        due = lambda d: f" (до {d['due'][8:10]}.{d['due'][5:7]})" if d["due"] else ""
        msg = ""
        if out:
            msg += self.L("*Вам должны:*\n", "*Сізге қарыз:*\n") + "\n".join(f"{d['person']}: {self.fmt(d['left_'])}{due(d)}" for d in out)
            msg += self.L(f"\nВсего {self.fmt(sum(d['left_'] for d in out))}", f"\nБарлығы {self.fmt(sum(d['left_'] for d in out))}")
        if inn:
            msg += ("\n\n" if msg else "") + self.L("*Вы должны:*\n", "*Сіздің қарызыңыз:*\n") + "\n".join(f"{d['person']}: {self.fmt(d['left_'])}{due(d)}" for d in inn)
        return [{"text": msg}]

    def debt_reminders(self, hid, today):
        out = []
        for d in self.debts(hid):
            if not d["due"]:
                continue
            delta = (date.fromisoformat(d["due"]) - today).days
            if delta in (0, 1) and self.s.once(hid, f"debt:{d['id']}:{delta}"):
                when = self.L("Сегодня" if delta == 0 else "Завтра", "Бүгін" if delta == 0 else "Ертең")
                out.append({"text": self.L(f"{when} срок: *{d['person']}* должен вернуть {self.fmt(d['left_'])}." if d["dir"] == "out"
                                           else f"{when} срок: вернуть *{d['person']}* {self.fmt(d['left_'])}.",
                                           f"{when} мерзім: *{d['person']}* {self.fmt(d['left_'])} қайтаруы керек." if d["dir"] == "out"
                                           else f"{when} мерзім: *{d['person']}* {self.fmt(d['left_'])} қайтару.")})
        return out

    # ------------------------------------------------------------- чеки и выписки
    def handle_file(self, uid, path, mime, now=None, name=None):
        """Фото чека, PDF-чек или выписка любого банка (PDF/CSV) из чата/приложения."""
        now = now or datetime.now()
        self.s.user(uid, name)
        self.sender, hid = uid, self.hid(uid)
        self.set_lang(self.s.user(uid).get("lang"))
        member = self.s.user(uid).get("name") if self.shared(hid) else None
        mime = mime or ""
        if "pdf" in mime:
            text = receipt.pdf_text(path)
        elif "csv" in mime or mime.startswith("text/"):
            text = open(path, encoding="utf-8", errors="replace").read()
        else:
            text = receipt.ocr_image(path)
        self.s.log(uid, "in", f"[файл {mime}]")
        paid = self.pay_receipt(uid, text, now) if text and len(text) < 3000 else None  # чек оплаты Qazna Plus
        rows = [] if paid else receipt.parse_statement(text) if text else []
        if paid:
            out = paid
        elif rows:
            added = 0
            for r in rows:
                note = f"{r['details'][:60]} (выписка{' ' + r['bank'] if r['bank'] else ''})"
                if self.s.q("select 1 from tx where user=? and ts like ? and amount=? and note=?", hid, r["date"].strftime("%Y-%m-%d") + "%", r["amount"], note):
                    continue  # повторная загрузка той же выписки — без дублей
                cat = nlu.category(r["details"])
                if cat == "Другое" and re.search(r"перевод|аудар|transfer", (r["op"] + " " + r["details"]).lower()):
                    cat = "Переводы"
                self.s.add_tx(hid, r["date"], r["amount"], "exp", cat, note, member)
                added += 1
            total = sum(r["amount"] for r in rows)
            bank = rows[0]["bank"]
            out = [{"text": self.L(f"Выписка{' ' + bank if bank else ''} загружена: {len(rows)} списаний на {self.fmt(total)}, новых записал {added}. "
                                   f"Повторы пропустил. Пополнения и поступления не трогаю — доход пишите отдельно.",
                                   f"{bank + ' ' if bank else ''}Үзінді жүктелді: {len(rows)} шығын, {self.fmt(total)}, жаңасы {added}. "
                                   f"Қайталанғандары өткізілді. Түсімдерді жазбаймын — табысты бөлек жазыңыз.")}]
        else:
            r = receipt.parse_receipt(text, now) if text else {"total": None}
            if not r["total"]:
                out = [{"text": self.L("Не смог разобрать сумму на чеке. Напишите её сами, например «продукты 4500», "
                                       "или пришлите фото ровнее и ближе.",
                                       "Чектегі соманы оқи алмадым. Өзіңіз жазыңыз, мысалы «азық-түлік 4500», "
                                       "немесе фотоны түзу әрі жақынырақ жіберіңіз.")}]
            else:
                cat = nlu.category(r["merchant"] + " " + text[:400])
                self.s.add_tx(hid, r["date"] or now, r["total"], "exp", cat, f"{r['merchant'] or 'чек'} (чек)", member)
                out = [{"text": self.L("По чеку: ", "Чек бойынша: ") + self._spent(hid, now, cat, r["total"], r["merchant"])
                        + self.L("\nНе так? Напишите «отмени».", "\nҚате болса: «болдырма».")}]
        for o in out:
            self.s.log(uid, "out", o["text"])
        return out


