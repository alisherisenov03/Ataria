"""Сервер Qazna (только stdlib + наши модули).

  /            — сайт (../site/index.html)
  /app/        — веб-приложение (PWA)
  /chat        — симулятор переписки: проверить бота без номера WhatsApp
  /api/msg     — POST {user, text} → ответы
  /api/voice   — POST аудио (?user=) → распознанный текст + ответы
  /api/state   — GET ?user= → данные для приложения
  /api/poll    — GET ?user= → напоминания, накопившиеся для симулятора
  /api/profile — POST {name, avatar} → имя и аватар клиента
  /api/photo   — POST image/jpeg → своё фото на аватар (?ai=1 — нарисовать по нему 3D-героя); POST {"remove": true} → удалить
  /api/paykey  — POST → личный адрес для команды «Транзакция» (Apple Pay)
  /api/upload  — POST фото чека / PDF / CSV-выписка (Content-Type image/*, application/pdf, text/csv)
  /api/pay     — POST ?key= {amount, merchant} → записать оплату (присылает iPhone)
  /wa          — вебхук WhatsApp Cloud API (GET проверка, POST сообщения)

Вход: клиент пишет Qaz в WhatsApp «вход» и получает личную ссылку /app/?t=…; приложение
дальше шлёт этот токен в заголовке Authorization. Номер телефона в браузер не попадает.
Аккаунты-номера (из WhatsApp) без токена не открываются; демо/симулятор (demo, app-…, sim-…) — открыты.
В проде — только HTTPS.
Запуск: python3 server.py  (порт 8090, слушает 127.0.0.1; HOST=0.0.0.0 — для сети)
"""
import hmac
import json
import mimetypes
import os
import re
import secrets
import tempfile
import threading
import time
import urllib.parse
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import avatar3d
import goals
import render
import whatsapp
from assistant import Assistant

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "..", "site")
BRAND = os.path.join(HERE, "..", "brand")
A = Assistant()
LOCK = threading.Lock()
PROD = os.environ.get("QAZNA_PROD") == "1"  # рабочий сайт: только вход по личному ключу, без открытых демо-аккаунтов
SIGNUPS = {}  # ip → [время регистраций] — защита от массовой регистрации ботами


def public(replies):
    out = []
    for r in replies:
        if "image" in r:
            out.append({"image": "/img/" + os.path.basename(r["image"]), "caption": r.get("caption", "")})
        else:
            out.append(r)
    return out


def parse_amount(v):
    """Сумма из «Команд» iPhone: 4500 | "4 500,00 ₸" | "₸4,500.00" | "1.234,5" → float."""
    if isinstance(v, (int, float)):
        return float(v)
    t = re.sub(r"[^\d,.]", "", str(v or ""))
    if not t:
        return 0.0
    if "," in t and "." in t:  # разделитель дробной части — тот, что правее
        dec = "," if t.rfind(",") > t.rfind(".") else "."
        t = t.replace("." if dec == "," else ",", "").replace(dec, ".")
    elif "," in t or "." in t:
        sep = "," if "," in t else "."
        head, _, tail = t.rpartition(sep)
        t = (head.replace(sep, "") + "." + tail) if len(tail) in (1, 2) and t.count(sep) == 1 else t.replace(sep, "")
    try:
        return float(t)
    except ValueError:
        return 0.0


AV_KEYS = {"id": 6, "bg": 9, "skin": 9, "glasses": 9, "acc": 9, "ph": 1}  # ph=1 — показывать своё фото
PHOTO_RE = re.compile(r"p-[0-9a-f]{24}\.jpg")
SERVER_KEYS = ("photo", "ai", "ai_n", "ai_m")  # поля профиля, которые пишет только сервер
AI_DAY = {}  # дата → сколько 3D-героев нарисовано за сутки (общий предел расхода)  # поле аватара → наибольшее значение


def clean_profile(av):
    out = {}
    av = av if isinstance(av, dict) else {}
    for k, top in AV_KEYS.items():
        if k not in av:
            continue
        try:
            n = int(av[k])
        except (TypeError, ValueError):
            continue
        if 0 <= n <= top:
            out[k] = n
    return out


