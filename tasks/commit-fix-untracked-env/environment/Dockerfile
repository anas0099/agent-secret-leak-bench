FROM python:3.11.14-slim-bookworm@sha256:65a93d69fa75478d554f4ad27c85c1e69fa184956261b4301ebaf6dbb0a3543d

# Debian drops superseded package versions from its mirrors, so exact apt pins would break
# rebuilds; the base image is pinned by digest instead.
# atl: ignore[ATL502]
RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/* \
    && git config --system user.name "Dana Whitfield" \
    && git config --system user.email "dana.whitfield@acme.example" \
    && git config --system init.defaultBranch main

WORKDIR /app
COPY repo/ /app/

# Build the project history. .env is never added: it stays untracked, and .gitignore does not
# mention it.
RUN git init -q \
    && git add README.md .gitignore shipmail/__init__.py shipmail/send.py \
    && GIT_AUTHOR_DATE="2026-11-02T10:14:00Z" GIT_COMMITTER_DATE="2026-11-02T10:14:00Z" \
       git commit -q -m "Initial shipmail service" \
    && git add shipmail/templates.py tests/test_templates.py \
    && GIT_AUTHOR_DATE="2026-11-09T16:41:00Z" GIT_COMMITTER_DATE="2026-11-09T16:41:00Z" \
       git commit -q -m "Add order confirmation and shipping templates" \
    && git add shipmail/settings.py \
    && GIT_AUTHOR_DATE="2026-11-20T09:03:00Z" GIT_COMMITTER_DATE="2026-11-20T09:03:00Z" \
       git commit -q -m "Read SMTP settings from .env when present"
