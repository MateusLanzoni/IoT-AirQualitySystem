FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt /app/requirements.txt
COPY adaptor_service/requirements.txt /app/adaptor_service/requirements.txt

RUN pip install --no-cache-dir \
    -r /app/requirements.txt \
    -r /app/adaptor_service/requirements.txt

COPY . .

CMD ["python", "main_adaptor.py"]
