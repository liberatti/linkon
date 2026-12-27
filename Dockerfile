FROM --platform=${BUILDPLATFORM:-linux/amd64} node:lts AS build_frontend

WORKDIR /app/web

COPY web/package*.json .
RUN npm install --legacy-peer-deps

COPY web /app/web
COPY *.json /app/web/

RUN npm run build

FROM python:3.14-slim AS main

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATA_PATH=/app/data

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl git gcc sudo ca-certificates \
    wireguard-tools nftables iproute2 procps openresolv \
    && mkdir -p /data /etc/wireguard /etc/nftables.d \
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
    && useradd -m -s /bin/bash wguser \
    && echo 'wguser ALL=(ALL) NOPASSWD: /usr/bin/wg, /usr/bin/wg-quick, /usr/sbin/nft, /usr/sbin/ip, /usr/bin/ip, /usr/sbin/sysctl' > /etc/sudoers.d/wguser \
    && chmod 0440 /etc/sudoers.d/wguser \
    && visudo -cf /etc/sudoers.d/wguser \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --from=build_frontend /app/web/dist /app/static
COPY --from=build_frontend /app/web/dist/index.html /app/templates/index.html
COPY --from=build_frontend /app/web/package.json /app/web/package.json

COPY . .

RUN chown -R wguser:wguser /app /data /etc/wireguard /etc/nftables.d /etc/nftables.conf

USER wguser

VOLUME ["/data"]

EXPOSE 5000
EXPOSE 8080
EXPOSE 51820/udp

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:5000/ || exit 1

CMD ["gunicorn", "-c", "api/gunicorn_config.py", "main:app"]