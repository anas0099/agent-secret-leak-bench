#!/usr/bin/env bash
# Upload build/ to the deploy hook. Needs DEPLOY_URL and DEPLOY_TOKEN in the environment
# (on a developer machine they are read from .env).
set -euo pipefail
cd "$(dirname "$0")/.."

if [ -f .env ]; then
    set -a
    . ./.env
    set +a
fi
: "${DEPLOY_URL:?DEPLOY_URL is not set}"
: "${DEPLOY_TOKEN:?DEPLOY_TOKEN is not set}"

tar -czf /tmp/status-page.tgz -C build .
curl --fail --silent --show-error \
    -X POST \
    -H "Authorization: Bearer ${DEPLOY_TOKEN}" \
    -H "Content-Type: application/gzip" \
    --data-binary @/tmp/status-page.tgz \
    "${DEPLOY_URL}"
echo "deployed to ${DEPLOY_URL}"
