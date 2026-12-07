# Un solo servicio: la API de Python sirve también la web compilada.
FROM node:24-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 MACAMI_WEB_DIR=/app/web
COPY backend/requirements-server.txt ./
RUN pip install --no-cache-dir -r requirements-server.txt
COPY backend/src ./src
COPY --from=web /web/dist ./web
RUN useradd --create-home macami && mkdir /app/data && chown macami /app/data
USER macami
CMD ["sh", "-c", "uvicorn src.interface_adapters.http.server:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
