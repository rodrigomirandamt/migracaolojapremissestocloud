#!/bin/bash

# Cores para output
GREEN='\033[0;32m'
NC='\033[0m' # No Color

echo -e "${GREEN}--- Iniciando Configuração da Infraestrutura Cloud ---${NC}"

# 1. Configurações Iniciais
# Tenta pegar o projeto atual configurado no gcloud
PROJECT_ID=$(gcloud config get-value project)
REGION="us-central1" # Região padrão boa para laboratórios
BUCKET_NAME="loja-lake-${PROJECT_ID}" # O nome do bucket deve ser globalmente único
TOPIC_NAME="loja-eventos"
SUBSCRIPTION_NAME="loja-eventos-raw-sub"

echo "Projeto: $PROJECT_ID"
echo "Região: $REGION"
echo "Bucket: $BUCKET_NAME"

# 2. Criar Cloud Storage Bucket (Data Lake)
echo -e "\n${GREEN}1. Criando Bucket no Cloud Storage...${NC}"
if gsutil ls -b gs://$BUCKET_NAME > /dev/null 2>&1; then
    echo "Bucket gs://$BUCKET_NAME já existe."
else
    gcloud storage buckets create gs://$BUCKET_NAME --location=$REGION
    echo "Bucket criado com sucesso."
fi

# 3. Criar Tópico Pub/Sub
echo -e "\n${GREEN}2. Criando Tópico Pub/Sub ($TOPIC_NAME)...${NC}"
if gcloud pubsub topics describe $TOPIC_NAME > /dev/null 2>&1; then
    echo "Tópico $TOPIC_NAME já existe."
else
    gcloud pubsub topics create $TOPIC_NAME
    echo "Tópico criado."
fi

# 4. Criar Assinatura (Subscription)
# Isso é CRÍTICO. Sem subscription, as mensagens enviadas para o tópico são descartadas imediatamente.
# Criamos uma assinatura "pull" genérica por enquanto. O Dataflow usará isso ou criará outra.
echo -e "\n${GREEN}3. Criando Assinatura Pub/Sub ($SUBSCRIPTION_NAME)...${NC}"
if gcloud pubsub subscriptions describe $SUBSCRIPTION_NAME > /dev/null 2>&1; then
    echo "Assinatura $SUBSCRIPTION_NAME já existe."
else
    gcloud pubsub subscriptions create $SUBSCRIPTION_NAME --topic=$TOPIC_NAME
    echo "Assinatura criada."
fi

# 5. Salvar configurações num arquivo .env para o Python ler depois
echo -e "\n${GREEN}4. Salvando configurações em config_cloud.env...${NC}"
# Verifica se o arquivo existe para decidir se adiciona quebra de linha inicial
if [ -f config_cloud.env ]; then
    echo "" >> config_cloud.env
fi

cat << EOF >> config_cloud.env
PROJECT_ID=$PROJECT_ID
REGION=$REGION
BUCKET_NAME=$BUCKET_NAME
PUBSUB_TOPIC=$TOPIC_NAME
EOF

echo -e "${GREEN}--- Configuração Concluída! ---${NC}"
echo "Agora seu ambiente Cloud tem:"
echo "1. Bucket (Armazenamento): gs://$BUCKET_NAME"
echo "2. Tópico (Eventos): projects/$PROJECT_ID/topics/$TOPIC_NAME"

