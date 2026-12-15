FROM python:3.12-slim-bookworm

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    SMARTPREP_ENV=production FLASK_DEBUG=0 SMARTPREP_LOG_FOLDER="" \
    SMARTPREP_UPLOAD_FOLDER=/tmp/smartprep-uploads \
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_THREAD_LIMIT=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates fonts-liberation libreoffice-writer \
        tesseract-ocr tesseract-ocr-eng \
    && tesseract --list-langs | grep -qx eng \
    && soffice --version \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --shell /usr/sbin/nologin smartprep

WORKDIR /app
COPY backend/requirements-production.txt backend/requirements-ai.txt /app/backend/
RUN pip install --no-cache-dir --only-binary=:all: -r backend/requirements-production.txt \
    -r backend/requirements-ai.txt "gunicorn==27.0.1" \
    && pip check

COPY backend/config.py backend/render_app.py /app/backend/
COPY backend/app /app/backend/app
COPY frontend/templates /app/frontend/templates
COPY frontend/static /app/frontend/static
COPY scripts/start_render.sh /app/scripts/start_render.sh

USER smartprep
EXPOSE 10000
CMD ["sh", "/app/scripts/start_render.sh"]
