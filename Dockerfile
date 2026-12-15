FROM python:3.11-slim

WORKDIR /app

# Instala curl para validacao da API dentro do container
RUN apt-get update && \
    apt-get install -y --no-install-recommends curl && \
    rm -rf /var/lib/apt/lists/*

# Instala dependencias aproveitando o cache de camadas
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia o codigo da aplicacao
COPY app.py .

# Cria usuario sem privilegios de root
RUN useradd -m appuser
USER appuser

EXPOSE 8080

CMD ["python3", "app.py"]
