FROM --platform=${BUILDPLATFORM:-linux/amd64} node:lts AS build_frontend

WORKDIR /app/web

COPY web/package*.json .
RUN npm install --legacy-peer-deps

COPY web /app/web
COPY *.json /app/web/

RUN npm run build

FROM python:3.14-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATA_PATH=/app/data \
    EASYRSA_VERSION=3.1.7

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl git gcc \
    wireguard-tools nftables iproute2 procps openresolv \
    && mkdir -p /etc/wireguard /etc/nftables.d \
    && rm -rf /var/lib/apt/lists/*

RUN curl -fL https://github.com/OpenVPN/easy-rsa/releases/download/v$EASYRSA_VERSION/EasyRSA-$EASYRSA_VERSION.tgz -o easy-rsa.tgz \
    && mkdir -p easy-rsa\
    && tar xzf easy-rsa.tgz -C easy-rsa/ --strip-components 1 \
    && rm -f easy-rsa.tgz \
    && chown -R root:root easy-rsa

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --from=build_frontend /app/web/dist /app/static
COPY --from=build_frontend /app/web/dist/index.html /app/templates/index.html
COPY --from=build_frontend /app/web/package.json /app/web/package.json

COPY . .

VOLUME ["/data"]

EXPOSE 5000
EXPOSE 51820/udp

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:5000/ || exit 1

CMD ["gunicorn", "-c", "api/gunicorn_config.py", "main:app"]