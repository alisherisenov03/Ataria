"""WhatsApp-канал «Жолдас» через официальный WhatsApp Cloud API (Meta). Только stdlib.

ВАЖНО про стоимость: с 01.10.2026 Meta берёт плату за каждое доставленное сообщение (1 000 сервисных
сообщений на номер в месяц бесплатно, дальше ≈ 8 ₸/сообщение по данным bizmedia.kz — сверить с прайсом Meta).
Ученик за месяц получает сотни ответов → при 1000 ₸/мес обучение через WhatsApp API убыточно.
Рекомендуемая схема: WhatsApp — продажи, оплата и напоминания; обучение — сайт-тренажёр и Telegram.
Этот модуль — для теста или для ограниченного режима (например, «вопрос дня»).

Политика Meta (с 15.01.2026): нельзя ИИ-ассистента общего назначения. Бот отвечает ТОЛЬКО по ПДД РК (см. core.handle).

Переменные окружения:
  WA_TOKEN         — постоянный токен системного пользователя (Meta Business → System users)
  WA_PHONE_ID      — Phone number ID из WhatsApp Manager
  WA_VERIFY        — любая строка для проверки вебхука
  PUBLIC_VIDEO_URL — https-адрес папки с видео (например, на вашем хостинге в РК)
Запуск: python3 whatsapp_webhook.py  (порт 8080, поставить за HTTPS-прокси, адрес вебхука указать в Meta App)
"""
import json
import os
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

import core

TOKEN = os.environ.get("WA_TOKEN", "")
PHONE_ID = os.environ.get("WA_PHONE_ID", "")
VERIFY = os.environ.get("WA_VERIFY", "joldas")
VIDEO_URL = os.environ.get("PUBLIC_VIDEO_URL", "")
GRAPH = f"https://graph.facebook.com/v21.0/{PHONE_ID}/messages"


def send(to, payload):
    body = json.dumps({"messaging_product": "whatsapp", "to": to, **payload}).encode()
    req = urllib.request.Request(GRAPH, data=body, headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def deliver(to, replies):
    for r in replies:
        if r.video and VIDEO_URL:
            send(to, {"type": "video", "video": {"link": f"{VIDEO_URL.rstrip('/')}/{r.video}", "caption": r.text}})
        elif r.buttons:
            # reply buttons: максимум 3 кнопки, подпись ≤ 20 символов, текст ≤ 1024
            btns = [{"type": "reply", "reply": {"id": b, "title": b[:20]}} for b in r.buttons[:3]]
            send(to, {"type": "interactive", "interactive": {"type": "button", "body": {"text": r.text[:1024]},
                                                               "action": {"buttons": btns}}})
        else:
            send(to, {"type": "text", "text": {"body": r.text}})


class H(BaseHTTPRequestHandler):
    def do_GET(self):  # проверка вебхука Meta
        from urllib.parse import urlparse, parse_qs
        q = parse_qs(urlparse(self.path).query)
        if q.get("hub.verify_token", [""])[0] == VERIFY:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(q.get("hub.challenge", [""])[0].encode())
        else:
            self.send_response(403)
            self.end_headers()

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        self.send_response(200)
        self.end_headers()
        for entry in data.get("entry", []):
            for ch in entry.get("changes", []):
                for m in ch.get("value", {}).get("messages", []):
                    frm = m.get("from")
                    if m.get("type") == "text":
                        text = m["text"]["body"]
                    elif m.get("type") == "interactive":
                        text = m["interactive"].get("button_reply", {}).get("id", "")
                    else:
                        text = "help"
                    try:
                        deliver(frm, core.handle("wa:" + frm, text))
                    except Exception as e:
                        print("send error:", e)


if __name__ == "__main__":
    print("Жолдас: WhatsApp webhook на :8080")
    HTTPServer(("0.0.0.0", 8080), H).serve_forever()
