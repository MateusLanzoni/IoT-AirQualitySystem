FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt /app/requirements.txt
COPY sensor_service/requirements.txt /app/sensor_service/requirements.txt

RUN pip install --no-cache-dir \
    -r /app/requirements.txt \
    -r /app/sensor_service/requirements.txt

COPY . .

CMD ["python", "main_sensor.py"]
