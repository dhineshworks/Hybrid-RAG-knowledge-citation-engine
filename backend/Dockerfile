FROM python:3.12-slim

WORKDIR /app

# System deps for pypdf/psycopg wheels (minimal)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq5 curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY .env.example .env

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
