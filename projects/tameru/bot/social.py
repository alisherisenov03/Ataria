"""Живой профиль: регистрация на сайте, приглашения друзей, рассылки, номер WhatsApp,
уведомления в приложении, серия дней и награды, история переписки."""
import json
import os
import re
import threading
import secrets
from datetime import date, datetime, timedelta

REF_TX = 3          # (старое правило, больше не используется)
REF_DAYS = 7        # награда пригласившему: неделя Plus — только когда друг сам оплатил подписку
PREFS = {           # рассылки по умолчанию
    "bills": True,      # напоминания о платежах
    "weekly": True,     # воскресный отчёт
    "daily": False,     # вечерний итог дня
    "cashback": True,   # подсказки по кешбэку и начало месяца
    "tips": True,       # совет недели
    "channel": "app",   # app | whatsapp
}
TIPS = [
    ("Правило 24 часов", "Хочется купить что-то дороже 20 000 ₸ — отложите решение на сутки. Половина желаний к утру проходит."),
    ("Сначала копилка", "В день зарплаты сразу переведите в копилку, сколько решили. То, что осталось, — можно тратить."),
    ("Проверьте подписки", "Раз в месяц откройте «Платежи → Подписки». Отключите то, чем не пользовались 30 дней."),
    ("Кешбэк — не повод", "Повышенный кешбэк выгоден, только если покупка нужна была и так. Платите той картой, где процент выше."),
    ("Маленькие траты", "Кофе, перекусы, доставка — по отдельности мелочь, а за месяц выходит заметная сумма. Посмотрите отчёт за неделю."),
    ("Подушка", "Начните с цели «подушка» на один месяц расходов. Даже 5 000 ₸ в неделю — уже движение."),
    ("Рассрочки", "Прежде чем брать новую рассрочку 0-0-12, сложите все текущие платежи: Qaz показывает их в «Платежах»."),
    ("Общий бюджет", "Добавьте семью: траты каждого видны в одном месте, и проще договориться о больших покупках."),
]
BADGES = [  # ключ, название, как получить
    ("first", "Первая запись", "Записать первую трату"),
    ("streak7", "Неделя с Qaz", "7 дней подряд что-то записывать"),
    ("streak30", "Месяц с Qaz", "30 дней подряд"),
    ("rec50", "50 записей", "Записать 50 трат и доходов"),
    ("goal", "Есть цель", "Завести копилку"),
    ("goaldone", "Цель достигнута", "Накопить всю сумму в копилке"),
    ("family", "Вместе", "Добавить члена семьи"),
    ("friend", "Привёл друга", "Друг пришёл по вашей ссылке"),
    ("applepay", "Автозапись", "Подключить Apple Pay"),
    ("cashback", "Знаю свой кешбэк", "Вписать кешбэк карты"),
]


def clean_phone(v):
    d = re.sub(r"\D", "", str(v or ""))
    if len(d) == 11 and d[0] == "8":
        d = "7" + d[1:]
    if len(d) == 10 and d[0] == "7":
        d = "7" + d
    return d if re.fullmatch(r"7\d{10}", d) else None


TRIAL_DAYS = 3
PLUS_PRICE = 1999
# тарифы: цена в месяц и сколько человек (отдельных аккаунтов) получают Plus в одном общем бюджете
PLANS = {"plus": (1999, 1, "Plus"), "fam2": (3990, 2, "Семья до 2 человек"), "fam5": (5990, 5, "Семья до 5 человек")}
KASPI_PAY_URL = "https://pay.kaspi.kz/pay/7qfmunyh"
PUBLIC_URL = os.environ.get("PUBLIC_URL", "https://qazna-kz.vercel.app").rstrip("/")
PAY_NAME = re.compile(os.environ.get("QAZNA_PAY_NAME", r"ataria|алишер|ecomkz|исенов"), re.I)  # получатель в чеке Kaspi
OWNER_WA = re.sub(r"\D", "", os.environ.get("QAZNA_OWNER_WA", ""))  # номер владельца: сюда — «клиент оплатил»


