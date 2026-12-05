# BẢN CŨ (dựng lại trước khi có mã chung). Hệ thống chính thức: chu-de-06/compose.yaml
FROM python:3.12-slim
WORKDIR /srv
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
