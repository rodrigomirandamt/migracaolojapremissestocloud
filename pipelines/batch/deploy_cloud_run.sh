#!/bin/bash

# Script para deploy do pipeline batch no Cloud Run
# Uso: ./deploy_cloud_run.sh

set -e  # Para execução se houver erro

# ============================================================================
# CONFIGURAÇÃO (Ajuste com seus valores)
# ============================================================================

# Lê variáveis do config_cloud.env (dois níveis acima)
if [ -f ../../config_cloud.env ]; then
    export $(cat ../../config_cloud.env | grep -v '^#' | xargs)
elif [ -f ../config_cloud.env ]; then
    export $(cat ../config_cloud.env | grep -v '^#' | xargs)
else
    echo "⚠️  config_cloud.env não encontrado. Usando variáveis de ambiente."
fi

# Variáveis do GCP
export GCP_PROJECT_ID="${PROJECT_ID}"
export GCP_REGION="us-central1"
export SERVICE_NAME="etl-batch-orders"

# Service Account (ajuste com o nome criado)
export SERVICE_ACCOUNT="etl-batch-runner@${GCP_PROJECT_ID}.iam.gserviceaccount.com"

# ============================================================================
# VALIDAÇÕES
# ============================================================================

echo "🔍 Validando configuração..."

if [ -z "$GCP_PROJECT_ID" ]; then
    echo "❌ Erro: GCP_PROJECT_ID não definido"
    echo "Configure PROJECT_ID no config_cloud.env"
    exit 1
fi

if [ -z "$DB_PASS" ]; then
    echo "❌ Erro: DB_PASS não definido"
    echo "Configure DB_PASS no config_cloud.env"
    exit 1
fi

echo "✅ Projeto: $GCP_PROJECT_ID"
echo "✅ Região: $GCP_REGION"
echo "✅ Service: $SERVICE_NAME"

# ============================================================================
# DEPLOY
# ============================================================================

echo ""
echo "🚀 Iniciando deploy no Cloud Run..."
echo "⏳ Isso pode levar 3-5 minutos..."
echo ""

# Navegar para raiz do projeto
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR/../.."

echo "📂 Diretório de build: $(pwd)"
echo "📦 Verificando Dockerfile em pipelines/batch/..."

if [ ! -f "pipelines/batch/Dockerfile" ]; then
    echo "❌ Erro: Dockerfile não encontrado em pipelines/batch/"
    exit 1
fi

gcloud run deploy $SERVICE_NAME \
  --source . \
  --project=$GCP_PROJECT_ID \
  --region=$GCP_REGION \
  --platform=managed \
  --service-account=$SERVICE_ACCOUNT \
  --set-env-vars="CLOUD_SQL_HOST=${DB_HOST},CLOUD_SQL_DB=${DB_NAME},CLOUD_SQL_USER=${DB_USER},CLOUD_SQL_PASS=${DB_PASS},GCS_BUCKET=${BUCKET_NAME},GCP_PROJECT_ID=${GCP_PROJECT_ID}" \
  --no-allow-unauthenticated \
  --memory=1Gi \
  --cpu=1 \
  --timeout=3600 \
  --max-instances=1 \
  --min-instances=0 \
  --allow-unauthenticated

echo ""
echo "✅ Deploy concluído!"
echo ""
echo "📋 Próximos passos:"
echo "1. Testar manualmente: gcloud run services describe $SERVICE_NAME --region=$GCP_REGION"
echo "2. Configurar Cloud Scheduler para rodar automaticamente"
echo "3. Monitorar logs: gcloud run services logs read $SERVICE_NAME --region=$GCP_REGION"

