FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt /app/requirements.txt
COPY catalog_service/requirements.txt /app/catalog_service/requirements.txt

RUN pip install --no-cache-dir \
    -r /app/requirements.txt \
    -r /app/catalog_service/requirements.txt

COPY catalog_service/ .

ENV SERVER_HOST=0.0.0.0

EXPOSE 8001

CMD ["python", "main.py"]
