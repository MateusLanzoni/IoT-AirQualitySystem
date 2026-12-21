FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt /app/requirements.txt
COPY decision_service/requirements.txt /app/decision_service/requirements.txt

RUN pip install --no-cache-dir \
    -r /app/requirements.txt \
    -r /app/decision_service/requirements.txt

COPY . .

ENV SERVER_HOST=0.0.0.0

EXPOSE 8002

CMD ["python", "main.py"]
