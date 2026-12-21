"""Своё фото → 3D-герой в стиле Qazna (OpenAI Images, правка по двум картинкам). Только stdlib.

Ключ — тот же OPENAI_API_KEY, что и для голосовых. Включается переменной QAZNA_AVATAR3D=1.
Цена — одна картинка 1024×1024 в среднем качестве; OpenAI берёт за токены (картинки: $8 за 1M на входе, $30 за 1M на выходе),
точную сумму за одного героя видно в кабинете OpenAI → Usage.
Фото человека уходит в OpenAI только для рисования; у нас сохраняется лишь готовый герой.
Лимиты: AI_PER_MONTH на человека и DAILY на весь сервис в сутки — чтобы расход был предсказуемым.
"""
import base64
import json
import os
import urllib.request
import uuid

KEY = os.environ.get("OPENAI_API_KEY", "").strip().strip("\"'")
ON = os.environ.get("QAZNA_AVATAR3D") == "1"
MODEL = os.environ.get("QAZNA_AVATAR_MODEL", "gpt-image-2.6-flare")  # gpt-image-1 OpenAI отключил в октябре 2026
QUALITY = os.environ.get("QAZNA_AVATAR_QUALITY", "medium")
AI_PER_MONTH = int(os.environ.get("QAZNA_AVATAR_MONTH", "2"))
DAILY = int(os.environ.get("QAZNA_AVATAR_DAILY", "30"))
STYLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "brand", "avatar-1.png")

PROMPT = ("Turn the person from the first image into a 3D cartoon character drawn in exactly the same style as the second image: "
          "soft Pixar-like 3D render, smooth skin, big friendly eyes, gentle smile, head and shoulders, facing the camera, centered, "
          "plain solid jade green background (#19B884), navy top. Keep the person's recognizable features: face shape, skin tone, "
          "hair style and colour, beard, glasses, headscarf if present. No text, no logos, no other people.")


def enabled():
    return ON and bool(KEY)


def make(photo_jpeg):
    """Готовый 3D-герой (JPEG) или исключение."""
    b = uuid.uuid4().hex
    parts = []
    for k, v in (("model", MODEL), ("prompt", PROMPT), ("size", "1024x1024"), ("quality", QUALITY),
                 ("output_format", "jpeg"), ("output_compression", "80"), ("n", "1")):
        parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    for name, data, mime in (("photo.jpg", photo_jpeg, "image/jpeg"), ("style.png", open(STYLE, "rb").read(), "image/png")):
        parts.append(f'--{b}\r\nContent-Disposition: form-data; name="image[]"; filename="{name}"\r\nContent-Type: {mime}\r\n\r\n'.encode()
                     + data + b"\r\n")
    parts.append(f"--{b}--\r\n".encode())
    req = urllib.request.Request("https://api.openai.com/v1/images/edits", data=b"".join(parts), method="POST",
                                 headers={"Authorization": f"Bearer {KEY}", "Content-Type": f"multipart/form-data; boundary={b}"})
    with urllib.request.urlopen(req, timeout=180) as r:
        out = json.loads(r.read())
    return base64.b64decode(out["data"][0]["b64_json"])
