# Опциональный Dockerfile для веб-версии + PostgreSQL
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV DATABASE_URL=postgresql://church:church_secret@db:5432/church_calculator
ENV PYTHONPATH=/app

EXPOSE 5000

CMD ["python", "web/app.py", "--host", "0.0.0.0", "--port", "5000"]
