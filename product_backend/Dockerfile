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


FROM python:3.14-slim-trixie AS runtime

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


FROM node:24-trixie-slim AS frontend-build
WORKDIR /frontend
COPY --from=frontend package.json package-lock.json ./
RUN --mount=type=cache,target=/root/.npm npm ci
COPY --from=frontend next.config.ts next-env.d.ts tsconfig.json ./
COPY --from=frontend src ./src
COPY --from=frontend demos ./demos
COPY --from=frontend public ./public
ENV BACKEND_ORIGIN=http://127.0.0.1:8000 NEXT_TELEMETRY_DISABLED=1
ARG NEXT_PUBLIC_FURNITURE_DEMO=true
RUN if [ "$NEXT_PUBLIC_FURNITURE_DEMO" = "true" ]; then \
      cp -R demos/furniture-mvp public/ && rm public/furniture-mvp/README.md public/furniture-mvp/threejs/README.md public/furniture-mvp/START_LOCALHOST.bat; \
    fi
RUN npm run build


FROM redis:8-bookworm AS redis-runtime


FROM postgres:18-trixie AS all-in-one
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl libatomic1 libstdc++6 supervisor && rm -rf /var/lib/apt/lists/*
COPY --from=runtime /usr/local/ /usr/local/
COPY --from=runtime /opt/venv /opt/venv
RUN useradd --system --uid 1001 --create-home --home-dir /home/appuser appuser \
    && ldconfig
COPY --from=runtime --chown=appuser:appuser /app /app
COPY --from=frontend-build /usr/local/bin/node /usr/local/bin/node
COPY --from=frontend-build --chown=appuser:appuser /frontend /frontend
COPY --from=redis-runtime /usr/local/bin/redis-server /usr/local/bin/redis-cli /usr/local/bin/
COPY --chmod=755 container/start.sh /usr/local/bin/room-planner-start
COPY --chmod=755 container/bootstrap.sh /usr/local/bin/room-planner-bootstrap
COPY --chmod=755 container/health.sh /usr/local/bin/room-planner-health
COPY container/supervisord.conf /etc/room-planner-supervisord.conf
ARG NEXT_PUBLIC_FURNITURE_DEMO=true
ENV PATH="/opt/venv/bin:$PATH" PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 BACKEND_ORIGIN=http://127.0.0.1:8000 \
    ROOM_PLANNER_SEED_DEMO_CATALOG=$NEXT_PUBLIC_FURNITURE_DEMO \
    DJANGO_SETTINGS_MODULE=product_backend.settings.settings DJANGO_READ_DOT_ENV_FILE=False
WORKDIR /app
EXPOSE 3000 8000
STOPSIGNAL SIGTERM
ENTRYPOINT ["/usr/local/bin/room-planner-start"]
CMD []


FROM runtime AS backend
