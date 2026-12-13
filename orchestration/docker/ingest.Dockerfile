FROM python:3.11-slim

# Image d'ingestion Kestra : évite un pip install à chaque exécution du DAG.
RUN pip install --no-cache-dir --retries 10 --timeout 120 pandas pyarrow

WORKDIR /work
