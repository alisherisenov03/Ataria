"""Логика помощника Qazna. Канал-независимо: handle() получает текст, возвращает список ответов
[{"text": ...} | {"image": путь, "caption": ...}]. Используется WhatsApp-вебхуком, Telegram, симулятором и приложением.
"""
import calendar
import re
import json
import os
from datetime import date, datetime, timedelta

import goals
import nlu
import render
from more import MoreMixin
from social import SocialMixin
from store import Store

# Адрес, по которому клиент открывает приложение (в проде — домен; локально — dev-сервер).
PUBLIC_URL = os.environ.get("PUBLIC_URL", "http://127.0.0.1:8090").rstrip("/")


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
        "• «копилка iPhone 500000 к 1 марта», потом «отложила 16000 на iPhone»\n"
        "• «подписка Netflix 4990 15 числа»\n"
        "• «дал в долг Ерлану 20000 до 25 числа», «Ерлан вернул 5000»\n"
        "• «добавь в семью Тимур сын», «кроссовки 25000 для Тимура»\n"
        "• пришлите фото чека или PDF-выписку Kaspi — запишу сам\n\n"
        "Спросите: «сколько можно тратить», «отчёт», «рассрочки», «цели», «платежи», «подписки», «долги», «семья».\n"
        "Общий бюджет с мужем/женой: «пригласить в семью». Приложение: «вход».\n"
        "Ошиблись — напишите «отмена».")

HELP_KK = ("Мен — *Qaz*, Qazna-дағы ақша көмекшіңізбін.\n\n"
           "Қалай ыңғайлы болса, солай жазыңыз немесе айтыңыз:\n"
           "• «азық-түлік 4500», «такси 2000», «кофе 1 200»\n"
           "• «жалақы 350000, 10-ы»\n"
           "• «телефон бөліп төлеу 12400 ай сайын 21-і, 12 айға, 3 ай қалды»\n"
           "• «балабақша 25000 әр айдың 24-і еске сал»\n"
           "• «iPhone-ға жинаймын 500000 1 наурызға дейін», кейін «iPhone-ға 16000 салдым»\n"
           "• «Netflix жазылымы 4990 15-і»\n"
           "• «Ерланға 20000 қарызға бердім», «Ерлан 5000 қайтарды»\n"
           "• «отбасыға қос Тимур ұл»\n"
           "• чектің фотосын немесе Kaspi үзіндісін (PDF) жіберіңіз — өзім жазамын\n\n"
           "Сұраңыз: «бүгін қанша жұмсауға болады», «апталық есеп», «бөліп төлеулерім», «мақсаттарым», «төлемдерім», «жазылымдарым», «қарыздарым», «отбасы».\n"
           "Жұбайыңызбен ортақ бюджет: «отбасын шақыру». Қосымша: «кіру».\n"
           "Қателессеңіз — «қате» деп жазыңыз.")


PLUS_INTENTS = {"today", "inst_add", "inst_list", "bill_add", "bills_list", "fam_add", "fam_invite", "fam_list", "sub_add", "sub_list"}


MODEL_RE = re.compile(r"(?i)(?<!\w)(айфон|iphone|ифон|samsung|самсунг|galaxy|xiaomi|redmi|pixel|macbook|макбук|ipad|айпад|"
                      r"playstation|плейстейшн|ps|пс|зы(?=\s?[345])|xbox|apple watch)\s?(s|a|z|pro|air)?\s?\d{1,2}(?!\d)(\s+(pro max|про макс|pro|про|plus|плюс|max|макс|ultra|ультра|mini|мини|air|fe))?(?!\w)")


