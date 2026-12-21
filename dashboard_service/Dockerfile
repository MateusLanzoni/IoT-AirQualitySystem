FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY requirements.txt /app/requirements.txt
COPY dashboard_service/requirements.txt /app/dashboard_service/requirements.txt

RUN pip install --no-cache-dir \
    -r /app/requirements.txt \
    -r /app/dashboard_service/requirements.txt

COPY env_loader.py .
COPY dashboard_service/auth_store.py auth_store.py
COPY dashboard_service/main.py main.py
COPY dashboard_service/templates ./templates

EXPOSE 8501

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8501"]
