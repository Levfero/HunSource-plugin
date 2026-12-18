FROM node:24-slim AS web

WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci --no-fund --no-audit
COPY web ./
RUN npm run build


FROM python:3.13-slim-bookworm

COPY --from=ghcr.io/astral-sh/uv:0.13.5 /uv /usr/local/bin/uv

WORKDIR /app
ENV UV_PROJECT_ENVIRONMENT=/opt/venv UV_PYTHON_DOWNLOADS=never UV_LINK_MODE=copy
COPY server/pyproject.toml server/uv.lock ./
RUN uv sync --frozen --no-dev --no-cache

COPY server/hunsource ./hunsource
COPY --from=web /web/dist ./web
COPY LICENSE ./

# A named volume inherits the owner of the empty folder.
RUN useradd --uid 1000 hunsource && install -d -o hunsource /data
USER hunsource
VOLUME /data

ENV PATH="/opt/venv/bin:$PATH" PYTHONUNBUFFERED=1 HUNSOURCE_DATA_DIR=/data HUNSOURCE_WEB_DIR=/app/web
EXPOSE 7070 6881/tcp 6881/udp
HEALTHCHECK --interval=30s --start-period=10s --timeout=5s CMD ["python", "-c", "import os, urllib.request as r; r.urlopen(f'http://127.0.0.1:{os.environ.get(\"HUNSOURCE_PORT\", 7070)}/api/health')"]
CMD ["python", "-m", "hunsource", "serve"]
