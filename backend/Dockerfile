# syntax=docker/dockerfile:1
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/home/app/.cache/huggingface \
    UV_HTTP_TIMEOUT=30 \
    UV_HTTP_RETRIES=5 \
    UV_CONCURRENT_DOWNLOADS=4

WORKDIR /app

RUN groupadd --system app && useradd --system --gid app --create-home app

COPY --from=ghcr.io/astral-sh/uv:0.7.2 /uv /usr/local/bin/uv

COPY backend/requirements.txt ./requirements.txt
RUN --mount=type=cache,target=/root/.cache/uv \
    uv pip install --system \
        --index-url https://download.pytorch.org/whl/cpu \
        "torch>=2.3,<3"
RUN --mount=type=cache,target=/root/.cache/uv \
    uv pip install --system -r requirements.txt

COPY backend/app ./app
COPY scripts ./scripts
COPY benchmarks ./benchmarks
COPY evaluation ./evaluation
RUN mkdir -p /home/app/.cache /app/results \
    && chown -R app:app /app /home/app/.cache

USER app
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
