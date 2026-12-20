FROM ghcr.io/astral-sh/uv:0.13.12@sha256:9a080616fc96583cc7014041433121eec66b0e00d255a25b4d9ba81397716fbb AS uv
FROM docker.io/library/python:3.12.16-slim-trixie@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS base
# Keep both stages on the same exact, authenticated Debian security replacements.
RUN apt-get update \
    && apt-get install --yes --no-install-recommends --only-upgrade \
        libc6=2.41-12+deb13u6 \
        libc-bin=2.41-12+deb13u6 \
        libssl3t64=3.5.10-1~deb13u1 \
        openssl=3.5.10-1~deb13u1 \
        openssl-provider-legacy=3.5.10-1~deb13u1 \
        libzstd1=1.5.7+dfsg-1+deb13u1 \
        login.defs=1:4.17.5-0+deb13u1 \
        passwd=1:4.17.5-0+deb13u1 \
    && apt-get install --yes --no-install-recommends libpq5=17.12-0+deb13u1 \
    && rm -rf /var/lib/apt/lists/*

FROM base AS builder
# libc6-dev requires the exact companion version; pin it alongside the frozen base.
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_PROJECT_ENVIRONMENT=/opt/venv UV_LINK_MODE=copy UV_COMPILE_BYTECODE=0
RUN apt-get update \
    && apt-get install --yes --no-install-recommends \
        gcc=4:14.2.0-1 libc6-dev=2.41-12+deb13u6 \
        libc-dev-bin=2.41-12+deb13u6 libpq-dev=17.12-0+deb13u1 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY pyproject.toml uv.lock ./
COPY apps/api ./apps/api
COPY packages/financial-domain ./packages/financial-domain
RUN uv sync --frozen --no-default-groups --group runtime --no-editable --package fincopilot-api \
    && /opt/venv/bin/python -c "import importlib.util, psycopg; assert psycopg.pq.__impl__ == 'c'; assert importlib.util.find_spec('psycopg_binary') is None"

FROM base AS runtime
ENV PATH=/opt/venv/bin:$PATH PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PSYCOPG_IMPL=c
RUN groupadd --gid 10001 fincopilot && useradd --uid 10001 --gid 10001 --no-create-home fincopilot
COPY --from=builder /opt/venv /opt/venv
USER 10001:10001
WORKDIR /app
EXPOSE 8000
CMD ["fincopilot-api", "serve"]

FROM builder AS test-builder
RUN uv sync --frozen --no-default-groups --group runtime --group checks --no-editable --all-packages \
    && /opt/venv/bin/python -c "import importlib.util, psycopg; assert psycopg.pq.__impl__ == 'c'; assert importlib.util.find_spec('psycopg_binary') is None"

FROM runtime AS test
COPY --from=test-builder /opt/venv /opt/venv
COPY tests/backend /app/tests/backend
COPY tests/evaluation /app/tests/evaluation
COPY scripts/owned-google.py scripts/owned-facebook.py scripts/owned-apple.py scripts/identity-social-server.py scripts/identity-broker-fixture.py /app/scripts/
COPY infrastructure/compose/Caddyfile /app/infrastructure/compose/Caddyfile
COPY scripts/telemetry-view.py /app/scripts/telemetry-view.py
COPY scripts/ci-pytest-evidence.py /app/scripts/ci-pytest-evidence.py
COPY scripts/quiltt-hosted-import.py scripts/quiltt-hosted-import-carrier.py /app/scripts/
COPY pyproject.toml /app/pyproject.toml
CMD ["python", "-m", "pytest", "-q", "tests/backend"]
