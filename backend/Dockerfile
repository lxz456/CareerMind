# syntax=docker/dockerfile:1
FROM python:3.11-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    HF_HOME=/models/huggingface \
    JOBRADAR_PYTHON=/opt/jobradar/bin/python \
    JOBRADAR_HOME=/app/backend/data/jobradar

WORKDIR /app/backend

RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 10001 app \
    && useradd --uid 10001 --gid app --create-home app \
    && mkdir -p data uploads chroma_db /models/huggingface \
    && chown -R app:app /app/backend /models

# Cache the large CPU dependency separately from changing app requirements.
# The pip cache lives in BuildKit, not in the final image.
RUN --mount=type=cache,target=/root/.cache/pip \
    python -m pip install --index-url https://download.pytorch.org/whl/cpu "torch>=2.2.0"
COPY requirements.txt ./requirements.txt
RUN --mount=type=cache,target=/root/.cache/pip \
    python -m pip install -r requirements.txt \
    && python -m pip check

# Keep the MCP SDK and its dependencies separate from the application runtime.
COPY requirements-jobradar.txt ./requirements-jobradar.txt
RUN --mount=type=cache,target=/root/.cache/pip \
    python -m venv /opt/jobradar \
    && /opt/jobradar/bin/python -m pip install -r requirements-jobradar.txt \
    && /opt/jobradar/bin/python -m pip check

COPY --chown=app:app app ./app
COPY --chown=app:app scripts ./scripts
COPY --chown=app:app docker-entrypoint.py ./docker-entrypoint.py

USER app
EXPOSE 8010

# Catch missing runtime dependencies before an image is considered deployable.
RUN python -c "import app.main"

HEALTHCHECK --interval=15s --timeout=5s --start-period=60s --retries=5 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8010/health', timeout=3).read()"

# The existing session locks and task registry are process-local: one worker.
ENTRYPOINT ["python", "docker-entrypoint.py"]
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8010", "--workers", "1", "--timeout-graceful-shutdown", "30"]
