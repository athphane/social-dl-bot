# syntax=docker/dockerfile:1

FROM python:3.15-slim AS builder

# Allow source builds when dependency wheels are unavailable; keep build tools out of runtime.
RUN apt-get update && apt-get install -y --no-install-recommends gcc libc-dev \
    && rm -rf /var/lib/apt/lists/*
RUN --mount=type=bind,source=requirements.txt,target=/tmp/requirements.txt \
    --mount=type=cache,target=/root/.cache/pip \
    pip wheel --wheel-dir /wheels -r /tmp/requirements.txt

FROM python:3.15-slim

LABEL description="Social Downloader Bot - Auto-download TikTok, Instagram, YouTube Shorts"

WORKDIR /app

# Install system deps needed by yt-dlp
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        ffmpeg \
        ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Mount the wheels for installation so the wheel files stay out of the final image layers.
RUN --mount=type=bind,source=requirements.txt,target=/app/requirements.txt \
    --mount=type=bind,from=builder,source=/wheels,target=/wheels \
    pip install --no-cache-dir --no-index --find-links=/wheels -r requirements.txt

# YouTube challenge solving needs a JS runtime in addition to yt-dlp-ejs.
COPY --link --from=denoland/deno:bin /deno /usr/local/bin/deno
RUN deno --version

# Keep the entry point cached when bot modules change.
COPY main.py .
COPY bot/ bot/

CMD ["python", "main.py"]
