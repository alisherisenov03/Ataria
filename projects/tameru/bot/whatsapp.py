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
import os
import tempfile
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
            if "image" in r:
                send(to, {"type": "image", "image": {"id": upload_image(r["image"]), "caption": r.get("caption", "")[:1000]}})
            else:
                send(to, {"type": "text", "text": {"body": r["text"][:4000]}})
        except Exception as e:
            print("wa send:", e)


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
                text = None
                heard = None
                if m.get("type") == "text":
                    text = m["text"]["body"]
                elif m.get("type") == "audio":
                    try:
                        import voice, faster_whisper  # noqa: F401
                    except ImportError:  # распознавание голоса пока выключено
                        deliver(frm, [{"text": "Голосовые я пока не слушаю — напишите, пожалуйста, текстом: «продукты 4500»."}])
                        continue
                    path = download_media(m["audio"]["id"])
                    try:
                        heard = text = voice.transcribe(path)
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
