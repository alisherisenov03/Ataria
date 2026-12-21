"""WhatsApp Cloud API (Meta) для Qazna. Только stdlib.

Переменные окружения (НЕ хранить в коде и не присылать в чат):
  QAZNA_WA_TOKEN      — постоянный токен системного пользователя Meta Business
  QAZNA_WA_PHONE_ID   — Phone number ID (WhatsApp Manager)
  QAZNA_WA_VERIFY     — любая строка для проверки вебхука
  QAZNA_WA_APP_SECRET — App Secret приложения Meta, чтобы проверять подпись входящих запросов

Для теста номер покупать не нужно: Meta даёт бесплатный тестовый номер,
писать с него можно на 5 номеров, добавленных вручную.

Стоимость (проверить по прайсу Meta перед запуском): по данным ряда источников, с 01.10.2026 сервисные
ответы снова платные сверх 1 000 в месяц на номер. Поэтому ежедневный учёт выгоднее вести в приложении
или Telegram, а WhatsApp оставить для приёма голосовых, напоминаний и продаж.
"""
import hashlib
import hmac
import json
import re
import time
import os
import tempfile
import urllib.error
import urllib.request
import uuid

TOKEN = os.environ.get("QAZNA_WA_TOKEN", "")
PHONE_ID = os.environ.get("QAZNA_WA_PHONE_ID", "")
VERIFY = os.environ.get("QAZNA_WA_VERIFY", "")
SECRET = os.environ.get("QAZNA_WA_APP_SECRET", "")
GRAPH = "https://graph.facebook.com/v21.0"
NUMBER = os.environ.get("QAZNA_WA_NUMBER", "77085000123")  # номер Qaz для ссылок wa.me


def enabled():
    return bool(TOKEN and PHONE_ID)


def verify(qs):
    if VERIFY and qs.get("hub.mode") == "subscribe" and qs.get("hub.verify_token") == VERIFY:
        return True, qs.get("hub.challenge", "")
    return False, "forbidden"


def signature_ok(raw, header):
    if not SECRET:
        return False  # без секрета не принимаем ничего — защита от подделки запросов
    good = "sha256=" + hmac.new(SECRET.encode(), raw, hashlib.sha256).hexdigest()
    return hmac.compare_digest(good, header or "")


def _req(url, data=None, headers=None, method=None):
    h = {"Authorization": f"Bearer {TOKEN}"}
    h.update(headers or {})
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


APP_ID = os.environ.get("QAZNA_WA_APP_ID", "4644680405772974")  # приложение Meta «Qazna»
PROFILE_PIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "brand", "wa-profile.jpg")


def set_profile():
    """Логотип и описание профиля Qaz в WhatsApp. Возвращает ответы Meta по шагам (без токена)."""
    res = {}
    def step(name, fn):
        try:
            res[name] = fn()
        except urllib.error.HTTPError as e:
            res[name] = {"error": e.code, "body": e.read().decode("utf-8", "replace")[:500]}
        except Exception as e:
            res[name] = {"error": str(e)[:300]}
        return res[name]
    pic = open(PROFILE_PIC, "rb").read()
    up = step("upload_session", lambda: json.loads(_req(
        f"{GRAPH}/{APP_ID}/uploads?file_name=qazna.jpg&file_length={len(pic)}&file_type=image/jpeg", b"", method="POST")))
    handle = None
    if isinstance(up, dict) and up.get("id"):
        h = step("upload", lambda: json.loads(_req(f"{GRAPH}/{up['id']}", pic,
                                                   {"Authorization": f"OAuth {TOKEN}", "file_offset": "0"}, "POST")))
        handle = isinstance(h, dict) and h.get("h")
    body = {"messaging_product": "whatsapp", "vertical": "FINANCE",
            "about": "Qaz — помощник по бюджету. Пишите траты: «продукты 4500»",
            "description": "Qazna — личный финансовый помощник в WhatsApp: учёт трат, лимит на день до зарплаты, "
                           "напоминания о платежах, копилки и семейный бюджет. ИП «Ecomkz».",
            "email": "ataria.ecommerce@gmail.com",
            "websites": ["https://qazna-kz.vercel.app/"]}
    if handle:
        body["profile_picture_handle"] = handle
    step("profile", lambda: json.loads(_req(f"{GRAPH}/{PHONE_ID}/whatsapp_business_profile",
                                            json.dumps(body).encode(), {"Content-Type": "application/json"}, "POST")))
    step("number", lambda: json.loads(_req(
        f"{GRAPH}/{PHONE_ID}?fields=verified_name,name_status,new_name_status,display_phone_number,quality_rating,code_verification_status")))
    return res


def send(to, payload):
    body = json.dumps({"messaging_product": "whatsapp", "to": to, **payload}).encode()
    return json.loads(_req(f"{GRAPH}/{PHONE_ID}/messages", body, {"Content-Type": "application/json"}))


