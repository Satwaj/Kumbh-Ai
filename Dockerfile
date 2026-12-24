# One small server for the website and the API. Used by Render, and works on any Docker host.

FROM node:22-slim AS website
WORKDIR /site
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
# One thread each: free hosts have a fraction of one processor, and more threads only get in the way.
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1 PIP_DEFAULT_TIMEOUT=120 PIP_RETRIES=10 \
    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MALLOC_ARENA_MAX=2
WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install -r requirements.txt
COPY backend/ ./
RUN python -m scripts.fetch_models && python -m compileall -q app
COPY --from=website /site/dist /app/frontend/dist

RUN useradd --create-home --uid 1000 app
USER app
EXPOSE 8000
# One worker on purpose: the live crowd is kept in memory.
CMD ["sh", "-c", "exec uvicorn app.main:create_app --factory --host 0.0.0.0 --port ${PORT:-8000}"]
