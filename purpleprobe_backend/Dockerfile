# PurpleProbe API - production image. Multi-stage keeps the final image slim.
FROM python:3.12-slim AS base

WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends gcc libpq-dev curl && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY alembic ./alembic
COPY alembic.ini .

EXPOSE 8787

# Run migrations then start the API. In Compose, the postgres/redis dependencies are health-checked
# first (see docker-compose.yml) so this doesn't race an unready database.
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8787"]
