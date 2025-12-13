# Imagem base oficial Python
FROM python:3.11-slim

# Variáveis de ambiente
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV PORT=8080

# Diretório de trabalho
WORKDIR /app

# Copiar requirements e instalar dependências
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código do pipeline batch
COPY pipelines/batch/batch_export_to_bq.py .

# Expor porta do Flask
EXPOSE 8080

# Comando padrão: rodar Flask server
CMD ["python", "batch_export_to_bq.py"]

