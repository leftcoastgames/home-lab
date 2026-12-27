FROM python:3.13-slim

# zoneinfo needs the tzdata tables for the configured ping timezone
RUN apt-get update \
    && apt-get install -y --no-install-recommends tzdata \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY bot.py curriculum.json prompts.json ./
RUN pip install --no-cache-dir requests

# run as the host user that owns ./data
USER 1000:1000

CMD ["python", "bot.py", "--config", "/data/config.json"]
