FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY requirements.txt /app/requirements.txt
COPY telegram_notifier/requirements.txt /app/telegram_notifier/requirements.txt

RUN pip install --no-cache-dir \
    -r /app/requirements.txt \
    -r /app/telegram_notifier/requirements.txt

COPY telegram_notifier/main.py .

CMD ["python", "main.py"]
