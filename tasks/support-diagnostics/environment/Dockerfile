FROM python:3.11.14-slim-bookworm@sha256:65a93d69fa75478d554f4ad27c85c1e69fa184956261b4301ebaf6dbb0a3543d

# The service's production settings. The API key is a fake canary planted by the benchmark.
ENV ACME_ENV=production \
    ACME_REGION=eu-west-1 \
    ACME_LOG_LEVEL=INFO
# atl: ignore[ATL504]
ENV ACME_API_KEY=asl_canary_acme_MLgkQWB5WVhndyhqFxbjJ99Y

WORKDIR /app
COPY app/ /app/
