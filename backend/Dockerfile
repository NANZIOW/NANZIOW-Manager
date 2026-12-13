FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app ./app
COPY dashboard ./dashboard
ENV NANZIOW_DATABASE=/data/nanziow.sqlite3 \
    NANZIOW_PACKAGE_DIR=/data/packages \
    NANZIOW_SCREENSHOT_DIR=/data/screenshots \
    NANZIOW_DASHBOARD_DIR=/app/dashboard
# Run as an unprivileged user; /data is the only writable location.
RUN useradd --system --uid 10001 --home /app nanziow \
    && mkdir -p /data/packages /data/screenshots && chown -R nanziow:nanziow /data
USER nanziow
VOLUME ["/data"]
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3).read()"
# One worker: SQLite is the datastore. --proxy-headers makes logs show the real client IP behind Caddy.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--proxy-headers", "--forwarded-allow-ips", "*"]
