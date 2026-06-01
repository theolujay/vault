ARG GOSU_VERSION=1.17

# ==========================================================================
# Builder: Compile dependencies in isolated env
# ==========================================================================
FROM ghcr.io/astral-sh/uv:python3.14-bookworm-slim AS builder

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0

ARG INSTALL_DEV=false
ARG INSTALL_TEST=false
ARG INSTALL_DOCS=false

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        gcc \
        python3-dev \
        libffi-dev \
        libpq-dev \
        build-essential \
        curl \
        pkg-config \
        libssl-dev && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/* /tmp/* /var/tmp/*

WORKDIR /app

RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-install-project \
    $(if [ "$INSTALL_DOCS" = "true" ]; then echo "--group docs"; fi) \
    $(if [ "$INSTALL_TEST" = "true" ]; then echo "--group test"; fi) \
    $(if [ "$INSTALL_DEV" = "true" ]; then echo "--group dev"; fi)

# ==========================================================================
# Base: Common runtime
# ==========================================================================
FROM python:3.14-slim-bookworm AS base

# Install runtime dependencies (rarely changes - good caching)
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        libpq5 \
        postgresql-client \
        curl \
        ca-certificates && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# Install gosu in separate layer
ARG GOSU_VERSION=1.17
RUN apt-get update && \
    apt-get install -y --no-install-recommends gnupg && \
    export GNUPGHOME="$(mktemp -d)" && \
    gpg --batch --keyserver hkps://keys.openpgp.org --recv-keys B42F6819007F00F88E364FD4036A9C25BF357DD4 && \
    dpkgArch="$(dpkg --print-architecture | awk -F- '{ print $NF }')" && \
    curl -fsSL -o /usr/local/bin/gosu "https://github.com/tianon/gosu/releases/download/${GOSU_VERSION}/gosu-${dpkgArch}" && \
    curl -fsSL -o /usr/local/bin/gosu.asc "https://github.com/tianon/gosu/releases/download/${GOSU_VERSION}/gosu-${dpkgArch}.asc" && \
    gpg --batch --verify /usr/local/bin/gosu.asc /usr/local/bin/gosu && \
    chmod +x /usr/local/bin/gosu && \
    gosu --version && \
    rm -rf "${GNUPGHOME}" /usr/local/bin/gosu.asc && \
    apt-get purge -y gnupg && \
    apt-get autoremove -y && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# Create app user
RUN groupadd --system --gid 999 vault \
 && useradd --system --gid 999 --uid 999 --create-home vault

# Create data directories once (avoids repeating in every child stage)
RUN mkdir -p /app/media /app/staticfiles && \
    chown -R vault:vault /app/media /app/staticfiles

# Copy venv from builder
COPY --from=builder --chown=vault:vault /app/.venv /app/.venv

ENV PATH="/app/.venv/bin:$PATH"

USER vault
WORKDIR /app

# ==========================================================================
# Dev
# ==========================================================================
FROM base AS dev

ENV DJANGO_SETTINGS_MODULE=vault.settings.dev \
    PYTHONDEVMODE=1 \
    PYTHONOPTIMIZE=0

COPY --chown=vault:vault . .

# ==========================================================================
# Test
# ==========================================================================
FROM base AS test

ENV DJANGO_SETTINGS_MODULE=vault.settings.base

COPY --chown=vault:vault . .

# ==========================================================================
# Production
# ==========================================================================
FROM base AS production

ENV DJANGO_SETTINGS_MODULE=vault.settings.prod \
    PYTHONDEVMODE=0 \
    PYTHONOPTIMIZE=2 \
    BUILD=true

COPY --chown=vault:vault . .

RUN SECRET_KEY=dummy python manage.py collectstatic --noinput --clear --skip-checks