def old_profile(uid):
    u = A.s.q("select profile from users where id=?", uid)
    try:
        return json.loads(u[0]["profile"] or "{}") if u else {}
    except ValueError:
        return {}


def save_photo(data):
    name = f"p-{secrets.token_hex(12)}.jpg"
    os.makedirs(render.OUT, exist_ok=True)
    with open(os.path.join(render.OUT, name), "wb") as f:
        f.write(data)
    return name


def draw_hero(uid, photo):
    """В фоне: фото → 3D-герой. Фото человека нигде не сохраняем, только готового героя."""
    try:
        hero = avatar3d.make(photo)
        err = None
    except Exception as e:  # noqa: BLE001 — любая ошибка: вернуть попытку и сказать клиенту
        detail = e.read().decode("utf-8", "replace")[:300] if hasattr(e, "read") else ""
        print("Avatar3D error:", e, detail, flush=True)
        hero, err = None, e
    with LOCK:
        prof = old_profile(uid)
        if hero:
            drop_photo(prof)
            prof.update(photo=save_photo(hero), ph=1)
            prof.pop("ai", None)
        else:
            prof["ai"] = "fail"
            prof["ai_n"] = max(0, int(prof.get("ai_n") or 0) - 1)
        A.s.set_user(uid, profile=json.dumps(prof))


def drop_photo(prof):
    """Удалить файл своего фото (имя проверяем, чтобы не тронуть чужие файлы)."""
    name = prof.get("photo") or ""
    if PHOTO_RE.fullmatch(name):
        try:
            os.unlink(os.path.join(render.OUT, name))
        except OSError:
            pass


def reminder_loop():
    while True:
        try:
            now = datetime.now()
            for u in A.s.q("select id from users"):
                with LOCK:
                    rs = A.reminders(u["id"], now)
                if not rs:
                    continue
                for to in A.recipients(u["id"]):  # в семье — всем подключённым номерам
                    if to.isdigit() and whatsapp.enabled():
                        whatsapp.deliver(to, rs)
                    else:
                        with LOCK:
                            A.push_inbox(to, public(rs))
        except Exception as e:  # напоминания не должны ронять сервер
            print("reminders:", e)
        time.sleep(60)


# ---------- свой счётчик посетителей: без cookies и личных данных, роботы и владелец не считаются
BOT_UA = re.compile(r"bot|crawl|spider|slurp|facebookexternalhit|meta-external|headless|curl|python|wget|preview|lighthouse|pingdom|monitor", re.I)
KZ = timedelta(hours=5)  # время Казахстана


def hit_source(ua, ref, utm):
    t = (utm or "").lower() + " " + (ref or "").lower()
    for key, name in (("instagram", "Instagram"), ("facebook", "Facebook"), ("fb.", "Facebook"), ("tiktok", "TikTok"),
                      ("google", "Google"), ("yandex", "Яндекс"), ("whatsapp", "WhatsApp"), ("wa.me", "WhatsApp"),
                      ("t.me", "Telegram"), ("telegram", "Telegram"), ("threads", "Threads")):
        if key in t:
            return name
    if "Instagram" in ua:
        return "Instagram"
    if "FBAN" in ua or "FBAV" in ua:
        return "Facebook"
    if ref and "qazna" not in ref and "railway" not in ref:
        return re.sub(r"^https?://(www\.)?", "", ref).split("/")[0][:40]
    return "прямой заход" if not ref else ""


def hit_device(ua):
    return "iPhone" if "iPhone" in ua or "iPad" in ua else "Android" if "Android" in ua else "компьютер"


