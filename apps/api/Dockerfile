FROM ghcr.io/astral-sh/uv:0.13.12@sha256:9a080616fc96583cc7014041433121eec66b0e00d255a25b4d9ba81397716fbb AS uv
FROM docker.io/library/python:3.12.16-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64 AS builder
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_PROJECT_ENVIRONMENT=/opt/venv UV_LINK_MODE=copy UV_COMPILE_BYTECODE=0
WORKDIR /app
COPY pyproject.toml uv.lock ./
COPY apps/api ./apps/api
COPY packages/financial-domain ./packages/financial-domain
RUN uv sync --frozen --no-dev --no-editable --package fincopilot-api

FROM docker.io/library/python:3.12.16-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64 AS runtime
ENV PATH=/opt/venv/bin:$PATH PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN groupadd --gid 10001 fincopilot && useradd --uid 10001 --gid 10001 --no-create-home fincopilot
COPY --from=builder /opt/venv /opt/venv
USER 10001:10001
WORKDIR /app
EXPOSE 8000
CMD ["fincopilot-api", "serve"]

FROM builder AS test-builder
RUN uv sync --frozen --no-editable --all-packages

FROM runtime AS test
COPY --from=test-builder /opt/venv /opt/venv
COPY tests/backend /app/tests/backend
COPY tests/evaluation /app/tests/evaluation
COPY scripts/telemetry-view.py /app/scripts/telemetry-view.py
COPY scripts/ci-pytest-evidence.py /app/scripts/ci-pytest-evidence.py
COPY pyproject.toml /app/pyproject.toml
CMD ["python", "-m", "pytest", "-q", "tests/backend"]
