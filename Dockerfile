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
    DATA_PATH=/app/data

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl git gcc libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --from=build_frontend /app/web/dist /app/static
COPY --from=build_frontend /app/web/dist/index.html /app/templates/index.html
COPY --from=build_frontend /app/web/package.json /app/web/package.json

COPY . .

VOLUME ["/data"]

EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:5000/ || exit 1

CMD ["gunicorn", "-c", "api/gunicorn_config.py", "main:app"]