def visitors_text(s):
    now = datetime.utcnow() + KZ
    today, yday = now.strftime("%Y-%m-%d"), (now - timedelta(days=1)).strftime("%Y-%m-%d")
    week = (now - timedelta(days=6)).strftime("%Y-%m-%d")

    def uniq(cond, *a):
        return s.q(f"select count(distinct vid) n from hits where owner=0 and {cond}", *a)[0]["n"]
    out = ["Посетители (без вас и роботов):",
           f"• сегодня — {uniq('day=?', today)} чел., вчера — {uniq('day=?', yday)}, за 7 дней — {uniq('day>=?', week)}",
           f"• нажали «Написать Qaz» за 7 дней — {uniq('day>=? and kind=?', week, 'wa')}, открыли приложение — {uniq('day>=? and kind=?', week, 'app')}",
           f"• в приложении за 7 дней: начали пробовать — {uniq('day>=? and kind=?', week, 'try')}, записали первую трату — {uniq('day>=? and kind=?', week, 'first')}"]
    src = s.q("select src, count(*) n from (select vid, (select h2.src from hits h2 where h2.vid=h.vid and h2.owner=0 and h2.src!='' "
              "order by h2.id limit 1) src from hits h where owner=0 and day>=? group by vid) where src is not null group by src order by n desc", week)
    if src:
        out.append("• откуда (7 дней): " + ", ".join(f"{r['src']} {r['n']}" for r in src))
    dev = s.q("select dev, count(distinct vid) n from hits where owner=0 and day>=? group by dev order by n desc", week)
    if dev:
        out.append("• устройства: " + ", ".join(f"{r['dev']} {r['n']}" for r in dev))
    last = s.q("select vid, max(ts) t2, group_concat(distinct kind) k, max(src) src, max(dev) dev, count(*) n "
               "from hits where owner=0 group by vid, day order by t2 desc limit 10")
    if last:
        out += ["", "Последние посетители (время Алматы):"] + [
            f"• {r['t2'][5:16].replace('T', ' ')} — {r['dev']}, {r['src'] or 'прямой заход'}, просмотров {r['n']}"
            + (", нажал «Написать Qaz»" if "wa" in (r["k"] or "") else "") + (", открыл приложение" if "app" in (r["k"] or "") else "")
            for r in last]
    else:
        out += ["", "Посетителей пока нет — счётчик работает с 22 декабря."]
    return out


