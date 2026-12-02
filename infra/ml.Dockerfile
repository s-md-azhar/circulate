# syntax=docker/dockerfile:1
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    OMP_NUM_THREADS=1 \
    OPENBLAS_NUM_THREADS=1

WORKDIR /app

COPY ml/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY ml/app ./app
COPY ml/artifacts/price_model.joblib ./artifacts/price_model.joblib
COPY ml/artifacts/model-info.json ./artifacts/model-info.json

ENV ML_PORT=8000 \
    MODEL_ARTIFACT_PATH=/app/artifacts/price_model.joblib \
    MODEL_INFO_PATH=/app/artifacts/model-info.json

EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health', timeout=2)" || exit 1

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
