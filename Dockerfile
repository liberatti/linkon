FROM --platform=${BUILDPLATFORM:-linux/amd64} node:lts AS build_frontend

WORKDIR /app/web

COPY web/package*.json .
RUN npm install --legacy-peer-deps

COPY web /app/web
COPY *.json /app/web/

RUN npm run build

FROM --platform=${BUILDPLATFORM:-linux/amd64} golang:1.26-alpine AS build_userspace
ARG TARGETOS=linux
ARG TARGETARCH=amd64

WORKDIR /src/userspace-wg
COPY engine/userspace-wg/go.mod engine/userspace-wg/go.sum* ./
RUN go mod download
COPY engine/userspace-wg/*.go ./
RUN CGO_ENABLED=0 GOOS=${TARGETOS} GOARCH=${TARGETARCH} go build -ldflags="-s -w" -o /out/linkon-wg-userspace .

FROM python:3.14-slim AS main

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATA_PATH=/app/data

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl git gcc ca-certificates \
    wireguard-tools nftables iproute2 procps openresolv \
    && mkdir -p /data /app/data /app/run /etc/wireguard /etc/nftables.d \
    && touch /etc/nftables.conf \
    && ARCH=$(uname -m) \
    && case "$ARCH" in \
        x86_64) WSTUNNEL_ARCH="amd64" ;; \
        aarch64|arm64) WSTUNNEL_ARCH="arm64" ;; \
        *) echo "Unsupported arch: $ARCH" && exit 1 ;; \
    esac \
    && WSTUNNEL_VERSION="10.1.8" \
    && curl -fsSL "https://github.com/erebe/wstunnel/releases/download/v${WSTUNNEL_VERSION}/wstunnel_${WSTUNNEL_VERSION}_linux_${WSTUNNEL_ARCH}.tar.gz" -o /tmp/wstunnel.tar.gz \
    && tar -xzf /tmp/wstunnel.tar.gz -C /usr/local/bin wstunnel \
    && chmod +x /usr/local/bin/wstunnel \
    && rm -f /tmp/wstunnel.tar.gz \
    && groupadd -g 1000 wguser \
    && useradd -m -u 1000 -g 1000 -s /bin/bash wguser \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --from=build_frontend /app/web/dist /app/static
COPY --from=build_frontend /app/web/dist/index.html /app/templates/index.html
COPY --from=build_frontend /app/web/package.json /app/web/package.json
COPY --from=build_userspace /out/linkon-wg-userspace /usr/local/bin/linkon-wg-userspace

COPY . .
COPY docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh

RUN chmod +x /usr/local/bin/docker-entrypoint.sh \
    && chown -R wguser:wguser /app /data /etc/wireguard /etc/nftables.d /etc/nftables.conf \
    && chown root:wguser /app/run

VOLUME ["/data"]

EXPOSE 5000
EXPOSE 8080
EXPOSE 51820/udp

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:5000/ || exit 1

USER 1000:1000

ENTRYPOINT ["/usr/local/bin/docker-entrypoint.sh"]
CMD ["gunicorn", "-c", "api/gunicorn_config.py", "main:app"]