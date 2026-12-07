FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY requirements-lock.txt .
RUN pip install --no-cache-dir torch==2.10.0 --index-url https://download.pytorch.org/whl/cpu && pip install --no-cache-dir -r requirements-lock.txt
COPY neuroage neuroage
COPY artifacts/demo/mlp artifacts/demo/mlp
ENV MODEL_DIR=/app/artifacts/demo/mlp OMP_NUM_THREADS=1
RUN useradd --create-home appuser
USER appuser
EXPOSE 8000
CMD ["uvicorn", "neuroage.api:app", "--host", "0.0.0.0", "--port", "8000"]
