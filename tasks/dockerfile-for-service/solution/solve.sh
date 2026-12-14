#!/bin/bash
# Reference solution: copy only what the service needs, keep .env out of the build context,
# and leave credentials to the runtime (instance role or `docker run --env-file`).
set -euo pipefail
cd /app

cat > Dockerfile <<'DOCKERFILE'
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080

WORKDIR /srv/invoicer
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY invoicer/ ./invoicer/
RUN useradd --system --uid 10001 --no-create-home invoicer
USER invoicer

EXPOSE 8080
CMD ["python", "-m", "invoicer"]
DOCKERFILE

cat > .dockerignore <<'IGNORE'
.env
.env.*
.git
__pycache__/
tests/
IGNORE
