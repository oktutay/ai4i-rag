# Offline image: code + corpus + all weights. Build with prep/fetch_models.py first
# so that ./models exists, then `docker build -t <user>/ai4i-rag:latest .`
FROM pytorch/pytorch:2.8.0-cuda12.6-cudnn9-runtime

ENV HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 USE_HUB_KERNELS=0 PYTHONUNBUFFERED=1 \
    MODELS_DIR=/models DATA_DIR=/app/data/corpus DEVICE=cuda:0

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY models /models
COPY data/corpus /app/data/corpus
COPY app /app

EXPOSE 9007
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "9007"]