class Assistant(SocialMixin, MoreMixin):
    fmt = staticmethod(fmt)

    def __init__(self, store=None, out_dir=None):
        self.s = store or Store()
        self.out = out_dir or render.OUT
        self.lang = "ru"
        self.sender = None  # чей номер пишет (в семье может отличаться от хозяйства)

    def L(self, ru, kk):
        """Ответ на языке пользователя."""
        return kk if self.lang == "kk" else ru

    def set_lang(self, lang):
        self.lang = lang or "ru"
        render.LANG = self.lang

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
                items.append({"kind": "sub" if b.get("kind") == "sub" else "bill", "id": b["id"], "name": b["name"], "sum": b["amount"],
                              "date": d, "note": "подписка" if b.get("kind") == "sub" else "ежемесячно"})
        return sorted(items, key=lambda x: x["date"])

    def is_paid(self, uid, kind, oid, d):
        kind = "bill" if kind == "sub" else kind
        return bool(self.s.q("select 1 from sent where user=? and key=?", uid, f"paid:{kind}:{oid}:{d:%Y-%m}"))

    def budget(self, uid, now):
        u = self.s.user(uid)
        today = now.date()
        start, nxt = self.period(u, today)
        a, b = datetime.combine(start, datetime.min.time()), datetime.combine(nxt, datetime.min.time())
        incs = self.s.tx_between(uid, a, b, "inc")
        income = sum(t["amount"] for t in incs if not t.get("member")) or (u.get("income") or 0)
        for m in self.members(uid):  # доходы близких: факт за период или плановый
            income += sum(t["amount"] for t in incs if t.get("member") == m["name"]) or (m["income"] or 0)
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
        # первое сообщение нового человека в WhatsApp: к ответу добавляем личную ссылку на приложение с меткой,
        # чтобы в аналитике было видно, сколько людей дошли из чата до приложения
        fresh = uid.isdigit() and not self.s.q("select 1 from log where user=? limit 1", uid)
        out = self._handle(uid, text, now, name)
        if fresh and self.s.q("select 1 from users where id=?", uid):
            # новичок (чаще всего с сайта или рекламы): короткое знакомство и сразу ссылка на приложение,
            # а длинный список команд — по слову «помощь». Если он сразу написал трату — она уже записана выше.
            link = f"{PUBLIC_URL}/app/?t={self.s.new_token(uid, 'app')}&utm_source=whatsapp&utm_medium=bot"
            u = self.s.user(uid)
            hi = (", " + u["name"].split()[0]) if u.get("name") else ""
            intro = {"text": self.L(
                f"Привет{hi}! Я *Qaz* — помогаю вести бюджет прямо здесь, в WhatsApp. Пишите или говорите голосом, как другу: "
                f"«продукты 4500», «такси 2000», «рассрочка телефон 15000 6 месяцев» — я всё запишу и посчитаю.\n\n"
                f"*Ваше приложение Qazna* — там графики, копилки, платежи и семья. Всё, что вы пишете здесь, сразу видно там:\n{link}\n"
                f"Ссылка личная — не пересылайте её.\n\n"
                f"С чего начать: напишите зарплату и когда она приходит, например «зарплата 350000 10 числа». Все возможности — слово «помощь».",
                f"Сәлем{hi}! Мен — *Qaz*, бюджетті осы жерде, WhatsApp-та жүргізуге көмектесемін. Досыңызға жазғандай жазыңыз немесе айтыңыз: "
                f"«азық-түлік 4500», «такси 2000», «телефон бөліп төлеу 15000 6 ай» — бәрін жазып, есептеймін.\n\n"
                f"*Qazna қосымшаңыз* — онда графиктер, жинақтар, төлемдер және отбасы. Мұнда жазғаныңыздың бәрі онда бірден көрінеді:\n{link}\n"
                f"Сілтеме жеке — ешкімге жібермеңіз.\n\n"
                f"Неден бастау керек: жалақыңыз бен оның түсетін күнін жазыңыз, мысалы «жалақы 350000, 10-ы». Барлық мүмкіндіктер — «көмек» сөзі.")}
            self.s.log(uid, "out", intro["text"])
            save = {"text": self.L("Сохраните мой контакт ниже — тогда в списке чатов будет «Qazna», а не номер.",
                                   "Төмендегі контактімді сақтаңыз — сонда чаттар тізімінде нөмір емес, «Qazna» көрінеді.")}
            if nlu.intent(text) == "help":  # «Привет, Qaz!» с сайта: вместо длинной справки — картинка и знакомство
                out = [r for r in out if "image" in r][:1]
            out = list(out) + [intro, save, {"contact": True, "text": ""}]
        return out

    def _handle(self, uid, text, now=None, name=None):
        now = now or datetime.now()
        u = self.s.user(uid, name)
        if name and not u.get("name"):  # имя из профиля WhatsApp, если клиент ещё не задал своё
            self.s.set_user(uid, name=name[:40])
            u["name"] = name[:40]
        self.s.log(uid, "in", text)
        lang = nlu.lang(text)
        if lang and lang != u.get("lang"):
            self.s.set_user(uid, lang=lang)
        self.set_lang(lang or u.get("lang"))
        m = re.fullmatch(r"\s*(?:привязать|байланыстыру)\s+([0-9a-fA-F]{6})\s*", text)
        if m and uid.isdigit():  # номер WhatsApp ↔ аккаунт на сайте (код из профиля)
            out = self.link_wa(uid, m.group(1))
            for r in out:
                self.s.log(uid, "out", r["text"])
            return out
        low = text.strip().lower().replace("ё", "е")
        if re.fullmatch(r"(контакт|визитка|сохранить контакт|байланыс|визитка жібер)[.!?]*", low):
            return [{"text": self.L("Сохраните контакт — в списке чатов будет «Qazna».", "Контактіні сақтаңыз — чаттар тізімінде «Qazna» көрінеді.")},
                    {"contact": True, "text": ""}]
        if re.fullmatch(r"(удалить|удали|сотри)( все| всё)? мои данные|деректерімді өшіру", low):
            out = [{"text": self.L("Удалить все ваши записи, цели, платежи и переписку с Qaz без возможности восстановить? "
                                   "Если да — напишите: удалить навсегда",
                                   "Барлық жазбаларыңызды, мақсаттарыңызды және Qaz-бен хат алмасуды қайтарусыз өшіру керек пе? "
                                   "Иә болса — жазыңыз: біржола өшіру")}]
            self.s.log(uid, "out", out[0]["text"])
            return out
        if low in ("удалить навсегда", "біржола өшіру"):
            if self.s.wipe(uid):
                return [{"text": self.L("Готово: все ваши данные удалены. Если захотите вернуться — просто напишите мне.",
                                        "Дайын: барлық деректеріңіз өшірілді. Қайта оралғыңыз келсе — жай ғана жазыңыз.")}]
            return [{"text": self.L("Готово: ваш номер и переписка удалены. Записи общего бюджета остались в приложении — "
                                    "удалить их можно там: «Я» → «Удалить мои данные».",
                                    "Дайын: нөміріңіз бен хат алмасу өшірілді. Ортақ бюджет жазбалары қосымшада қалды — "
                                    "оларды сол жерден өшіруге болады: «Я» → «Удалить мои данные».")}]
        it = nlu.intent(text)
        if it == "unknown" or (it == "expense" and nlu.category(text) == "Другое" and len(nlu.norm(text).split()) > 1):
            import stt  # не понял — просим ИИ переписать фразу в понятную команду и разбираем её обычным путём
            fixed = stt.rewrite(text)
            if fixed and nlu.intent(fixed) != "unknown" and (it == "unknown" or nlu.money(fixed) == nlu.money(text)):
                text, it = fixed, nlu.intent(fixed)
        if it in ("expense", "goal_dep", "income", "unknown") and nlu.money(text):  # «пополнил Kaspi 50000» без слова «депозит»
            hid0 = u.get("household") or uid
            t0 = nlu.norm(text)
            named = [d for d in self.s.q("select name from deposits where user=?", hid0)
                     if any(re.search(rf"(?<!\w){re.escape(w)}", t0) for w in nlu.norm(d["name"]).split() if len(w) > 2)]
            if named and re.search(r"(пополн|доложил|снял|сняла|забрал|вывел|салдым|қостым|толықтыр|алдым|шештім)", t0):
                it = "dep_take" if re.search(r"(снял|сняла|забрал|вывел|алдым|шештім)", t0) else "dep_top"
        self.sender = uid
        hid = u.get("household") or uid  # общий бюджет семьи
        self.plus = self.is_plus(uid)
        if not self.plus and (it in PLUS_INTENTS or (it == "goal_add" and self.s.q("select 1 from goals where user=? limit 1", hid))):
            out = [self.paywall()]
            self.s.log(uid, "out", out[0]["text"])
            return out
        self.who = u.get("name") if self.shared(hid) else None  # подпись «кто потратил»
        out = getattr(self, "on_" + it)(hid, text, now, self.s.user(hid))
        for r in out:
            self.s.log(uid, "out", r.get("text") or r.get("caption") or r.get("image"))
        return out

    def on_help(self, uid, text, now, u):
        first = not self.s.q("select 1 from tx where user=? limit 1", uid)
        msg = self.L(HELP, HELP_KK)
        if first:
            msg += self.L("\n\nДля старта напишите сумму зарплаты и день, когда она приходит. Например: «зарплата 350000, 10 числа».",
                          "\n\nБастау үшін жалақыңыздың сомасын және қай күні түсетінін жазыңыз. Мысалы: «жалақы 350000, 10-ы».")
        return [{"image": render.mascot_card(self.out, self.L("Сәлем! Я Qaz", "Сәлем! Мен Qaz"),
                                             self.L("Помогу держать деньги под присмотром", "Ақшаңызды бақылауға көмектесемін")), "caption": ""},
                {"text": msg}]

    def on_unknown(self, uid, text, now, u):
        return [{"text": self.L("Не понял сумму. Напишите, например: «продукты 4500» или «такси 2000». Список команд — «помощь».",
                                "Соманы түсінбедім. Мысалы, былай жазыңыз: «азық-түлік 4500» немесе «такси 2000». Командалар тізімі — «көмек».")}]

    def on_undo(self, uid, text, now, u):
        t = self.s.last_tx(uid)
        if not t:
            return [{"text": self.L("Пока нечего отменять.", "Әзірге болдырмайтын ештеңе жоқ.")}]
        self.s.del_tx(t["id"])
        if t["kind"] == "save":  # пополнение копилки или вклада: вернуть сумму обратно
            table = "deposits" if t["category"] == "Депозит" else "goals" if t["category"] == "Копилка" else None
            if table:
                col = "amount" if table == "deposits" else "saved"
                r = self.s.q(f"select id from {table} where user=? and name=? order by id desc limit 1", uid, t["note"])
                if r:
                    self.s.x(f"update {table} set {col}=max(0,{col}-?) where id=?", t["amount"], r[0]["id"])
        return [{"text": self.L("Удалил", "Өшірдім") + f": {t['note'] or render.T(t['category'])} {fmt(t['amount'])}."}]

    def on_login(self, uid, text, now, u):
        if not self.sender.isdigit():
            return [{"text": self.L("Вы уже в приложении.", "Сіз қосымшадасыз.")}]
        link = f"{PUBLIC_URL}/app/?t={self.s.new_token(self.sender, 'app')}"
        return [{"text": self.L(f"Ваша личная ссылка на приложение:\n{link}\n\nТраты из WhatsApp и из приложения — в одном месте. Не пересылайте ссылку: по ней видны ваши траты.",
                                f"Қосымшаға жеке сілтемеңіз:\n{link}\n\nWhatsApp пен қосымшадағы шығындар бір жерде. Сілтемені ешкімге жібермеңіз: ол арқылы шығындарыңыз көрінеді.")}]

    def add_payment(self, uid, amount, merchant, now=None, source="Apple Pay", card=""):
        """Оплата, пришедшая автоматически (команда «Транзакция» на iPhone)."""
        now = now or datetime.now()
        u = self.s.user(uid)
        self.set_lang(u.get("lang"))
        hid = u.get("household") or uid
        merchant = (merchant or "").strip()[:80]
        cat = nlu.category(merchant) if merchant else "Другое"
        card = (card or "").strip()[:40] or None
        self.s.add_tx(hid, now, amount, "exp", cat, f"{merchant} ({source})" if merchant else source,
                      u.get("name") if self.shared(hid) else None, card)
        msg = self._spent(hid, now, cat, amount, merchant) + self.cb_hint(hid, now, cat, amount, card)
        self.s.log(uid, "out", msg)
        return [{"text": msg}]

    def on_expense(self, uid, text, now, u):
        amount = nlu.money(text)
        cat = nlu.category(text)
        m = self.find_member(uid, text)
        self.s.add_tx(uid, now, amount, "exp", cat, text.strip()[:120], m["name"] if m else self.who)
        msg = self._spent(uid, now, cat, amount)
        if m:
            msg = msg.replace("*.", f"* · {m['name']}.", 1)
        return [{"text": msg + self.cb_hint(uid, now, cat, amount)}]

    def _spent(self, uid, now, cat, amount, merchant=""):
        b = self.budget(uid, now)
        where = f" · {merchant}" if merchant else ""
        msg = self.L("Записал", "Жаздым") + f": *{render.T(cat)} −{fmt(amount)}*{where}."
        if b["has_income"] and not getattr(self, "plus", True):
            msg += self.L("\nСколько можно тратить в день до зарплаты — в Qazna Plus.", "\nЖалақыға дейін күніне қанша жұмсауға болатыны — Qazna Plus-та.")
        elif b["has_income"]:
            if b["available"] >= 0:
                msg += self.L(f"\nДо зарплаты {b['days_left']} дн. Можно тратить *{fmt(b['per_day'])} в день*.",
                              f"\nЖалақыға дейін {b['days_left']} күн. Күніне *{fmt(b['per_day'])}* жұмсауға болады.")
            else:
                msg += self.L(f"\nВнимание: с учётом платежей не хватает *{fmt(-b['available'])}* до зарплаты. Напишите «сколько можно тратить» — подскажу, где сократить.",
                              f"\nНазар аударыңыз: төлемдерді ескергенде жалақыға дейін *{fmt(-b['available'])}* жетпейді. «Бүгін қанша жұмсауға болады» деп жазыңыз — қай жерден үнемдеуге болатынын айтамын.")
        else:
            msg += self.L("\nЧтобы я считал, сколько можно тратить в день, напишите зарплату и её день: «зарплата 350000, 10 числа».",
                          "\nКүніне қанша жұмсауға болатынын есептеуім үшін жалақыңызды және оның күнін жазыңыз: «жалақы 350000, 10-ы».")
        if cat == "Другое":
            msg += self.L("\n(Категорию не узнал — записал в «Другое».)", "\n(Санатын анықтай алмадым — «Басқа» санатына жаздым.)")
        return msg

    def on_income(self, uid, text, now, u):
        amount = nlu.money(text)
        day = nlu.day_of_month(text)
        m = self.find_member(uid, text)
        if m:  # доход близкого: «зарплата мужа 300000, 5 числа»
            if amount and day:
                self.s.x("update members set income=?, payday=? where id=?", amount, day, m["id"])
            if amount:
                self.s.add_tx(uid, now, amount, "inc", "Доход", text.strip()[:120], m["name"])
            b = self.budget(uid, now)
            return [{"text": self.L(f"Доход *{m['name']}* +{fmt(amount or 0)} учёл в общем бюджете"
                                    + (f", {day} числа каждый месяц" if day else "") + f". Можно тратить *{fmt(b['per_day'])} в день*.",
                                    f"*{m['name']}* табысы +{fmt(amount or 0)} ортақ бюджетке қосылды"
                                    + (f", ай сайын {day}-і" if day else "") + f". Күніне *{fmt(b['per_day'])}* жұмсауға болады.")}]
        out = []
        if day:
            self.s.set_user(uid, payday=day)
        if amount:
            if day:
                self.s.set_user(uid, income=amount)
            self.s.add_tx(uid, now, amount, "inc", "Доход", text.strip()[:120])
            out.append(self.L(f"Доход *+{fmt(amount)}* записал.", f"Табыс *+{fmt(amount)}* жазылды."))
        if day:
            out.append(self.L(f"Запомнил: зарплата приходит *{day} числа*. Буду считать бюджет от зарплаты до зарплаты.",
                              f"Есте сақтадым: жалақы күні — айдың *{day}* жұлдызы. Бюджетті жалақыдан жалақыға дейін есептеймін."))
        if not out:
            return [{"text": self.L("Напишите сумму: «зарплата 350000» и день: «зарплата 10 числа».",
                                    "Соманы және күнін жазыңыз: «жалақы 350000, 10-ы».")}]
        b = self.budget(uid, now)
        if b["has_income"] and getattr(self, "plus", True):
            out.append(self.L(f"С учётом обязательных платежей ({fmt(b['obl_sum'])}) можно тратить *{fmt(b['per_day'])} в день*.",
                              f"Міндетті төлемдерді ({fmt(b['obl_sum'])}) ескергенде күніне *{fmt(b['per_day'])}* жұмсауға болады."))
        return [{"text": "\n".join(out)}]

    def on_inst_add(self, uid, text, now, u):
        monthly = nlu.money(text)
        total, left = nlu.count_months(text)
        day = nlu.day_of_month(text)
        name = nlu.strip_noise(text).capitalize() or "Рассрочка"
        if not monthly or not total:
            return [{"text": self.L("Чтобы добавить рассрочку, напишите так: «рассрочка телефон 12400 из 12 осталось 3, 21 числа». "
                                    "Где 12400 — платёж в месяц, 12 — всего платежей.",
                                    "Бөліп төлеуді қосу үшін былай жазыңыз: «телефон бөліп төлеу 12400 ай сайын 21-і, 12 айға, 3 ай қалды». "
                                    "Мұндағы 12400 — айлық төлем, 12 — төлемдердің жалпы саны.")}]
        left = left if left is not None else total
        day = day or now.day
        self.s.x("insert into inst(user,name,monthly,total,paid,day) values(?,?,?,?,?,?)", uid, name, monthly, total, total - left, day)
        d = due_date(day, now.date())
        end = d
        for _ in range(left - 1):
            end = due_date(day, end + timedelta(days=1))
        return [{"text": self.L(f"Добавил рассрочку *{name}*: {fmt(monthly)} в месяц, осталось {left} из {total}.\n"
                                f"Следующий платёж {d:%d.%m}, последний — {end:%m.%Y}. Напомню за 2 дня и в день оплаты.",
                                f"*{name}* бөліп төлеуі қосылды: айына {fmt(monthly)}, қалған төлем: {left} / {total}.\n"
                                f"Келесі төлем {d:%d.%m}, соңғысы — {end:%m.%Y}. 2 күн бұрын және төлем күні еске саламын.")}]

    def on_bill_add(self, uid, text, now, u):
        amount = nlu.money(text)
        day = nlu.day_of_month(text)
        name = nlu.strip_noise(text).capitalize() or "Платёж"
        if not amount or not day:
            return [{"text": self.L("Напишите так: «напомни садик 25000 24 числа».", "Былай жазыңыз: «балабақша 25000 әр айдың 24-і еске сал».")}]
        self.s.x("insert into bills(user,name,amount,day) values(?,?,?,?)", uid, name, amount, day)
        return [{"text": self.L(f"Буду напоминать: *{name}* {fmt(amount)} каждый месяц {day} числа.",
                                f"Еске салып отырамын: *{name}* {fmt(amount)} — әр айдың {day} жұлдызы.")}]

    def on_goal_add(self, uid, text, now, u):
        quoted = re.search(r"«([^»]+)»", text)
        rest = text.replace(quoted.group(0), " ") if quoted else text
        target = nlu.money(rest) if quoted else self.goal_money(text)
        dl = nlu.deadline(rest, now.date())
        name = quoted.group(1).strip() if quoted else self.orig_case(nlu.strip_noise(text), text) or "Копилка"
        model = None if quoted else MODEL_RE.search(text)  # «айфон 16 про», «PS5», «Samsung S25 Ultra» — номер модели не теряем
        if model:
            name = re.sub(r"\s+", " ", model.group(0)).strip()
        name = goals.understand(name)["title"] or name  # «пс5», «зы5», «плойка» → PlayStation 5
        if name == name.lower():
            name = name[:1].upper() + name[1:]
        if not target:
            return [{"text": self.L("Напишите цель и сумму: «копилка iPhone 500000 к 1 марта».",
                                    "Мақсат пен соманы жазыңыз: «iPhone-ға жинаймын 500000 1 наурызға дейін».")}]
        fam = bool(re.search(r"(семейн|общ|для семьи|всей семьей|отбасы|ортақ)", nlu.norm(rest)))
        if fam and not quoted:
            name = re.sub(r"(?i)(?<!\w)(семейн\w*|общ\w*|для семьи|всей семь[её]й|отбасы\w*|ортақ)(?!\w)", " ", name)
            name = re.sub(r"\s+", " ", name).strip() or "Семья"
            name = name[:1].upper() + name[1:]
        self.s.x("insert into goals(user,name,target,saved,deadline,family) values(?,?,?,?,?,?)", uid, name, target, 0,
                 dl.isoformat() if dl else None, 1 if fam else 0)
        msg = self.L(f"Создал {'семейную ' if fam else ''}копилку *{name}* на {fmt(target)}.", f"{'Отбасылық ' if fam else ''}*{name}* жинағы ашылды: {fmt(target)}.")
        if fam:
            msg += self.L("\nПополнять может каждый: «Ерлан отложил 20000 на " + name + "». Покажу, кто сколько вложил.",
                          "\nӘркім сала алады: «Ерлан " + name + " жинағына 20000 салды». Кім қанша салғанын көрсетемін.")
        if dl:
            weeks = max(1, (dl - now.date()).days / 7)
            msg += self.L(f"\nЧтобы успеть к {dl:%d.%m.%Y}, откладывайте *{fmt(target / weeks)} в неделю*.",
                          f"\n{dl:%d.%m.%Y} дейін үлгеру үшін аптасына *{fmt(target / weeks)}* салып отырыңыз.")
        pic = goals.png(name)
        if pic:  # в WhatsApp сразу показываем картинку цели
            return [{"image": render.goal_card(self.out, name, target, pic), "caption": msg}]
        return [{"text": msg}]

    @staticmethod
    def goal_money(text):
        """Сумма без номера модели: «пс 5 300 000» — это 300 000, а не 5 300 000."""
        m = MODEL_RE.search(text)
        if not m:
            return nlu.money(text)
        v = nlu.money(text[:m.start()] + " | " + text[m.end():])
        return v or (nlu.money(text) if re.match(r"\s?\d{3}(?!\d)", text[m.end():]) else None)  # «на iphone 16 000»

    @staticmethod
    def orig_case(name, text):
        """Вернуть слова названия в том написании, как их ввёл человек (iPhone, а не iphone)."""
        import re
        out = []
        for w in name.split():
            m = re.search(re.escape(w), text.replace("ё", "е"), re.I)
            out.append(m.group(0) if m else w)
        return " ".join(out)

    # ---------- депозиты: сколько лежит и под какой процент; пополнения уходят в «отложено», как копилки
    def find_dep(self, uid, text):
        deps = self.s.q("select * from deposits where user=? order by id", uid)
        t = nlu.norm(text)
        for d in deps:
            if any(w in t for w in nlu.norm(d["name"]).split() if len(w) > 2):
                return d
        return deps[0] if len(deps) == 1 else None

    @staticmethod
    def dep_rate(text):
        m = re.search(r"(\d{1,2}(?:[.,]\d{1,2})?)\s*%", text)
        return float(m.group(1).replace(",", ".")) if m else None

    def dep_line(self, d):
        line = f"*{d['name']}* — {fmt(d['amount'])}"
        if d.get("rate"):
            line += self.L(f", {d['rate']:g}% годовых (≈ {fmt(d['amount'] * d['rate'] / 1200)} в месяц)",
                           f", жылдық {d['rate']:g}% (айына ≈ {fmt(d['amount'] * d['rate'] / 1200)})")
        return line

    def on_dep_add(self, uid, text, now, u):
        rate = self.dep_rate(text)
        amount = nlu.money(re.sub(r"\d{1,2}(?:[.,]\d{1,2})?\s*%", " ", text))
        name = self.orig_case(nlu.strip_noise(re.sub(r"\d{1,2}(?:[.,]\d{1,2})?\s*%", " ", text)), text) or "Депозит"
        name = name[:1].upper() + name[1:]
        d = self.find_dep(uid, text) if self.s.q("select 1 from deposits where user=? and lower(name)=lower(?)", uid, name) else None
        if d:  # тот же вклад — обновляем, сколько на нём лежит
            self.s.x("update deposits set amount=?, rate=coalesce(?, rate) where id=?", amount, rate, d["id"])
            d = self.s.q("select * from deposits where id=?", d["id"])[0]
            return [{"text": self.L("Обновил вклад: ", "Салым жаңартылды: ") + self.dep_line(d)}]
        self.s.x("insert into deposits(user,name,amount,rate,opened) values(?,?,?,?,?)", uid, name, amount, rate, now.date().isoformat())
        d = self.s.q("select * from deposits where user=? order by id desc limit 1", uid)[0]
        msg = self.L("Записал вклад: ", "Салым жазылды: ") + self.dep_line(d)
        msg += self.L(f"\nПополнение: «пополнил {name} 50000». Снятие: «снял с {name} 20000». Все вклады — «мои депозиты».",
                      f"\nТолықтыру: «{name} 50000 салдым». Алу: «{name} 20000 алдым». Барлығы — «депозиттер».")
        if not rate:
            msg += self.L(f"\nЕсли укажете ставку («депозит {name} 14%»), посчитаю доход в месяц.",
                          f"\nМөлшерлемені жазсаңыз («{name} депозит 14%»), айлық табысты есептеймін.")
        return [{"text": msg}]

    def on_dep_top(self, uid, text, now, u):
        d = self.find_dep(uid, text)
        amount = nlu.money(text)
        if not d:
            return [{"text": self.L("Не нашёл вклад. Сначала запишите его: «депозит Kaspi 500000 14%».",
                                    "Салым табылмады. Алдымен жазыңыз: «Kaspi депозит 500000 14%».")}]
        self.s.x("update deposits set amount=amount+? where id=?", amount, d["id"])
        self.s.add_tx(uid, now, amount, "save", "Депозит", d["name"], self.who)
        d = self.s.q("select * from deposits where id=?", d["id"])[0]
        return [{"text": self.L("Пополнил. ", "Толықтырылды. ") + self.dep_line(d)}]

    def on_dep_take(self, uid, text, now, u):
        d = self.find_dep(uid, text)
        amount = nlu.money(text)
        if not d:
            return [{"text": self.L("Не нашёл вклад. Все вклады — «мои депозиты».", "Салым табылмады. Барлығы — «депозиттер».")}]
        amount = min(amount, d["amount"])
        self.s.x("update deposits set amount=amount-? where id=?", amount, d["id"])
        d = self.s.q("select * from deposits where id=?", d["id"])[0]
        return [{"text": self.L(f"Снял {fmt(amount)}. ", f"{fmt(amount)} алынды. ") + self.dep_line(d)}]

    def on_dep_list(self, uid, text, now, u):
        deps = self.s.q("select * from deposits where user=? order by id", uid)
        if not deps:
            return [{"text": self.L("Вкладов пока нет. Запишите: «депозит Kaspi 500000 14%».", "Салымдар әзірге жоқ. Жазыңыз: «Kaspi депозит 500000 14%».")}]
        total = sum(d["amount"] for d in deps)
        return [{"text": self.L("Ваши вклады:\n", "Салымдарыңыз:\n") + "\n".join("• " + self.dep_line(d) for d in deps)
                 + self.L(f"\nВсего: *{fmt(total)}*", f"\nБарлығы: *{fmt(total)}*")}]

    def find_goal(self, uid, text):
        rows = self.s.q("select * from goals where user=?", uid)
        t = nlu.norm(text)
        quoted = re.search(r"«([^»]+)»", t)
        exact = [g for g in rows if quoted and nlu.norm(g["name"]) == quoted.group(1).strip()]
        if exact:
            return exact[0]
        alike = [(goals.same(quoted.group(1) if quoted else t, g["name"]), g) for g in rows]  # «на пс5» → «PlayStation 5»
        if any(k == 2 for k, _ in alike):
            return next(g for k, g in alike if k == 2)
        for g in rows:
            if nlu.norm(g["name"]) in t or any(w in t for w in nlu.norm(g["name"]).split() if len(w) > 2):
                return g
        near = [g for k, g in alike if k]
        return near[0] if len(near) == 1 else rows[0] if len(rows) == 1 else None

    def on_goal_dep(self, uid, text, now, u):
        amount = nlu.money(re.sub(r"«[^»]*»", " ", text)) if "«" in text else self.goal_money(text)
        g = self.find_goal(uid, text)
        if not amount:
            return [{"text": self.L("Сколько отложить? Например: «отложила 16000 на iPhone».", "Қанша салу керек? Мысалы: «iPhone-ға 16000 салдым».")}]
        if not g:
            return [{"text": self.L("Не нашёл копилку. Создайте: «копилка отпуск 300000 к 1 июня».",
                                    "Жинақ табылмады. Ашыңыз: «демалысқа жинаймын 300000 1 маусымға дейін».")}]
        m = self.find_member(uid, text)
        self.s.x("update goals set saved=saved+? where id=?", amount, g["id"])
        self.s.add_tx(uid, now, amount, "save", "Копилка", g["name"], m["name"] if m else self.who)
        g = self.s.q("select * from goals where id=?", g["id"])[0]
        pct = min(100, int(g["saved"] * 100 / g["target"]))
        out = [{"text": self.L(f"В копилке *{g['name']}*: {fmt(g['saved'])} из {fmt(g['target'])} — *{pct}%*.",
                               f"*{g['name']}* жинағында: {fmt(g['saved'])} / {fmt(g['target'])} — *{pct}%*.")}]
        if pct >= 100:
            out.append({"image": render.mascot_card(self.out, self.L("Цель достигнута!", "Мақсатқа жеттіңіз!"), f"{g['name']}: {fmt(g['saved'])}", "joy"),
                        "caption": self.L("Поздравляю!", "Құттықтаймын!")})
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
                    msg = self.L(f"Отметил платёж *{i['name']}* {fmt(i['monthly'])}. Осталось {left} из {i['total']}.",
                                 f"*{i['name']}* төлемі белгіленді: {fmt(i['monthly'])}. Қалған төлем: {left} / {i['total']}.")
                    if left == 0:
                        msg += self.L(f"\nРассрочка закрыта! Освободилось {fmt(i['monthly'])} в месяц — предлагаю направить их в копилку.",
                                      f"\nБөліп төлеу жабылды! Айына {fmt(i['monthly'])} босады — оны жинаққа салуды ұсынамын.")
                        return [{"image": render.mascot_card(self.out, self.L("Рассрочка закрыта!", "Бөліп төлеу жабылды!"), i["name"], "joy"), "caption": msg}]
                    return [{"text": msg}]
                return [{"text": self.L("Этот платёж уже отмечен в этом месяце.", "Бұл төлем осы айда белгіленіп қойған.")}]
        for b in self.s.q("select * from bills where user=? and active=1", uid):
            if nlu.norm(b["name"]) in t:
                d = due_date(b["day"], today - timedelta(days=10))
                if self.s.once(uid, f"paid:bill:{b['id']}:{d:%Y-%m}"):
                    self.s.add_tx(uid, now, b["amount"], "exp", "Обязательные", b["name"])
                    return [{"text": self.L(f"Отметил: *{b['name']}* {fmt(b['amount'])} оплачено.", f"Белгіледім: *{b['name']}* {fmt(b['amount'])} төленді.")}]
                return [{"text": self.L("Уже отмечено в этом месяце.", "Осы айда белгіленіп қойған.")}]
        return [{"text": self.L("Не нашёл такой платёж. Посмотрите список: «платежи» или «рассрочки».",
                                "Мұндай төлем табылмады. Тізімді қараңыз: «төлемдерім» немесе «бөліп төлеулерім».")}]

    def on_today(self, uid, text, now, u):
        b = self.budget(uid, now)
        if not b["has_income"]:
            return [{"text": self.L("Сначала напишите зарплату и её день: «зарплата 350000, 10 числа».",
                                    "Алдымен жалақыңызды және оның күнін жазыңыз: «жалақы 350000, 10-ы».")}]
        img = render.today_card(self.out, b, now)
        tip = ""
        if b["runway"] is not None and b["runway"] < b["days_left"]:
            wk = self.week(uid, now)
            top = next((c for c in wk["cats"] if c[0] not in ("Рассрочки", "Обязательные", "Продукты")), None)
            tip = self.L(f"Если тратить как сейчас, денег хватит на {b['runway']} дн. из {b['days_left']}.",
                         f"Қазіргідей жұмсасаңыз, ақша {b['days_left']} күннің {b['runway']} күніне ғана жетеді.")
            if top:
                tip += self.L(f" Больше всего ушло на «{top[0]}» ({fmt(top[1])} за неделю) — здесь проще всего сэкономить.",
                              f" Аптада ең көп «{render.T(top[0])}» санатына кетті ({fmt(top[1])}) — үнемдеуді осыдан бастаған оңай.")
        return [{"image": img, "caption": tip or self.L(f"До зарплаты {b['days_left']} дн. Держимся плана!",
                                                        f"Жалақыға дейін {b['days_left']} күн. Жоспардан таймайық!")}]

    def on_week(self, uid, text, now, u):
        w = self.week(uid, now)
        if not w["total"]:
            return [{"text": self.L("За неделю расходов пока нет. Записывайте траты — в воскресенье пришлю отчёт.",
                                    "Осы аптада әзірге шығын жоқ. Шығындарды жазыңыз — жексенбі күні есеп жіберемін.")}]
        cap = self.L(f"Неделя: {fmt(w['total'])}.", f"Апта: {fmt(w['total'])}.")
        if w["prev_total"]:
            diff = (w["total"] - w["prev_total"]) * 100 / w["prev_total"]
            cap += self.L(f" {'Больше' if diff > 0 else 'Меньше'} прошлой на {abs(diff):.0f}%.",
                          f" Өткен аптадан {abs(diff):.0f}% {'көп' if diff > 0 else 'аз'}.")
        return [{"image": render.week_card(self.out, w, now), "caption": cap}]

    def on_inst_list(self, uid, text, now, u):
        items = self.s.q("select * from inst where user=? and active=1", uid)
        if not items:
            return [{"text": self.L("Рассрочек нет. Добавить: «рассрочка телефон 12400 из 12 осталось 3, 21 числа».",
                                    "Бөліп төлеу жоқ. Қосу: «телефон бөліп төлеу 12400 ай сайын 21-і, 12 айға, 3 ай қалды».")}]
        return [{"image": render.inst_card(self.out, items, now),
                 "caption": self.L("В месяц", "Айына") + f": {fmt(sum(i['monthly'] for i in items))}."}]

    def on_goals_list(self, uid, text, now, u):
        rows = self.s.q("select * from goals where user=?", uid)
        if not rows:
            return [{"text": self.L("Копилок нет. Создайте: «копилка отпуск 300000 к 1 июня».",
                                    "Жинақ жоқ. Ашыңыз: «демалысқа жинаймын 300000 1 маусымға дейін».")}]
        return [{"image": render.goals_card(self.out, rows), "caption": self.L("Ваши копилки.", "Сіздің жинақтарыңыз.")}]

    def on_bills_list(self, uid, text, now, u):
        b = self.budget(uid, now)
        obl = self.obligations(uid, now.date(), now.date() + timedelta(days=31))
        if not obl:
            return [{"text": self.L("Платежей не запланировано. Добавить: «напомни интернет 6000 5 числа».",
                                    "Жоспарланған төлем жоқ. Қосу: «интернет 6000 әр айдың 5-і еске сал».")}]
        lines = [f"{o['date']:%d.%m} — {o['name']}: {fmt(o['sum'])}" for o in obl]
        return [{"text": self.L("*Платежи на 30 дней:*\n", "*30 күндік төлемдер:*\n") + "\n".join(lines)
                 + self.L(f"\n\nДо зарплаты из них: {fmt(b['obl_sum'])}.", f"\n\nОның ішінде жалақыға дейін: {fmt(b['obl_sum'])}.")}]

    # ------------------------------------------------------------------ напоминания
    def reminders(self, uid, now):
        """Что отправить пользователю сейчас: платежи за 2 дня и в день оплаты, воскресный отчёт."""
        out = []
        today = now.date()
        if self.s.user(uid).get("household"):  # напоминания семьи идут от хозяйства всем её номерам
            return []
        self.set_lang(self.s.user(uid).get("lang"))
        pr = self.prefs(uid)
        out += self.debt_reminders(uid, today)
        if pr["cashback"]:
            out += self.cb_reminders(uid, today)
        out += self.social_reminders(uid, now)
        for o in ([] if not (pr["bills"] and self.is_plus(uid)) else  self.obligations(uid, today, today + timedelta(days=3))):
            delta = (o["date"] - today).days
            if delta in (0, 2) and self.s.once(uid, f"rem:{o['kind']}:{o['id']}:{o['date']}:{delta}"):
                when = (self.L("Сегодня", "Бүгін") if delta == 0 else self.L("Через 2 дня", "2 күннен кейін"))
                note = render.T(o["note"])
                out.append({"image": render.mascot_card(self.out, f"{when}: {o['name']}", f"{fmt(o['sum'])} · {note}", "remind"),
                            "caption": self.L(f"{when} платёж *{o['name']}* — {fmt(o['sum'])} ({note}). "
                                              f"Когда оплатите, напишите «оплатила {o['name'].lower()}».",
                                              f"{when} *{o['name']}* төлемі — {fmt(o['sum'])} ({note}). "
                                              f"Төлегеннен кейін «{o['name'].lower()} төледім» деп жазыңыз.")})
        if pr["weekly"] and now.weekday() == 6 and now.hour >= 19 and self.s.once(uid, f"weekly:{today}"):
            w = self.week(uid, now)
            if w["total"]:
                out.append({"image": render.week_card(self.out, w, now), "caption": self.L("Воскресный отчёт за неделю.", "Жексенбілік апталық есеп.")})
        return out

    @staticmethod
    def sender_is_wa(uid):
        return uid.isdigit()

    # ------------------------------------------------------------------ данные для приложения
    def state(self, uid, now=None):
        now = now or datetime.now()
        me = self.s.user(uid)
        self.set_lang(me.get("lang"))
        hid = me.get("household") or uid
        u = self.s.user(hid)
        b = self.budget(hid, now)
        w = self.week(hid, now)
        uid = hid
        return {
            "name": me.get("name") or "",
            "profile": json.loads(me.get("profile") or "{}"),
            "whatsapp": self.sender_is_wa(me["id"]),  # номер не отдаём — только признак, что аккаунт из WhatsApp
            "has_pay": bool(self.s.q("select 1 from tokens where user=? and kind='pay'", me["id"])),
            "family": self.family(hid, now),
            "subs": self.subs(hid),
            "sub_suggest": self.sub_candidates(hid, now),
            "debts": self.debts(hid),
            "budget": {k: (v.isoformat() if isinstance(v, date) else v) for k, v in b.items() if k != "obligations"},
            "upcoming": [{**o, "date": o["date"].isoformat()} for o in b["obligations"]],
            "week": w,
            "installments": self.s.q("select * from inst where user=? and active=1", uid),
            "goals": self.goals_full(uid, me),
            "deposits": self.s.q("select id, name, amount, rate from deposits where user=? order by id", uid),
            "cashback": self.cb_state(uid, now),
            "recent": self.s.q("select * from tx where user=? order by id desc limit 20", uid),
            **self.social_state(me["id"], hid),
        }
