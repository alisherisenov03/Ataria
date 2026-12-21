"""Живой профиль: регистрация на сайте, приглашения друзей, рассылки, номер WhatsApp,
уведомления в приложении, серия дней и награды, история переписки."""
import json
import re
import secrets
from datetime import date, datetime, timedelta

REF_TX = 3          # друг считается пришедшим, когда сделал столько записей
REF_DAYS = 30       # награда: месяц Plus обоим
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
KASPI_PAY_URL = "https://pay.kaspi.kz/pay/7qfmunyh"

class SocialMixin:
    # ------------------------------------------------------------------ регистрация
    def signup(self, name, ref=None):
        uid = "w" + secrets.token_hex(6)
        name = re.sub(r"\s+", " ", str(name or "")).strip()[:40] or None
        self.s.user(uid, name)
        self.s.set_user(uid, ref_code=self._new_code())
        friend_of = self.by_code(ref)
        if friend_of:
            self.s.x("insert into referrals(user,friend,created,rewarded) values(?,?,?,0)", friend_of, uid, datetime.now().isoformat())
        self.extend_plus(uid, TRIAL_DAYS)  # первые 3 дня Plus бесплатно
        return uid, self.s.new_token(uid, "app")

    def is_plus(self, uid):
        """Plus действует: пробные дни или оплаченная подписка (у себя или у хозяина общего бюджета)."""
        u = self.s.user(uid)
        if not u.get("plus_until"):  # кто пришёл до пробного периода или из WhatsApp — тоже получает 3 дня
            self.extend_plus(uid, TRIAL_DAYS)
            u = self.s.user(uid)
        ids = [u.get("plus_until")]
        if u.get("household"):
            ids.append(self.s.user(u["household"]).get("plus_until"))
        today = date.today().isoformat()
        return any(d and d >= today for d in ids)

    def paywall(self):
        price = f"{PLUS_PRICE:,}".replace(",", " ")
        return {"text": self.L(f"Это функция Qazna Plus, а пробные 3 дня закончились. Plus — {price} ₸ в месяц: "
                               f"сколько можно тратить в день, рассрочки и напоминания, все копилки и семейный бюджет.\n"
                               f"Оплатить в Kaspi: {KASPI_PAY_URL}\nВ комментарии к оплате укажите код из профиля — включу Plus.",
                               f"Бұл Qazna Plus мүмкіндігі, ал 3 тегін күн аяқталды. Plus — айына {price} ₸: "
                               f"күніне қанша жұмсауға болады, бөліп төлеулер мен еске салулар, барлық жинақтар және отбасылық бюджет.\n"
                               f"Kaspi арқылы төлеу: {KASPI_PAY_URL}\nТөлем түсініктемесіне профильдегі кодты жазыңыз — Plus-ты қосамын.")}

    def find_client(self, who):
        """Клиент по номеру телефона или коду из профиля."""
        code = re.sub(r"[^0-9A-Fa-f]", "", str(who or ""))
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

    def activate_plus(self, who, days=30):
        """Владелец подтвердил оплату Kaspi: продлить Plus по номеру телефона или коду из профиля."""
        uid = self.find_client(who)
        if not uid:
            return None
        self.extend_plus(uid, days)
        until = self.s.user(uid)["plus_until"]
        self.notify(uid, f"Оплата получена, спасибо! Qazna Plus работает до {until[8:10]}.{until[5:7]}.{until[:4]}.", "plus")
        return {"user": uid, "plus_until": until}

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
        """Друг сделал REF_TX записей → обоим по месяцу Plus. Возвращает текст новости для пригласившего."""
        news = []
        for r in self.s.q("select * from referrals where (user=? or friend=?) and rewarded=0", uid, uid):
            n = self.s.q("select count(*) c from tx where user=?", r["friend"])[0]["c"]
            if n >= REF_TX:
                self.s.x("update referrals set rewarded=1 where rowid=(select rowid from referrals where user=? and friend=?)", r["user"], r["friend"])
                self.extend_plus(r["user"], REF_DAYS)
                self.extend_plus(r["friend"], REF_DAYS)
                fname = self.s.user(r["friend"]).get("name") or "Друг"
                self.notify(r["user"], f"🎉 {fname} теперь ведёт бюджет с Qaz по вашей ссылке. Вам и другу — месяц Plus бесплатно.")
                self.notify(r["friend"], "🎉 Вы сделали первые записи — вам и другу, который пригласил, месяц Plus бесплатно.")
        return news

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
            "need": REF_TX,
            "pay_url": KASPI_PAY_URL,
            "plus": self.is_plus(uid),
            "price": PLUS_PRICE,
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
