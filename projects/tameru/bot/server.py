"""Сервер Tameru (только stdlib + наши модули).

  /            — сайт (../site/index.html)
  /app/        — веб-приложение (PWA)
  /chat        — симулятор переписки: проверить бота без номера WhatsApp
  /api/msg     — POST {user, text} → ответы
  /api/voice   — POST аудио (?user=) → распознанный текст + ответы
  /api/state   — GET ?user= → данные для приложения
  /api/poll    — GET ?user= → напоминания, накопившиеся для симулятора
  /wa          — вебхук WhatsApp Cloud API (GET проверка, POST сообщения)

ПРОТОТИП: у /api нет авторизации. Перед запуском для людей — вход по коду из WhatsApp и HTTPS.
Запуск: python3 server.py  (порт 8090, слушает 127.0.0.1; HOST=0.0.0.0 — для сети)
"""
import json
import mimetypes
import os
import tempfile
import threading
import time
import urllib.parse
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import render
import whatsapp
from assistant import Assistant

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "..", "site")
BRAND = os.path.join(HERE, "..", "brand")
A = Assistant()
LOCK = threading.Lock()
INBOX = {}  # напоминания для пользователей симулятора


def public(replies):
    out = []
    for r in replies:
        if "image" in r:
            out.append({"image": "/img/" + os.path.basename(r["image"]), "caption": r.get("caption", "")})
        else:
            out.append(r)
    return out


def reminder_loop():
    while True:
        try:
            now = datetime.now()
            for u in A.s.q("select id from users"):
                with LOCK:
                    rs = A.reminders(u["id"], now)
                if not rs:
                    continue
                if u["id"].isdigit() and whatsapp.enabled():
                    whatsapp.deliver(u["id"], rs)
                else:
                    INBOX.setdefault(u["id"], []).extend(public(rs))
        except Exception as e:  # напоминания не должны ронять сервер
            print("reminders:", e)
        time.sleep(60)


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

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        qs = dict(urllib.parse.parse_qsl(u.query))
        p = u.path
        if p == "/wa":
            ok, body = whatsapp.verify(qs)
            return self._send(200 if ok else 403, body, "text/plain")
        if p == "/api/state":
            with LOCK:
                return self._send(200, A.state(qs.get("user", "demo")))
        if p == "/api/poll":
            return self._send(200, INBOX.pop(qs.get("user", "demo"), []))
        if p == "/chat":
            return self._file(os.path.join(HERE, "sim.html"))
        if p.startswith("/img/"):
            return self._file(os.path.join(render.OUT, os.path.basename(p)))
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
        if u.path == "/api/msg":
            data = json.loads(raw or b"{}")
            text = (data.get("text") or "").strip()[:500]
            if not text:
                return self._send(400, {"error": "empty"})
            with LOCK:
                rs = A.handle(data.get("user") or "demo", text, name=data.get("name"))
            return self._send(200, {"replies": public(rs)})
        if u.path == "/api/voice":
            import voice
            with tempfile.NamedTemporaryFile(suffix=".audio", delete=False) as f:
                f.write(raw)
            try:
                heard = voice.transcribe(f.name)
            finally:
                os.unlink(f.name)
            if not heard:
                return self._send(200, {"heard": "", "replies": [{"text": "Не расслышал. Попробуйте ещё раз или напишите текстом."}]})
            with LOCK:
                rs = A.handle(qs.get("user") or "demo", heard)
            return self._send(200, {"heard": heard, "replies": public(rs)})
        return self._send(404, {"error": "not found"})


if __name__ == "__main__":
    threading.Thread(target=reminder_loop, daemon=True).start()
    host, port = os.environ.get("HOST", "127.0.0.1"), int(os.environ.get("PORT", "8090"))
    print(f"Tameru: http://{host}:{port}/  чат-симулятор: http://{host}:{port}/chat")
    ThreadingHTTPServer((host, port), H).serve_forever()