def notify_owner(text):
    """Сообщение владельцу в WhatsApp. Дойдёт, если владелец писал боту за последние 24 часа (правило WhatsApp);
    иначе заявка всё равно ждёт на странице /admin."""
    if not OWNER_WA:
        return
    import whatsapp
    if whatsapp.enabled():
        threading.Thread(target=whatsapp.alert, args=(OWNER_WA, text), daemon=True).start()

class SocialMixin:
    # ------------------------------------------------------------------ регистрация
    def signup(self, name, ref=None, had_trial=False):
        uid = "w" + secrets.token_hex(6)
        name = re.sub(r"\s+", " ", str(name or "")).strip()[:40] or None
        self.s.user(uid, name)
        self.s.set_user(uid, ref_code=self._new_code())
        friend_of = self.by_code(ref)
        if friend_of:
            self.s.x("insert into referrals(user,friend,created,rewarded) values(?,?,?,0)", friend_of, uid, datetime.now().isoformat())
        if had_trial:  # в этом браузере уже был аккаунт с пробными днями — второй раз не даём
            self.s.set_user(uid, plus_until=(date.today() - timedelta(days=1)).isoformat())
        else:
            self.extend_plus(uid, TRIAL_DAYS)  # первые 3 дня Plus бесплатно
        return uid, self.s.new_token(uid, "app")

    def persons(self, hid):
        """Люди в общем бюджете по порядку вступления (хозяин первый). Привязанный WhatsApp того же человека — не отдельное место."""
        rows = self.s.q("select id, phone from users where id=? or household=? order by (id<>?), rowid", hid, hid, hid)
        mirrors = {r["phone"] for r in rows if r["phone"]}
        return [r["id"] for r in rows if r["id"] not in mirrors]

    def seat_of(self, uid):
        """Чьё место занимает uid: сам аккаунт или аккаунт сайта, к которому привязан этот WhatsApp."""
        r = self.s.q("select id from users where phone=? and id<>?", uid, uid)
        return r[0]["id"] if r else uid

    def is_plus(self, uid):
        """Plus действует: свои пробные дни или подписка; в общем бюджете — если в семейном тарифе хозяина есть место."""
        u = self.s.user(uid)
        if not u.get("plus_until"):  # кто пришёл до пробного периода или из WhatsApp — тоже получает 3 дня
            self.extend_plus(uid, TRIAL_DAYS)
            u = self.s.user(uid)
        today = date.today().isoformat()
        me = self.seat_of(uid)
        mine = [u.get("plus_until"), self.s.user(me).get("plus_until") if me != uid else None]
        if any(d and d >= today for d in mine):
            return True
        hid = u.get("household") or self.s.user(me).get("household")
        if not hid or hid in (uid, me):
            return False
        owner = self.s.user(hid)
        if not (owner.get("plus_until") and owner["plus_until"] >= today):
            return False
        seats = PLANS.get(owner.get("plan") or "plus", PLANS["plus"])[1]
        ppl = self.persons(hid)
        return me in ppl[:seats]

    def paywall(self):
        f = lambda n: f"{n:,}".replace(",", " ")
        return {"text": self.L(f"Это функция Qazna Plus, а пробные 3 дня закончились.\n"
                               f"• Plus — {f(PLANS['plus'][0])} ₸ в месяц\n• Семья до 2 человек — {f(PLANS['fam2'][0])} ₸\n• Семья до 5 человек — {f(PLANS['fam5'][0])} ₸\n"
                               f"В Plus: сколько можно тратить в день, рассрочки и напоминания, все копилки и общий бюджет.\n"
                               f"Оплатить в Kaspi: {KASPI_PAY_URL}\nПосле оплаты пришлите сюда чек из Kaspi (скриншот или PDF) — Plus включится сразу. Нет чека — напишите «оплатил Plus» (или «оплатил семья до 2», «до 5»), проверим вручную.",
                               f"Бұл Qazna Plus мүмкіндігі, ал 3 тегін күн аяқталды.\n"
                               f"• Plus — айына {f(PLANS['plus'][0])} ₸\n• Отбасы 2 адамға дейін — {f(PLANS['fam2'][0])} ₸\n• Отбасы 5 адамға дейін — {f(PLANS['fam5'][0])} ₸\n"
                               f"Kaspi арқылы төлеу: {KASPI_PAY_URL}\nТөлегеннен кейін Kaspi чегін (скриншот не PDF) осында жіберіңіз — Plus бірден қосылады. Чек жоқ болса — «Plus төледім» деп жазыңыз, қолмен тексереміз.")}

    def plan_from(self, text):
        t = (text or "").lower()
        if re.search(r"5 ?990|до 5|5 человек|5 адам|бес", t):
            return "fam5"
        if re.search(r"3 ?990|семь|отбасы", t):
            return "fam2"
        return "plus"

    def on_plus_paid(self, hid, text, now, u):
        """Клиент написал «оплатил Plus» или нажал «Я оплатил» в приложении: заявка ждёт, пока владелец
        увидит перевод в Kaspi и подтвердит на /admin. Код в комментарии к переводу не нужен."""
        uid = self.sender or hid
        plan = self.plan_from(text)
        old = self.s.q("select id from payreq where user=? and status='wait'", uid)
        if old:
            self.s.x("update payreq set plan=?, ts=? where id=?", plan, now.isoformat(timespec="seconds"), old[0]["id"])
        else:
            self.s.x("insert into payreq(ts,user,plan) values(?,?,?)", now.isoformat(timespec="seconds"), uid, plan)
        price, _, name = PLANS[plan]
        sum_ = f"{price:,}".replace(",", " ")
        notify_owner(f"Qazna: клиент {self.s.user(uid).get('name') or uid} пишет, что оплатил «{name}» ({price} ₸). "
                     f"Проверьте перевод в Kaspi и подтвердите: {PUBLIC_URL}/admin")
        return [{"text": self.L(f"Спасибо! Записал: вы оплатили «{name}» — {sum_} ₸.\nКак только увидим перевод в Kaspi, включим подписку и пришлём сообщение. Быстрее — пришлите сюда чек из Kaspi, тогда Plus включится сразу. "
                                f"Если выбрали другой тариф — напишите, например, «оплатил семья до 5».",
                                f"Рахмет! Жазып алдым: «{name}» төленді — {sum_} ₸.\nKaspi-де аударымды көргенде жазылымды қосып, хабарлама жібереміз.")}]

    # --------------------------------------------------------- чек об оплате Plus
    def pay_receipt(self, uid, text, now):
        """Клиент прислал чек Kaspi об оплате Qazna. Всё сходится (получатель наш, сумма тарифа, номер чека
        новый, дата свежая) — включаем Plus сразу, владельцу уходит уведомление, в /admin можно отменить.
        Что-то не сходится — заявка ждёт ручной проверки. Не наш чек — None (обычный чек покупки)."""
        t = (text or "").replace("\u00a0", " ")
        if not PAY_NAME.search(t):
            return None
        price = plan = None
        for m in re.finditer(r"(?<![\d.,])(\d{1,2}[ .]?\d{3})(?:[.,]0{1,2})?(?!\d)", t):
            v = int(re.sub(r"\D", "", m.group(1)))
            for k, (pr, _, _) in PLANS.items():
                if v == pr:
                    price, plan = pr, k
        if not plan:
            return None  # перевод Ataria на другую сумму — это не подписка Qazna
        num = re.search(r"(?i)(?:№|номер|квитанц\w*|чек\w*|транзакц\w*|id)\D{0,25}?(\d{6,20})", t)
        num = num.group(1) if num else None
        dm = re.search(r"(\d{2})\.(\d{2})\.(\d{4})", t)
        fresh = True
        if dm:
            try:
                fresh = abs((now.date() - datetime(int(dm[3]), int(dm[2]), int(dm[1])).date()).days) <= 3
            except ValueError:
                pass
        name = self.s.user(uid).get("name") or uid
        ts = now.isoformat(timespec="seconds")
        if num and self.s.q("select 1 from payreq where receipt=?", num):
            notify_owner(f"Qazna: {name} прислал чек №{num}, который уже использован. Plus не включён.")
            return [{"text": self.L("Этот чек уже использован для подписки. Если это ошибка — напишите «оплатил Plus», проверим вручную.",
                                    "Бұл чек бұрын қолданылған. Қате болса — «Plus төледім» деп жазыңыз, қолмен тексереміз.")}]
        _, _, pname = PLANS[plan]
        if num and fresh:
            r = self.activate_plus(uid, 30, plan)
            if r:
                self.s.x("insert into payreq(ts,user,plan,status,receipt) values(?,?,?,'auto',?)", ts, uid, plan, num)
                notify_owner(f"Qazna: по чеку №{num} автоматически включил «{pname}» ({price} ₸) для {name}. "
                             f"Если перевода в Kaspi нет — отмените: {PUBLIC_URL}/admin")
                return [{"text": r["text"]}]
        why = "нет номера чека" if not num else "чек старше 3 дней"
        self.s.x("delete from payreq where user=? and status='wait'", uid)
        self.s.x("insert into payreq(ts,user,plan,receipt,note) values(?,?,?,?,?)", ts, uid, plan, num, why)
        notify_owner(f"Qazna: {name} прислал чек на «{pname}» ({price} ₸), но {why}. Проверьте в Kaspi: {PUBLIC_URL}/admin")
        return [{"text": self.L(f"Чек получил: «{pname}» — {price:,} ₸.".replace(",", " ") + " Сверим перевод в Kaspi и включим подписку, обычно в течение дня.",
                                f"Чек алдым: «{pname}». Kaspi-де тексеріп, жазылымды қосамыз.")}]

    def revoke_plus(self, uid):
        """Владелец не нашёл перевод по авто-чеку: снимаем Plus (и у семьи, на которую он был включён)."""
        payer = self.seat_of(uid)
        target = self.s.user(payer).get("household") or payer
        y = (datetime.now().date() - timedelta(days=1)).isoformat()
        for u in {uid, payer, target}:
            self.s.x("update users set plus_until=?, plan=null where id=?", y, u)
        self.s.x("update payreq set status='revoked' where user=? and status='auto'", uid)

    def find_client(self, who):
        """Клиент по номеру телефона или коду из профиля."""
        who = str(who or "").strip()
        if re.fullmatch(r"w[0-9a-f]{6,}", who) and self.s.q("select 1 from users where id=?", who):
            return who  # точный id из списка заявок в /admin
        code = re.sub(r"[^0-9A-Fa-f]", "", who)
        uid = self.by_code(code) if len(code) == 6 else None
        if not uid:
            ph = clean_phone(who)
            r = self.s.q("select id from users where phone=? or id=?", ph, ph) if ph else []
            uid = r[0]["id"] if r else None
        return uid

    def end_plus(self, who):
        """Для проверки оплаты: досрочно закончить пробный период / Plus (без сообщения клиенту)."""
        uid = self.find_client(who)
        if not uid:
            return None
        y = (datetime.now().date() - timedelta(days=1)).isoformat()
        self.s.x("update users set plus_until=? where id=?", y, uid)
        return {"user": uid, "plus_until": y}

    def activate_plus(self, who, days=30, plan="plus"):
        """Владелец подтвердил оплату Kaspi. Семейный тариф ставится на хозяина общего бюджета —
        Plus получают первые N человек семьи. За первую оплату приглашённого друга пригласившему — неделя Plus."""
        uid = self.find_client(who)
        if not uid:
            return None
        plan = plan if plan in PLANS else "plus"
        payer = self.seat_of(uid)
        target = payer
        if plan != "plus":
            target = self.s.user(payer).get("household") or self.s.user(uid).get("household") or payer
        self.extend_plus(target, days)
        self.s.set_user(target, plan=plan)
        self.s.x("update payreq set status='done' where status='wait' and user in (?,?,?)", uid, payer, target)
        self.s.x("update users set paid_count=coalesce(paid_count,0)+1 where id=?", payer)
        until = self.s.user(target)["plus_until"]
        text = f"Оплата получена, спасибо! {PLANS[plan][2]} работает до {until[8:10]}.{until[5:7]}.{until[:4]}."
        if plan != "plus":
            text += f" Plus есть у {PLANS[plan][1]} человек в вашем общем бюджете."
        self.notify(uid, text, "plus")
        bonus = self.ref_reward(payer)
        return {"user": uid, "plus_until": until, "plan": plan, "text": text, "bonus": bonus}

    def ref_reward(self, friend):
        """Друг впервые оплатил подписку сам → пригласившему неделя Plus. Один друг — одна награда."""
        r = self.s.q("select user from referrals where friend=? and rewarded=0", friend)
        if not r or (self.s.user(friend).get("paid_count") or 0) != 1:
            return None
        inviter = r[0]["user"]
        if inviter == friend or self.s.user(friend).get("household") == inviter:
            return None
        self.s.x("update referrals set rewarded=1 where friend=?", friend)
        self.extend_plus(inviter, REF_DAYS)
        fname = self.s.user(friend).get("name") or "Друг"
        self.notify(inviter, f"🎉 {fname} оформил Qazna Plus по вашей ссылке — вам неделя Plus бесплатно.")
        return inviter

    def _new_code(self):
        while True:
            c = secrets.token_hex(3).upper()
            if not self.s.q("select 1 from users where ref_code=?", c):
                return c

    def ref_code(self, uid):
        u = self.s.user(uid)
        if not u.get("ref_code"):
            self.s.set_user(uid, ref_code=self._new_code())
            u = self.s.user(uid)
        return u["ref_code"]

    def by_code(self, code):
        code = re.sub(r"[^0-9A-Fa-f]", "", str(code or "")).upper()[:12]
        r = self.s.q("select id from users where ref_code=?", code) if code else []
        return r[0]["id"] if r else None

    def extend_plus(self, uid, days):
        u = self.s.user(uid)
        start = max(date.today(), date.fromisoformat(u["plus_until"]) if u.get("plus_until") else date.today())
        self.s.set_user(uid, plus_until=(start + timedelta(days=days)).isoformat())

    def ref_check(self, uid):
        """Раньше награда давалась за записи друга — это легко обмануть фейковыми номерами. Теперь только за оплату (ref_reward)."""
        return []

    def link_wa(self, wa_uid, code):
        web = self.by_code(code)
        if not web or web == wa_uid:
            return [{"text": "Не нашёл такой код. Откройте в приложении «Я» → WhatsApp и нажмите «Написать Qaz в WhatsApp»."}]
        hid = self.s.user(web).get("household") or web
        self.s.set_user(wa_uid, household=hid)
        self.s.set_user(web, phone=wa_uid)
        return [{"text": "Готово: WhatsApp привязан к вашему аккаунту. Траты отсюда и из приложения теперь в одном месте."}]

    def invite(self, uid):
        rows = self.s.q("select friend, rewarded from referrals where user=?", uid)
        u = self.s.user(uid)
        return {
            "code": self.ref_code(uid),
            "invited": len(rows),
            "joined": sum(1 for r in rows if r["rewarded"]),
            "plus_until": u.get("plus_until"),
            "pay_url": KASPI_PAY_URL,
            "plus": self.is_plus(uid),
            "price": PLUS_PRICE,
            "plan": u.get("plan") or "",
            "plans": [{"id": k, "price": v[0], "seats": v[1], "name": v[2]} for k, v in PLANS.items()],
            "ref_days": REF_DAYS,
        }

    # ------------------------------------------------------------------ рассылки и уведомления
    def prefs(self, uid):
        u = self.s.user(uid)
        p = dict(PREFS)
        try:
            p.update({k: v for k, v in json.loads(u.get("prefs") or "{}").items() if k in PREFS})
        except ValueError:
            pass
        return p

    def set_prefs(self, uid, data):
        p = self.prefs(uid)
        for k, v in (data or {}).items():
            if k == "channel" and v in ("app", "whatsapp"):
                p[k] = v
            elif k in PREFS and k != "channel" and isinstance(v, bool):
                p[k] = v
        self.s.set_user(uid, prefs=json.dumps(p))
        return p

    def notify(self, uid, text, kind="news"):
        self.s.x("insert into inbox(user,ts,kind,payload,read) values(?,?,?,?,0)", uid, datetime.now().isoformat(),
                 kind, json.dumps({"text": text}, ensure_ascii=False))

    def push_inbox(self, uid, replies):
        for r in replies:
            self.s.x("insert into inbox(user,ts,kind,payload,read) values(?,?,?,?,0)", uid, datetime.now().isoformat(),
                     "rem", json.dumps(r, ensure_ascii=False))

    def take_inbox(self, uid):
        rows = self.s.q("select * from inbox where user=? and read=0 order by id", uid)
        if rows:
            self.s.x("update inbox set read=1 where user=? and id<=?", uid, rows[-1]["id"])
        return [{**json.loads(r["payload"]), "ts": r["ts"]} for r in rows]

    def social_reminders(self, uid, now):
        """Совет недели (среда) и вечерний итог (21:00), если включены."""
        p, out, today = self.prefs(uid), [], now.date()
        if p["tips"] and now.weekday() == 2 and now.hour >= 12 and self.s.once(uid, f"tip:{today}"):
            t, body = TIPS[today.isocalendar()[1] % len(TIPS)]
            out.append({"text": f"Совет недели — *{t}*. {body}"})
        if p["daily"] and now.hour >= 21 and self.s.once(uid, f"daily:{today}"):
            a = datetime.combine(today, datetime.min.time())
            rows = self.s.tx_between(uid, a, a + timedelta(days=1), "exp")
            s = sum(r["amount"] for r in rows)
            out.append({"text": f"Итог дня: потрачено {self.fmt(s)}, записей — {len(rows)}." if rows
                        else "Сегодня трат не записано. Если что-то покупали — напишите, например «продукты 4500»."})
        return out

    # ------------------------------------------------------------------ серия дней и награды
    def streak(self, uid, today=None):
        today = today or date.today()
        days = {r["d"] for r in self.s.q("select distinct substr(ts,1,10) d from tx where user=? and ts>=?", uid,
                                          (today - timedelta(days=400)).isoformat())}
        d, n = today, 0
        if d.isoformat() not in days:  # сегодня ещё не записывали — серия не прервана до конца дня
            d -= timedelta(days=1)
        while d.isoformat() in days:
            n += 1
            d -= timedelta(days=1)
        return n

    def badges(self, uid, hid, st):
        n = self.s.q("select count(*) c from tx where user=?", hid)[0]["c"]
        goals = self.s.q("select target, saved from goals where user=?", hid)
        got = {
            "first": n >= 1,
            "streak7": st >= 7,
            "streak30": st >= 30,
            "rec50": n >= 50,
            "goal": bool(goals),
            "goaldone": any(g["target"] and g["saved"] >= g["target"] for g in goals),
            "family": bool(self.s.q("select 1 from members where user=?", hid)),
            "friend": bool(self.s.q("select 1 from referrals where user=? and rewarded=1", uid)),
            "applepay": bool(self.s.q("select 1 from tokens where user=? and kind='pay'", uid)),
            "cashback": bool(self.s.q("select 1 from cashback where user=?", hid)),
        }
        return [{"key": k, "name": nm, "how": how, "got": got[k]} for k, nm, how in BADGES]

    def history(self, uid, limit=40):
        rows = self.s.q("select dir, text, ts from log where user=? order by id desc limit ?", uid, limit)
        return [{"me": r["dir"] == "in", "text": r["text"], "ts": r["ts"]} for r in reversed(rows)
                if r["text"] and not str(r["text"]).startswith(("/", "[файл"))]

    def social_state(self, uid, hid):
        self.ref_check(uid)
        u = self.s.user(uid)
        st = self.streak(hid)
        return {
            "invite": self.invite(uid),
            "prefs": self.prefs(uid),
            "phone": bool(u.get("phone")) and ("+7 ··· " + u["phone"][-4:]),
            "streak": st,
            "badges": self.badges(uid, hid, st),
            "since": (u.get("created") or "")[:10],
            "history": self.history(uid),
        }
