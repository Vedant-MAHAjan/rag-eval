FROM python:3.11-slim
WORKDIR /app
# CPU-only torch keeps the image ~1 GB smaller than the default CUDA wheel.
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
COPY requirements-serve.txt .
RUN pip install --no-cache-dir -r requirements-serve.txt sentence-transformers
COPY rag rag
COPY serve serve
COPY data/__init__.py data/fetch.py data/
ENV RAG_CACHE_DIR=/cache HF_HOME=/cache/hf PYTHONUNBUFFERED=1
RUN useradd -m app && mkdir -p /cache /app/data/raw && chown -R app /cache /app/data
USER app
EXPOSE 8010
CMD ["uvicorn", "serve.app:app", "--host", "0.0.0.0", "--port", "8010"]
