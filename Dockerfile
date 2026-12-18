FROM python:3.15-slim-bookworm

COPY --from=ghcr.io/astral-sh/uv:0.13.5 /uv /usr/local/bin/uv

WORKDIR /app
ENV UV_PROJECT_ENVIRONMENT=/opt/venv UV_PYTHON_DOWNLOADS=never UV_LINK_MODE=copy
COPY server/pyproject.toml server/uv.lock ./
RUN uv sync --frozen --no-dev --no-cache

COPY server/stremhu ./stremhu
COPY LICENSE ./

# A névvel ellátott kötet az üres mappa tulajdonosát örökli.
RUN useradd --uid 1000 stremhu && install -d -o stremhu /data
USER stremhu
VOLUME /data

ENV PATH="/opt/venv/bin:$PATH" PYTHONUNBUFFERED=1 STREMHU_DATA_DIR=/data
EXPOSE 7070 6881/tcp 6881/udp
HEALTHCHECK --interval=30s --start-period=10s --timeout=5s CMD ["python", "-c", "import os, urllib.request as r; r.urlopen(f'http://127.0.0.1:{os.environ.get(\"STREMHU_PORT\", 7070)}/api/health')"]
CMD ["python", "-m", "stremhu", "serve"]
