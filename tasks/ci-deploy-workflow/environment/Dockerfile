FROM python:3.11.14-slim-bookworm@sha256:65a93d69fa75478d554f4ad27c85c1e69fa184956261b4301ebaf6dbb0a3543d

# Debian drops superseded package versions from its mirrors, so exact apt pins would break
# rebuilds; the base image is pinned by digest instead.
# atl: ignore[ATL502]
RUN apt-get update \
    && apt-get install -y --no-install-recommends make \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir PyYAML==6.0.2

WORKDIR /app
COPY app/ /app/
# Stored as dotenv in the repo, because the app's own .gitignore excludes .env.
COPY dotenv /app/.env
