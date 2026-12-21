# Сборка Docker-образа backend-сервиса (FastAPI) под непривилегированным пользователем `catalog`.
# Подготавливает тома `/data/videos` и `/data/private` и запускает стек через `start.py`.
FROM python:3.13-slim AS builder
WORKDIR /build
COPY requirements.txt .
RUN pip wheel --wheel-dir=/wheels -r requirements.txt

FROM python:3.13-slim
WORKDIR /app
COPY --from=builder /wheels /wheels
COPY requirements.txt .
RUN pip install --no-cache-dir --no-index --find-links=/wheels -r requirements.txt && rm -r /wheels
ARG VIDEO_DIR=/data/videos
RUN useradd --create-home --uid 10001 catalog \
    && mkdir -p "$VIDEO_DIR" /data/private \
    && chown catalog:catalog "$VIDEO_DIR" /data/private
COPY . .
USER catalog
ENTRYPOINT ["python", "start.py"]
CMD ["serve"]
