"""Распознавание голосовых через OpenAI (gpt-4o-mini-transcribe, около $0.003 за минуту). Только stdlib.

Ключ — переменная окружения OPENAI_API_KEY (в Railway, не в коде и не в чате).
Без ключа функция enabled() возвращает False и бот просит написать текстом.
"""
import json
import os
import urllib.request
import uuid

KEY = os.environ.get("OPENAI_API_KEY", "").strip().strip("\"'")  # лишние пробелы и кавычки при вставке
MODEL = os.environ.get("QAZNA_STT_MODEL", "gpt-4o-mini-transcribe")
MAX_BYTES = 3 * 1024 * 1024  # ~3 минуты голосового WhatsApp — длиннее не принимаем, чтобы не тратить лишнее
# подсказка модели: как обычно звучат сообщения (суммы, категории, казахские слова)
PROMPT = ("Учёт расходов. Например: продукты 4500, такси 2000, зарплата 350000 10 числа, платёж интернет 5000 15 числа, "
          "рассрочка телефон 15000 6 месяцев, копилка отпуск 300000, депозит Kaspi 500000. "
          "Азық-түлік 4500, жалақы, төлем, жинақ. Kaspi, Halyk, Freedom, Jusan.")


def enabled():
    return bool(KEY)


def transcribe(path, filename="voice.ogg", mime="audio/ogg"):
    data = open(path, "rb").read()
    if len(data) > MAX_BYTES:
        raise ValueError("too long")
    b = uuid.uuid4().hex
    parts = []
    for k, v in (("model", MODEL), ("prompt", PROMPT), ("response_format", "json")):
        parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    parts.append(f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="{filename}"\r\nContent-Type: {mime}\r\n\r\n'.encode()
                 + data + b"\r\n")
    parts.append(f"--{b}--\r\n".encode())
    req = urllib.request.Request("https://api.openai.com/v1/audio/transcriptions", data=b"".join(parts), method="POST",
                                 headers={"Authorization": f"Bearer {KEY}", "Content-Type": f"multipart/form-data; boundary={b}"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return (json.loads(r.read()).get("text") or "").strip()


# ---------- разбор неразборчивых сообщений: ИИ переписывает фразу в понятную боту команду,
# а саму запись делает обычный разбор Qaz (ИИ ничего не записывает сам и не видит бюджет)
CHAT_MODEL = os.environ.get("QAZNA_LLM_MODEL", "gpt-4o-mini")
REWRITE = """Ты помогаешь боту учёта расходов в Казахстане понять сообщение пользователя (опечатки, сокращения, смесь русского и казахского, расшифровка голосового).
Перепиши сообщение в ОДНУ команду по одному из образцов, сохранив суммы, числа, названия и язык пользователя (русский или казахский):
продукты 4500 | такси 2000 | зарплата 350000 10 числа | платёж интернет 5000 15 числа | рассрочка телефон 15000 6 месяцев |
копилка отпуск 300000 | отложил 10000 на отпуск | депозит Kaspi 500000 14% | пополнил Kaspi 50000 | снял с Kaspi 20000 |
Ерлан одолжил 20000 | Ерлан вернул 5000 | подписка Netflix 3990 | кешбэк Kaspi продукты 5% | сколько можно тратить | отчёт за неделю |
мои платежи | мои копилки | мои депозиты | мои долги | отменить последнее | помощь
Если в сообщении несколько трат, оставь только первую. Ничего не придумывай: если сумма не названа, не добавляй её.
Если сообщение не про деньги и не подходит ни к одному образцу, ответь ровно: NONE
Ответ — только команда, без пояснений и кавычек."""


def rewrite(text):
    """Понятная команда или None. Только при наличии ключа; ошибки сети не мешают боту."""
    if not KEY or not text or len(text) > 500:
        return None
    body = json.dumps({"model": CHAT_MODEL, "temperature": 0, "max_tokens": 40,
                       "messages": [{"role": "system", "content": REWRITE}, {"role": "user", "content": text}]}).encode()
    req = urllib.request.Request("https://api.openai.com/v1/chat/completions", data=body, method="POST",
                                 headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            out = (json.loads(r.read())["choices"][0]["message"]["content"] or "").strip().strip("«»\"' ")
    except Exception as e:
        print("LLM error:", str(e)[:200], flush=True)
        return None
    if not out or out.upper().startswith("NONE") or len(out) > 120 or "\n" in out:
        return None
    return out
