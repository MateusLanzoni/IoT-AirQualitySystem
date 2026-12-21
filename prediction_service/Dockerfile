FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY requirements.txt /app/requirements.txt
COPY prediction_service/requirements.txt /app/prediction_service/requirements.txt

RUN pip install --no-cache-dir \
    -r /app/requirements.txt \
    -r /app/prediction_service/requirements.txt

COPY prediction_service/app ./app
COPY prediction_service/model ./model
COPY prediction_service/train.py prediction_service/check_model.py ./

EXPOSE 8003

CMD ["python", "-m", "app.main"]