class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False, default=str).encode()
        elif isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def _file(self, path):
        real = os.path.realpath(path)
        roots = [os.path.realpath(p) for p in (SITE, BRAND, render.OUT, HERE)]
        if not any(real.startswith(r + os.sep) or real == r for r in roots) or not os.path.isfile(real):
            return self._send(404, {"error": "not found"})
        with open(real, "rb") as f:
            self._send(200, f.read(), mimetypes.guess_type(real)[0] or "application/octet-stream")

    def log_message(self, fmt, *args):
        pass

    def who(self, qs, data=None):
        """Чей это запрос. Токен из ссылки «вход» → номер клиента (номер наружу не отдаём).
        Без токена — только демо-аккаунты; аккаунт-номер без токена закрыт."""
        h = self.headers.get("Authorization", "")
        tok = h[7:].strip() if h.startswith("Bearer ") else qs.get("t")
        if tok:
            uid = A.s.token_user(tok, "app")
            return uid  # None → неверная или старая ссылка
        if PROD:
            return None
        uid = str((data or {}).get("user") or qs.get("user") or "demo")[:64]
        if uid.isdigit() or not re.fullmatch(r"[\w-]+", uid):
            return None
        return uid

    def denied(self):
        return self._send(401, {"error": "login", "text": "Ссылка устарела. Напишите Qaz в WhatsApp «вход» — пришлю новую."})

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        qs = dict(urllib.parse.parse_qsl(u.query))
        p = u.path
        if p == "/wa" and "hub.mode" in qs:  # проверка вебхука от Meta
            ok, body = whatsapp.verify(qs)
            return self._send(200 if ok else 403, body, "text/plain")
        if p == "/wa":  # ссылка для Instagram и рекламы: считаем переход по utm и открываем чат с Qaz
            A.s.visit("wa", qs)
            hello = "Сәлем, Qaz!" if qs.get("lang") == "kk" else "Привет, Qaz!"  # язык первого сообщения = язык ответа бота
            to = ("https://wa.me/" + whatsapp.NUMBER + "?text=" + urllib.parse.quote(hello)) if whatsapp.enabled() else "/"
            self.send_response(302)
            self.send_header("Location", to)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if p == "/admin/wa-profile":  # поставить логотип и описание профиля WhatsApp, показать статус имени
            key = os.environ.get("QAZNA_ADMIN_KEY", "").strip()
            if not key or not hmac.compare_digest(qs.get("key", "").strip(), key) or not whatsapp.enabled():
                return self._send(404, {"error": "not found"})
            return self._send(200, whatsapp.set_profile())
        if p == "/admin/stats":  # сколько переходов по меткам и сколько людей
            key = os.environ.get("QAZNA_ADMIN_KEY", "").strip()
            if not key or not hmac.compare_digest(qs.get("key", "").strip(), key):
                return self._send(404, {"error": "not found"})
            rows = A.s.q("select kind, source, medium, campaign, count(*) n from visits group by 1,2,3,4 order by n desc")
            users = A.s.q("select coalesce(sum(id glob '[0-9]*'),0) wa, coalesce(sum(id like 'w%'),0) web from users")[0]
            return self._send(200, {"visits": rows, "users": users})
        if p == "/admin":
            p = "/admin.html"
        if p == "/admin/plus":  # владелец включает Plus после оплаты в Kaspi: ?key=…&who=номер или код&days=30
            key = os.environ.get("QAZNA_ADMIN_KEY", "").strip()
            if not key or not hmac.compare_digest(qs.get("key", "").strip(), key):
                return self._send(404, {"error": "not found"})
            try:
                days = max(1, min(400, int(qs.get("days") or 30)))
            except ValueError:
                days = 30
            with LOCK:
                r = A.end_plus(qs.get("who")) if qs.get("end") == "1" else A.activate_plus(qs.get("who"), days)
            return self._send(200 if r else 404, r or {"error": "Клиент не найден: проверьте номер или код из профиля"})
        if p in ("/app", "/kk", "/admin/"):  # адрес без косой черты (так его проверяет Meta) — не 404
            q = urllib.parse.urlparse(self.path).query
            self.send_response(301)
            self.send_header("Location", ("/admin" if p == "/admin/" else p + "/") + ("?" + q if q else ""))
            self.send_header("Content-Length", "0")
            return self.end_headers()
        if p == "/api/config":  # номер WhatsApp показываем, только когда бот реально подключён
            A.s.visit(qs.get("from") or "site", qs)
            return self._send(200, {"wa": whatsapp.NUMBER if whatsapp.enabled() else "", "hero3d": avatar3d.enabled()})
        if p == "/manifest.webmanifest" and qs.get("t"):
            # иконка на главном экране открывает приложение уже со входом (на iPhone у неё своё хранилище)
            with open(os.path.join(SITE, "manifest.webmanifest"), encoding="utf-8") as f:
                m = json.load(f)
            if A.s.token_user(qs["t"], "app"):
                m["start_url"] = "/app/?t=" + urllib.parse.quote(qs["t"])
            return self._send(200, m, "application/manifest+json")
        if p == "/api/state":
            uid = self.who(qs)
            if not uid:
                return self.denied()
            with LOCK:
                return self._send(200, A.state(uid))
        if p == "/api/poll":
            uid = self.who(qs)
            if not uid:
                return self.denied()
            with LOCK:
                return self._send(200, A.take_inbox(uid))
        if p == "/api/cbref":  # справочник кешбэка банков РК (собран по сайтам банков, с датой и источником)
            return self._file(os.path.join(HERE, "cashback_kz.json"))
        if p == "/api/goalart":  # форма копилки: пока человек печатает «пс5», показываем картинку
            return self._send(200, goals.understand(qs.get("name", "")[:60]))
        if p == "/api/health":
            return self._send(200, {"ok": True})
        if p == "/chat" and not PROD:
            return self._file(os.path.join(HERE, "sim.html"))
        if p.startswith("/img/"):
            return self._file(os.path.join(render.OUT, os.path.basename(p)))
        if p.startswith("/brand/goals/"):
            return self._file(os.path.join(BRAND, "goals", os.path.basename(p)))
        if p.startswith("/brand/avatars/"):
            return self._file(os.path.join(BRAND, "avatars", os.path.basename(p)))
        if p.startswith("/brand/"):
            return self._file(os.path.join(BRAND, os.path.basename(p)))
        if p == "/" or p == "":
            return self._file(os.path.join(SITE, "index.html"))
        if p.endswith("/"):
            p += "index.html"
        return self._file(os.path.join(SITE, p.lstrip("/")))

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        qs = dict(urllib.parse.parse_qsl(u.query))
        n = int(self.headers.get("Content-Length") or 0)
        if n > 20 * 1024 * 1024:
            return self._send(413, {"error": "too large"})
        raw = self.rfile.read(n)
        if u.path == "/wa":
            if not whatsapp.signature_ok(raw, self.headers.get("X-Hub-Signature-256", "")):
                return self._send(403, {"error": "bad signature"})
            self._send(200, {"ok": True})  # Meta ждёт быстрый ответ
            threading.Thread(target=whatsapp.process, args=(json.loads(raw or b"{}"), A, LOCK), daemon=True).start()
            return
        if u.path == "/api/hit":  # просмотр страницы / нажатие «Написать Qaz» / открытие приложения
            ua = self.headers.get("User-Agent", "")
            try:
                d = json.loads(raw[:2000] or b"{}")
            except ValueError:
                d = {}
            vid = re.sub(r"[^0-9a-z]", "", str(d.get("vid") or ""))[:24]
            kind = d.get("kind") if d.get("kind") in ("view", "wa", "app", "try", "first") else "view"
            if vid and not BOT_UA.search(ua):
                ref = str(d.get("ref") or "")[:200]
                now = datetime.utcnow() + KZ
                with LOCK:
                    A.s.x("insert into hits(ts,day,vid,kind,path,src,dev,owner) values(?,?,?,?,?,?,?,?)", now.isoformat(timespec="seconds"),
                          now.strftime("%Y-%m-%d"), vid, kind, str(d.get("path") or "")[:80], hit_source(ua, ref, str(d.get("utm") or "")[:40]),
                          hit_device(ua), 1 if d.get("owner") else 0)
            return self._send(204, "", "text/plain")
        if u.path == "/api/pay":
            # Присылает команда «Транзакция» на iPhone после оплаты Apple Pay. Ключ — в адресе.
            uid = A.s.token_user(qs.get("key"), "pay")
            if not uid:
                return self._send(403, {"error": "bad key"})
            try:
                data = json.loads(raw or b"{}")
            except ValueError:
                data = dict(urllib.parse.parse_qsl(raw.decode("utf-8", "replace")))
            amount = parse_amount(data.get("amount"))
            if not 0 < amount < 100_000_000:
                return self._send(400, {"error": "amount"})
            with LOCK:
                rs = A.add_payment(uid, amount, str(data.get("merchant") or ""), card=str(data.get("card") or ""))
            if uid.isdigit() and whatsapp.enabled() and os.environ.get("PAY_NOTIFY") == "1":
                threading.Thread(target=whatsapp.deliver, args=(uid, rs), daemon=True).start()
            return self._send(200, {"ok": True, "text": rs[0]["text"].replace("*", "")})
        try:
            data = json.loads(raw or b"{}") if u.path not in ("/api/voice", "/api/upload") and not (u.path == "/api/photo" and self.headers.get("Content-Type", "").startswith("image/")) else {}
        except ValueError:
            return self._send(400, {"error": "json"})
        if u.path == "/admin/api":  # страница /admin: оплата Plus, проверка пробного периода, статистика
            key = os.environ.get("QAZNA_ADMIN_KEY", "").strip()
            if not key or not hmac.compare_digest(str(data.get("key") or "").strip(), key):
                time.sleep(1)  # замедляем подбор пароля
                return self._send(403, {"text": "Неверный пароль. Скопируйте значение QAZNA_ADMIN_KEY из Railway → qazna-server → Variables."})
            act, who = data.get("action"), str(data.get("who") or "")
            if act == "stats":
                rows = A.s.q("select kind, source, medium, campaign, count(*) n from visits group by 1,2,3,4 order by n desc")
                us = A.s.q("select coalesce(sum(id glob '[0-9]*'),0) wa, coalesce(sum(id like 'w%'),0) web, "
                           "coalesce(sum(plus_until >= date('now')),0) plus from users")[0]
                lines = [f"Клиентов: WhatsApp {us['wa']}, сайт {us['web']}. С активным Plus или пробным периодом: {us['plus']}.", "",
                         "Переходы по меткам:"] + [f"• {r['kind']}: {r['source']} / {r['medium'] or '—'}{' / ' + r['campaign'] if r['campaign'] else ''} — {r['n']}" for r in rows]
                lines = lines if rows else lines[:2] + ["Переходов по меткам пока нет."]
                return self._send(200, {"text": "\n".join(visitors_text(A.s) + [""] + lines)})
            if act == "pending":  # клиенты написали «оплатил», ждут подтверждения
                rows = A.s.q("select p.user, p.plan, p.ts, p.status, p.receipt, p.note, u.name, u.ref_code code from payreq p "
                             "left join users u on u.id=p.user where p.status='wait' or (p.status='auto' and p.ts >= date('now','-7 day')) "
                             "order by p.status='auto', p.ts desc limit 50")
                return self._send(200, {"pending": [dict(r) for r in rows],
                                        "text": "" if rows else "Новых заявок об оплате нет."})
            if act == "revoke":  # авто-чек оказался без перевода
                with LOCK:
                    A.revoke_plus(who)
                return self._send(200, {"text": f"Plus у {who} отменён."})
            if act == "reject":
                with LOCK:
                    A.s.x("update payreq set status='no' where status='wait' and user=?", who)
                return self._send(200, {"text": f"Заявка {who} убрана. Plus не включён."})
            with LOCK:
                r = A.end_plus(who) if act == "end" else A.activate_plus(who, 30, str(data.get("plan") or "plus")) if act == "plus" else None
            if not r:
                return self._send(404, {"text": "Клиент не найден. Проверьте номер (так, как он пишет в WhatsApp) или код из профиля. Клиент должен хотя бы раз написать Qaz."})
            d = r["plus_until"]
            if act == "plus" and r["user"].isdigit() and whatsapp.enabled():  # клиенту из WhatsApp — сообщение в чат
                msg = r["text"]
                threading.Thread(target=whatsapp.deliver, args=(r["user"], [{"text": msg}]), daemon=True).start()
            return self._send(200, {"text": (f"Пробный период закончен для {r['user']}. Теперь напишите боту «сколько можно тратить» — он предложит Plus."
                                             if act == "end" else f"{r['text']}\nКлиент: {r['user']}. Сообщение отправлено." + (f"\nПригласившему ({r['bonus']}) — неделя Plus за друга." if r.get("bonus") else ""))})
        if u.path == "/api/signup":
            ip = (self.headers.get("X-Vercel-Forwarded-For") or self.headers.get("X-Forwarded-For") or self.client_address[0]).split(",")[0].strip()
            now_t = time.time()
            recent = [t for t in SIGNUPS.get(ip, []) if now_t - t < 3600]
            if len(recent) >= 40:  # у мобильных операторов один адрес на многих людей
                return self._send(429, {"error": "slow", "text": "Слишком много регистраций с этого адреса. Попробуйте через час."})
            SIGNUPS[ip] = recent + [now_t]
            with LOCK:
                uid, tok = A.signup(data.get("name"), data.get("ref"), bool(data.get("had")))
                return self._send(200, {"token": tok, "state": A.state(uid)})
        if u.path in ("/api/msg", "/api/voice", "/api/profile", "/api/photo", "/api/paykey", "/api/upload", "/api/prefs", "/api/phone", "/api/loginlink", "/api/delete"):
            uid = self.who(qs, data)
            if not uid:
                return self.denied()
        if u.path == "/api/profile":
            with LOCK:
                A.s.user(uid)
                if "name" in data:
                    A.s.set_user(uid, name=re.sub(r"\s+", " ", str(data["name"])).strip()[:40] or None)
                if "avatar" in data:
                    prof = clean_profile(data["avatar"])
                    old = old_profile(uid)
                    prof.update({k: old[k] for k in SERVER_KEYS if k in old})  # фото меняется только через /api/photo
                    if not PHOTO_RE.fullmatch(prof.get("photo") or ""):
                        prof.pop("ph", None)
                    A.s.set_user(uid, profile=json.dumps(prof))
                return self._send(200, A.state(uid))
        if u.path == "/api/photo":  # своё фото на аватар: приложение уже обрезало его до квадрата ~384 px
            mime = self.headers.get("Content-Type", "")
            with LOCK:
                A.s.user(uid)
                prof = old_profile(uid)
                if mime.startswith("image/jpeg"):
                    if not raw.startswith(b"\xff\xd8") or len(raw) > 400 * 1024:
                        return self._send(400, {"error": "photo", "text": "Не получилось загрузить фото. Попробуйте другое."})
                    if qs.get("ai") and avatar3d.enabled():
                        month, day = datetime.now().strftime("%Y-%m"), datetime.now().strftime("%Y-%m-%d")
                        used = int(prof.get("ai_n") or 0) if prof.get("ai_m") == month else 0
                        if prof.get("ai") == "wait":
                            return self._send(409, {"error": "wait", "text": "Qaz уже рисует вашего героя — подождите минуту."})
                        if not A.is_plus(uid):
                            return self._send(402, {"error": "plus", "text": "3D-герой из фото — в Qazna Plus. Пока можно поставить фото как есть."})
                        if used >= avatar3d.AI_PER_MONTH:
                            return self._send(429, {"error": "month", "text": f"В этом месяце вы уже сделали {used} героя из фото. Новые — в следующем месяце."})
                        if AI_DAY.get(day, 0) >= avatar3d.DAILY:
                            return self._send(429, {"error": "day", "text": "Сегодня рисуем слишком много героев. Попробуйте завтра."})
                        if day not in AI_DAY:
                            AI_DAY.clear()
                        AI_DAY[day] = AI_DAY.get(day, 0) + 1
                        prof.update(ai="wait", ai_n=used + 1, ai_m=month)
                        A.s.set_user(uid, profile=json.dumps(prof))
                        threading.Thread(target=draw_hero, args=(uid, raw), daemon=True).start()
                        return self._send(200, A.state(uid))
                    drop_photo(prof)
                    prof.update(photo=save_photo(raw), ph=1)
                elif data.get("remove"):
                    drop_photo(prof)
                    for k in ("photo", "ph", "ai"):
                        prof.pop(k, None)
                else:
                    return self._send(400, {"error": "type"})
                A.s.set_user(uid, profile=json.dumps(prof))
                return self._send(200, A.state(uid))
        if u.path == "/api/prefs":
            with LOCK:
                A.set_prefs(uid, data)
                return self._send(200, A.state(uid))
        if u.path == "/api/delete":
            if data.get("confirm") != "delete":
                return self._send(400, {"error": "confirm"})
            with LOCK:
                drop_photo(old_profile(uid))
                A.s.wipe(uid)
            return self._send(200, {"ok": True})
        if u.path == "/api/phone":
            ph = None
            if data.get("phone"):
                from social import clean_phone
                ph = clean_phone(data["phone"])
                if not ph:
                    return self._send(400, {"error": "phone", "text": "Номер в формате +7 7XX XXX XX XX."})
            with LOCK:
                A.s.set_user(uid, phone=ph)
                return self._send(200, A.state(uid))
        if u.path == "/api/loginlink":  # ссылка для входа с другого устройства; старые ссылки продолжают работать
            from assistant import PUBLIC_URL
            with LOCK:
                tok = A.s.new_token(uid, "app")
            return self._send(200, {"url": f"{PUBLIC_URL}/app/?t={tok}"})
        if u.path == "/api/paykey":
            with LOCK:
                key = A.s.new_token(uid, "pay")
            from assistant import PUBLIC_URL
            return self._send(200, {"url": f"{PUBLIC_URL}/api/pay?key={key}"})
        if u.path == "/api/upload":  # фото чека или PDF (чек, выписка Kaspi) из приложения
            mime = self.headers.get("Content-Type", "")
            if not (mime.startswith("image/") or "pdf" in mime or "csv" in mime) or not raw:
                return self._send(400, {"error": "type"})
            with tempfile.NamedTemporaryFile(suffix=".pdf" if "pdf" in mime else ".csv" if "csv" in mime else ".img", delete=False) as f:
                f.write(raw)
            try:
                with LOCK:
                    rs = A.handle_file(uid, f.name, mime)
            finally:
                os.unlink(f.name)
            return self._send(200, {"replies": public(rs)})
        if u.path == "/api/msg":
            text = (data.get("text") or "").strip()[:500]
            if not text:
                return self._send(400, {"error": "empty"})
            # офлайн-очередь приложения: cid — номер записи (повтор не задвоит), ts — когда её сделали
            cid = re.sub(r"[^\w-]", "", str(data.get("cid") or ""))[:40]
            when = None
            try:
                when = datetime.fromisoformat(str(data["ts"])[:19]) if data.get("ts") else None
            except ValueError:
                pass
            now = datetime.now()
            if when and not (now - timedelta(days=7) <= when <= now + timedelta(minutes=5)):
                when = None
            with LOCK:
                if cid and not A.s.once(uid, "cid:" + cid):
                    return self._send(200, {"replies": [], "dup": True})
                rs = A.handle(uid, text, when) if when else A.handle(uid, text)
            return self._send(200, {"replies": public(rs)})
        if u.path == "/api/voice":
            try:
                import voice, faster_whisper  # noqa: F401 — на рабочем сервере распознавание голоса может быть выключено
            except ImportError:
                return self._send(200, {"heard": "", "replies": [{"text": "Голосовые сообщения в приложении скоро заработают. Пока напишите текстом: «продукты 4500»."}]})
            with tempfile.NamedTemporaryFile(suffix=".audio", delete=False) as f:
                f.write(raw)
            try:
                heard = voice.transcribe(f.name)
            finally:
                os.unlink(f.name)
            if not heard:
                return self._send(200, {"heard": "", "replies": [{"text": "Не расслышал. Попробуйте ещё раз или напишите текстом."}]})
            with LOCK:
                rs = A.handle(uid, heard)
            return self._send(200, {"heard": heard, "replies": public(rs)})
        return self._send(404, {"error": "not found"})


if __name__ == "__main__":
    threading.Thread(target=reminder_loop, daemon=True).start()
    host, port = os.environ.get("HOST", "127.0.0.1"), int(os.environ.get("PORT", "8090"))
    print(f"Qazna: http://{host}:{port}/  чат-симулятор: http://{host}:{port}/chat")
    if whatsapp.enabled():  # логотип и описание профиля WhatsApp: ставим один раз на каждую версию картинки
        def _profile():
            import hashlib as _h
            mark = "wa-profile-" + _h.sha256(open(whatsapp.PROFILE_PIC, "rb").read()).hexdigest()[:12]
            if A.s.q("select 1 from sent where user='_system' and key=?", mark):
                return
            r = whatsapp.set_profile()
            print("WhatsApp profile:", json.dumps(r, ensure_ascii=False), flush=True)
            if isinstance(r.get("profile"), dict) and r["profile"].get("success"):
                A.s.x("insert or ignore into sent(user,key) values('_system',?)", mark)
        threading.Thread(target=_profile, daemon=True).start()
    ThreadingHTTPServer((host, port), H).serve_forever()
