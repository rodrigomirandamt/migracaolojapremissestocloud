# Imagem base oficial Python
FROM python:3.11-slim

# Variáveis de ambiente
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Diretório de trabalho
WORKDIR /app

# Copiar requirements e instalar dependências
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código do projeto
COPY scripts/batch_export_to_bq.py .
COPY config_cloud.env .

# Comando padrão ao rodar o container
CMD ["python", "batch_export_to_bq.py"]

