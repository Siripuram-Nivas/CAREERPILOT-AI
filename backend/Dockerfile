# CareerPilot AI backend — production image (Python 3.12: stable wheels for
# pandas/chromadb/onnxruntime; 3.15 has no onnxruntime wheel — see REPRODUCIBLE_SETUP.md)
FROM python:3.12-slim AS runtime

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    CHROMA_PERSIST_DIRECTORY=/data/chroma

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY data ./data
COPY scripts ./scripts

# Non-root user; /data/chroma is the persistent volume mount (see compose).
RUN groupadd -r app && useradd -r -g app app && mkdir -p /data/chroma && chown -R app:app /app /data
USER app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health/live', timeout=4)"

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
