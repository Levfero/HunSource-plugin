# Only makes files that are the same everywhere, so it does not have to be emulated.
FROM --platform=$BUILDPLATFORM node:24-slim AS web

WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci --no-fund --no-audit
COPY web ./
RUN npm run build


# WireGuard as an ordinary program, for the VPN. Anything but the checked release stops the build.
FROM scratch AS wireproxy-amd64
ADD --checksum=sha256:e88c1d090740373fc606c1bafd81d9a5eadc642cce5667616e20e9d7a444f51c \
    https://github.com/windtf/wireproxy/releases/download/v1.1.3/wireproxy_linux_amd64.tar.gz /wireproxy.tar.gz

FROM scratch AS wireproxy-arm64
ADD --checksum=sha256:370e00bd2167960d1ecd1c3c1439715bbaa94a0a110a2040468670c9af6021b6 \
    https://github.com/windtf/wireproxy/releases/download/v1.1.3/wireproxy_linux_arm64.tar.gz /wireproxy.tar.gz

FROM wireproxy-${TARGETARCH} AS wireproxy


FROM python:3.13-slim-bookworm

COPY --from=ghcr.io/astral-sh/uv:0.13.5 /uv /usr/local/bin/uv

COPY --from=wireproxy /wireproxy.tar.gz /tmp/
RUN tar -xzf /tmp/wireproxy.tar.gz -C /usr/local/bin wireproxy && rm /tmp/wireproxy.tar.gz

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

# The clock of the daily cleanup.
ENV TZ=Europe/Budapest
ENV PATH="/opt/venv/bin:$PATH" PYTHONUNBUFFERED=1 HUNSOURCE_DATA_DIR=/data HUNSOURCE_WEB_DIR=/app/web
EXPOSE 7070 7443 6881/tcp 6881/udp
HEALTHCHECK --interval=30s --start-period=10s --timeout=5s CMD ["python", "-c", "import os, urllib.request as r; r.urlopen(f'http://127.0.0.1:{os.environ.get(\"HUNSOURCE_PORT\", 7070)}/api/health')"]
CMD ["python", "-m", "hunsource", "serve"]
