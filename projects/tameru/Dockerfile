# Рабочий сервер Qazna: сайт + приложение + API + бот. Данные — в /data (диск Railway).
FROM debian:trixie-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
      python3 python3-cairo python3-numpy fonts-inter \
      tesseract-ocr tesseract-ocr-rus tesseract-ocr-kaz poppler-utils ca-certificates \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /srv
COPY bot ./bot
COPY site ./site
COPY brand ./brand
ENV HOST=0.0.0.0 PORT=8080 QAZNA_PROD=1 TAMERU_DB=/data/qazna.sqlite3 PYTHONUNBUFFERED=1
EXPOSE 8080
CMD ["python3", "bot/server.py"]
