FROM python:3.12-slim
WORKDIR /app
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app ./app
COPY dashboard ./dashboard
ENV NANZIOW_DATABASE=/data/nanziow.sqlite3
ENV NANZIOW_PACKAGE_DIR=/data/packages
ENV NANZIOW_DASHBOARD_DIR=/app/dashboard
RUN mkdir -p /data/packages
VOLUME ["/data"]
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3).read()"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
