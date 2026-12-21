# Qazna — финансовый помощник с гусём Qaz

Qazna (каз. «қазына» — сокровищница, рус. «казна»). Маскот — гусь Qaz с золотым яйцом. Бренд: `brand/BRAND.md`, маскот `brand/qaz.png`, варианты в `brand/qazna/`.

## Что внутри
- `bot/` — ассистент: разбор фраз (`nlu.py`), бюджет/напоминания (`assistant.py`), SQLite (`store.py`),
  карточки-отчёты PNG (`render.py`), голос (`voice.py`, faster-whisper), WhatsApp Cloud API (`whatsapp.py`),
  сервер (`server.py`), симулятор чата (`sim.html`), тесты (`test_assistant.py`), демо-данные (`seed_demo.py`).
- `site/` — лендинг + PWA-приложение (`site/app/`), устанавливается на телефон с сайта.
- `demo/` — первый дизайн-макет (ещё под старым названием «Карман»).
- `docs/PRODUCT.md` — концепция и дорожная карта.

## Запуск
```bash
pip install pycairo faster-whisper numpy   # + ffmpeg в системе
python3 bot/seed_demo.py                    # демо-пользователь «demo»
python3 bot/server.py                       # http://127.0.0.1:8090
```
- `/` — лендинг, `/app/?user=demo` — приложение, `/chat` — симулятор WhatsApp-чата.
- Тесты: `python3 bot/test_assistant.py`.

## WhatsApp (когда будет готово)
Переменные окружения: `WA_TOKEN`, `WA_PHONE_ID`, `WA_VERIFY`, `WA_APP_SECRET`. Вебхук — `/wa`.
Ключи хранить только в переменных окружения, не в коде.

## Ограничения прототипа
- Нет авторизации (пользователь по `?user=`) — перед запуском нужен вход по номеру/OTP.
- Казахская речь распознаётся плохо (модель small) — нужна модель крупнее или дообученная.
- Фото чеков и импорт PDF-выписки Kaspi — следующая версия.
