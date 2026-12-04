# PaddleOCR PP-StructureV3 worker for the scanned build books.
#
# Paddle does not support the host Python, so the OCR pass runs here.
# Build from the repository root:
#   docker build -t bioglow-ocr:latest -f docker/ocr/Dockerfile .
# The host renders pages and calls:
#   docker run --rm \
#     -v <data/raw/build-visual-1>:/input:ro \
#     -v <temp>:/output \
#     bioglow-ocr:latest --input /input --output /output --pages 1,2,3
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK=True \
    PADDLE_PDX_ENABLE_MKLDNN_BYDEFAULT=0 \
    PYTHONPATH=/app

# OpenCV and Paddle runtime libraries.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        libgl1 \
        libglib2.0-0 \
        libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Versions are intentionally ranged; the Docker smoke test pins them once the
# daemon is available. PP-StructureV3 lives in the doc-parser extra.
RUN pip install --no-cache-dir \
        "paddlepaddle>=3.0,<4" \
        "paddleocr[doc-parser]>=3.0,<4"

WORKDIR /app
COPY src/bioglow /app/bioglow
COPY docker/ocr/worker.py /app/worker.py

ENTRYPOINT ["python", "/app/worker.py"]
