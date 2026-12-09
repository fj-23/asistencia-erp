# Herramientas para generar el informe: python-docx (formato) y LibreOffice + UNO (índice y PDF)
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
      libreoffice-writer-nogui python3-uno fonts-liberation fonts-crosextra-carlito \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir python-docx==1.1.2
WORKDIR /w
