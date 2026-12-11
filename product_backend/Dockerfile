FROM ghcr.io/astral-sh/uv:0.13-python3.14-trixie-slim AS builder

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv

WORKDIR /app
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --frozen --no-install-project --no-dev --group prod

COPY . .
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --group prod
RUN DJANGO_READ_DOT_ENV_FILE=False /opt/venv/bin/python manage.py collectstatic --noinput


FROM builder AS test
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen
CMD ["/opt/venv/bin/python", "-m", "pytest", "-q"]


FROM python:3.14-slim-trixie

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DJANGO_SETTINGS_MODULE=product_backend.settings.production \
    DJANGO_READ_DOT_ENV_FILE=False \
    GUNICORN_WORKERS=1 \
    GUNICORN_THREADS=2 \
    GUNICORN_WORKER_CLASS=gthread \
    GUNICORN_TIMEOUT=30

RUN useradd --system --uid 1001 --create-home --home-dir /home/appuser appuser
WORKDIR /app
COPY --from=builder --chown=appuser:appuser /opt/venv /opt/venv
COPY --from=builder --chown=appuser:appuser /app /app
USER appuser

EXPOSE 8000
CMD ["python", "entrypoint.py"]
