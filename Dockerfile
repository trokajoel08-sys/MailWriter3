# syntax=docker/dockerfile:1

# ---- 1. Asset Tabler, Alpine.js e font scaricati da npm e serviti in locale, niente CDN ----
FROM node:22-alpine AS assets
WORKDIR /build
COPY docker/vendor-assets.sh ./
RUN npm install --no-audit --no-fund --omit=dev @tabler/core@1.8.4 @tabler/icons-webfont@3.59.0 @fontsource-variable/inter@5.3.2 @alpinejs/csp@3.17.6 \
 && sh vendor-assets.sh node_modules /vendor

# ---- 2. Dipendenze Python compilate in un virtualenv ----
FROM python:3.13-slim AS deps
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
RUN python -m venv /venv
WORKDIR /src
COPY pyproject.toml ./
RUN mkdir app && touch app/__init__.py \
 && /venv/bin/pip install . \
 && /venv/bin/pip uninstall -y mailwriter3

# ---- 3. Immagine finale ----
FROM python:3.13-slim
LABEL org.opencontainers.image.title="MailWriter3" \
      org.opencontainers.image.description="Email dei servizi e strumenti tecnici Opiquad"
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/venv/bin:$PATH" \
    TZ=Europe/Rome \
    PORT=8000 \
    WEB_CONCURRENCY=2
RUN groupadd --system --gid 1000 app && useradd --system --uid 1000 --gid app --home /app app
WORKDIR /app
COPY --from=deps /venv /venv
COPY alembic.ini ./
COPY alembic ./alembic
COPY app ./app
COPY --from=assets /vendor ./app/static/vendor
COPY docker/entrypoint.sh /entrypoint.sh
RUN chmod 0755 /entrypoint.sh && python -m compileall -q app
USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
  CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\", \"8000\")}/healthz', timeout=4)"
ENTRYPOINT ["/entrypoint.sh"]
CMD ["web"]
