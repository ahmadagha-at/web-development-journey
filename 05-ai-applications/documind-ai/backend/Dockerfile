FROM python:3.12-slim AS dependencies
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 ANONYMIZED_TELEMETRY=False HF_HUB_DISABLE_TELEMETRY=1
WORKDIR /srv
COPY requirements.txt .
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --index-url https://download.pytorch.org/whl/cpu torch==2.10.0+cpu && \
    pip install -r requirements.txt && pip check

FROM dependencies AS test
RUN pip install --no-cache-dir pytest==9.2.0
COPY . .
CMD ["python", "-m", "pytest", "-q"]

FROM dependencies AS runtime
ENV HF_HOME=/opt/models DATA_DIR=/data
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2', revision='e8f8c211226b894fcb81acc59f3b34ba3efd5f42', device='cpu')"
ENV HF_HUB_OFFLINE=1

FROM runtime AS semantic-test
RUN pip install --no-cache-dir pytest==9.2.0
COPY . .
ENV RUN_SEMANTIC_TESTS=1
CMD ["python", "-m", "pytest", "-q"]

FROM runtime AS server
RUN useradd --create-home app && install -d -o app -g app /data
COPY app ./app
USER app
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
