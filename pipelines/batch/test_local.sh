#!/bin/bash

# Script para testar o pipeline batch localmente
# Uso: ./test_local.sh

set -e

# Cores para output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${YELLOW}🧪 TESTE LOCAL DO PIPELINE BATCH${NC}"
echo ""

# ============================================================================
# CARREGAR CONFIGURAÇÕES
# ============================================================================

if [ ! -f ../../config_cloud.env ]; then
    echo -e "${RED}❌ Erro: config_cloud.env não encontrado${NC}"
    echo "Crie o arquivo na raiz do projeto com as variáveis necessárias"
    exit 1
fi

export $(cat ../../config_cloud.env | grep -v '^#' | xargs)

# ============================================================================
# VALIDAÇÕES
# ============================================================================

echo -e "${YELLOW}🔍 Validando configuração...${NC}"

if [ -z "$DB_HOST" ]; then
    echo -e "${RED}❌ DB_HOST não definido${NC}"
    exit 1
fi

if [ -z "$BUCKET_NAME" ]; then
    echo -e "${RED}❌ BUCKET_NAME não definido${NC}"
    exit 1
fi

if [ ! -f ../../pubsubkey.json ]; then
    echo -e "${RED}❌ pubsubkey.json não encontrado${NC}"
    exit 1
fi

echo -e "${GREEN}✅ Configuração válida${NC}"
echo ""

# ============================================================================
# CONFIGURAR VARIÁVEIS DE AMBIENTE
# ============================================================================

export CLOUD_SQL_HOST=$DB_HOST
export CLOUD_SQL_DB=$DB_NAME
export CLOUD_SQL_USER=$DB_USER
export CLOUD_SQL_PASS=$DB_PASS
export GCS_BUCKET=$BUCKET_NAME
export GCP_PROJECT_ID=$PROJECT_ID
export GOOGLE_APPLICATION_CREDENTIALS=../../pubsubkey.json
export PORT=8080

# ============================================================================
# RODAR SERVIDOR FLASK
# ============================================================================

echo -e "${YELLOW}🚀 Iniciando servidor Flask na porta 8080...${NC}"
echo ""
echo -e "${GREEN}Para testar o pipeline:${NC}"
echo -e "  1. Acesse http://localhost:8080 (healthcheck)"
echo -e "  2. Execute: ${YELLOW}curl -X POST http://localhost:8080${NC}"
echo ""
echo -e "${YELLOW}Pressione Ctrl+C para parar${NC}"
echo ""

cd ../..
python3 pipelines/batch/batch_export_to_bq.py


