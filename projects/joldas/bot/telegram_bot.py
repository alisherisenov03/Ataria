"""Telegram-канал «Жолдас» (long polling, только stdlib).
Запуск:  TELEGRAM_TOKEN=... ADMIN_ID=<ваш числовой id> python3 telegram_bot.py
Токен — у @BotFather. Не храните токен в коде и не присылайте его в чат.
Админ-команда: /grant <user_id> <дней> — открыть доступ после оплаты Kaspi.
"""
import json
import os
import time
import urllib.parse
import urllib.request
import uuid

import core

TOKEN = os.environ["TELEGRAM_TOKEN"]
ADMIN = os.environ.get("ADMIN_ID", "")
API = f"https://api.telegram.org/bot{TOKEN}/"
VIDEOS = os.environ.get("JOLDAS_VIDEOS", os.path.join(core.HERE, "..", "media", "video"))
_file_ids = {}   # кэш file_id: видео загружается в Telegram один раз


def call(method, **params):
    data = urllib.parse.urlencode({k: (json.dumps(v) if isinstance(v, (dict, list)) else v) for k, v in params.items()}).encode()
    with urllib.request.urlopen(API + method, data=data, timeout=60) as r:
        return json.load(r)


def send_video(chat, name, caption):
    if name in _file_ids:
        return call("sendVideo", chat_id=chat, video=_file_ids[name], caption=caption)
    boundary = uuid.uuid4().hex
    path = os.path.join(VIDEOS, name)
    with open(path, "rb") as f:
        blob = f.read()
    parts = []
    for k, v in (("chat_id", str(chat)), ("caption", caption), ("supports_streaming", "true")):
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="video"; filename="{name}"\r\n'
                 f'Content-Type: video/mp4\r\n\r\n'.encode() + blob + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    req = urllib.request.Request(API + "sendVideo", data=b"".join(parts),
                                 headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    with urllib.request.urlopen(req, timeout=120) as r:
        res = json.load(r)
    try:
        _file_ids[name] = res["result"]["video"]["file_id"]
    except KeyError:
        pass
    return res


def deliver(chat, replies):
    for r in replies:
        if r.video:
            send_video(chat, r.video, r.text)
            continue
        kb = {"keyboard": [[{"text": b} for b in r.buttons]], "resize_keyboard": True} if r.buttons else {"remove_keyboard": True}
        call("sendMessage", chat_id=chat, text=r.text, reply_markup=kb)


def main():
    offset = 0
    print("Жолдас: Telegram-бот запущен")
    while True:
        try:
            upd = call("getUpdates", offset=offset, timeout=50)
        except Exception as e:  # сеть: пауза и повтор
            print("getUpdates:", e)
            time.sleep(5)
            continue
        for u in upd.get("result", []):
            offset = u["update_id"] + 1
            m = u.get("message") or {}
            chat, text = m.get("chat", {}).get("id"), m.get("text", "")
            if not chat:
                continue
            if text.startswith("/grant") and str(chat) == ADMIN:
                _, uid, days = (text.split() + ["30"])[:3]
                until = core.grant("tg:" + uid, int(days))
                call("sendMessage", chat_id=chat, text=f"Доступ для {uid} до {time.strftime('%d.%m.%Y', time.localtime(until))}")
                call("sendMessage", chat_id=uid, text="Оплата получена, доступ открыт на 30 дней. Нажми «старт»!")
                continue
            replies = core.handle("tg:" + str(chat), text)
            if text.lower() in ("оплата", "/pay") and ADMIN:
                call("sendMessage", chat_id=ADMIN, text=f"Запрос оплаты от {chat} (@{m.get('from', {}).get('username', '')}). "
                                                       f"Выставьте счёт Kaspi, затем /grant {chat} 30")
            deliver(chat, replies)


if __name__ == "__main__":
    main()