def upload_image(path):
    boundary = uuid.uuid4().hex
    with open(path, "rb") as f:
        img = f.read()
    parts = [
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"messaging_product\"\r\n\r\nwhatsapp\r\n".encode(),
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"type\"\r\n\r\nimage/png\r\n".encode(),
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"r.png\"\r\nContent-Type: image/png\r\n\r\n".encode()
        + img + b"\r\n",
        f"--{boundary}--\r\n".encode(),
    ]
    r = json.loads(_req(f"{GRAPH}/{PHONE_ID}/media", b"".join(parts),
                        {"Content-Type": f"multipart/form-data; boundary={boundary}"}))
    return r["id"]


def deliver(to, replies):
    for r in replies:
        try:
            if r.get("contact"):  # визитка «Qazna»: сохранив её, клиент видит в списке чатов имя, а не номер
                send(to, {"type": "contacts", "contacts": [{
                    "name": {"formatted_name": "Qazna", "first_name": "Qazna"},
                    "org": {"company": "Qazna"},
                    "phones": [{"phone": "+" + NUMBER, "wa_id": NUMBER, "type": "WORK"}],
                    "urls": [{"url": "https://qazna-kz.vercel.app/", "type": "WORK"}]}]})
            elif "image" in r:
                send(to, {"type": "image", "image": {"id": upload_image(r["image"]), "caption": r.get("caption", "")[:1000]}})
            else:
                send(to, {"type": "text", "text": {"body": r["text"][:4000]}})
        except Exception as e:
            print("wa send:", e)


LAST_IN = {}  # номер -> время последнего входящего: окно 24 часа, в которое WhatsApp пропускает обычный текст
OWNER_TEMPLATE = os.environ.get("QAZNA_OWNER_TEMPLATE", "")  # одобренный Meta шаблон для уведомлений владельцу


def alert(to, text):
    """Сообщение владельцу. Писал боту за последние 23 часа — обычный текст; иначе — шаблон
    (без шаблона WhatsApp такое сообщение не доставит, заявка всё равно ждёт в /admin)."""
    import time
    if time.time() - LAST_IN.get(to, 0) < 23 * 3600 or not OWNER_TEMPLATE:
        return deliver(to, [{"text": text}])
    short = re.sub(r"\s+", " ", text.replace("Qazna: ", "")).split(" Проверьте")[0].split(" Если перевода")[0][:300]
    try:
        send(to, {"type": "template", "template": {"name": OWNER_TEMPLATE, "language": {"code": "ru"},
                  "components": [{"type": "body", "parameters": [{"type": "text", "text": short}]}]}})
    except Exception as e:
        print("wa template:", e)


def download_media(media_id):
    meta = json.loads(_req(f"{GRAPH}/{media_id}"))
    data = _req(meta["url"])
    f = tempfile.NamedTemporaryFile(suffix=".ogg", delete=False)
    f.write(data)
    f.close()
    return f.name


def process(payload, assistant, lock):
    """Разобрать вебхук Meta и ответить."""
    for entry in payload.get("entry", []):
        for ch in entry.get("changes", []):
            v = ch.get("value", {})
            names = {c["wa_id"]: c.get("profile", {}).get("name") for c in v.get("contacts", [])}
            for m in v.get("messages", []):
                frm = m.get("from")
                LAST_IN[frm] = time.time()
                text = None
                heard = None
                if m.get("type") == "text":
                    text = m["text"]["body"]
                elif m.get("type") == "audio":
                    import stt
                    if not stt.enabled():  # распознавание голоса выключено (нет ключа OpenAI)
                        deliver(frm, [{"text": "Голосовые я пока не слушаю — напишите, пожалуйста, текстом: «продукты 4500»."}])
                        continue
                    path = download_media(m["audio"]["id"])
                    try:
                        heard = text = stt.transcribe(path, mime=(m["audio"].get("mime_type") or "audio/ogg").split(";")[0])
                    except Exception as e:
                        detail = e.read().decode("utf-8", "replace")[:300] if hasattr(e, "read") else ""
                        print("STT error:", str(e)[:200], detail, flush=True)
                        heard = text = ""
                    finally:
                        os.unlink(path)
                elif m.get("type") in ("image", "document"):  # фото чека, PDF-чек, выписка любого банка
                    media = m[m["type"]]
                    mime = media.get("mime_type", "")
                    if not (mime.startswith("image/") or "pdf" in mime or "csv" in mime):
                        deliver(frm, [{"text": "Пришлите фото чека или выписку банка (PDF или CSV): Kaspi, Halyk, Freedom, Jusan и другие."}])
                        continue
                    path = download_media(media["id"])
                    try:
                        with lock:
                            rs = assistant.handle_file(frm, path, mime, name=names.get(frm))
                    finally:
                        os.unlink(path)
                    deliver(frm, rs)
                    continue
                if not text:
                    deliver(frm, [{"text": "Не расслышал. Напишите, например: «продукты 4500»."}])
                    continue
                with lock:
                    rs = assistant.handle(frm, text, name=names.get(frm))
                if heard:
                    rs = [{"text": f"Услышал: «{heard}»"}] + rs
                deliver(frm, rs)
