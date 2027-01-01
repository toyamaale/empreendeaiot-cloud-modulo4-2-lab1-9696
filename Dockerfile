FROM python:3.11-slim

WORKDIR /app

# Instala curl para validacao da API
RUN apt-get update && \
    apt-get install -y --no-install-recommends curl && \
    rm -rf /var/lib/apt/lists/*

# Instala as dependencias
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia os componentes do pipeline IoT
COPY app.py .
COPY simulador_iot.py .
COPY consumidor_iot.py .
COPY persistencia.py .
COPY analise_ia.py .

# Cria usuario sem privilegios de root
RUN useradd -m appuser && \
    mkdir -p /app/data && \
    chown -R appuser:appuser /app/data

ENV PYTHONUNBUFFERED=1
ENV DB_PATH=/app/data/iot_9696.db

USER appuser

EXPOSE 8080

CMD ["python3", "app.py"]
