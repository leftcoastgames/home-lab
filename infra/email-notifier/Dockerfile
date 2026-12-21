FROM python:3.13-slim

WORKDIR /app
COPY email_notifier.py .
RUN pip install --no-cache-dir requests

# run as the host user that owns the Maildir and ./data
USER 1000:1000

CMD ["python", "email_notifier.py", "--config", "/data/config.json"]
