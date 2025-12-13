# Pipeline Batch: Cloud SQL → GCS → BigQuery

## 📋 Visão Geral

Este pipeline exporta dados incrementalmente do Cloud SQL para o BigQuery através do Cloud Storage, usando Cloud Run para execução serverless.

## 🏗️ Arquitetura

```
Cloud Scheduler (Trigger 2h AM)
        ↓
Cloud Run (Container Python)
        ↓
    ┌─────────────────┐
    │ 1. Cloud SQL    │ ← Query incremental (WHERE updated_at > checkpoint)
    │    - orders     │
    │    - order_items│
    └────────┬────────┘
             ↓
    ┌─────────────────┐
    │ 2. Cloud Storage│ ← Salva Parquet comprimido
    │    gs://bucket/ │
    │    /orders/*.   │
    └────────┬────────┘
             ↓
    ┌─────────────────┐
    │ 3. BigQuery     │ ← Load job otimizado
    │    raw.orders   │
    │    raw.order_   │
    │        items    │
    └─────────────────┘
```

## 🎯 Conceitos Aprendidos (Certificação)

### 1. **Idempotência**
- **Problema:** Pipeline pode rodar 2x por erro
- **Solução:** Checkpoint em GCS guarda última data processada
- **Resultado:** Rodar 10x = mesmo resultado de rodar 1x

### 2. **Query Incremental**
- **Problema:** Full scan trava banco + cara
- **Solução:** `WHERE updated_at > checkpoint`
- **Resultado:** Processa só dados novos (eficiente)

### 3. **Staging Area (GCS)**
- **Problema:** Insert direto no BigQuery é lento
- **Solução:** Salvar Parquet no GCS primeiro
- **Resultado:** Load job 10-100x mais rápido + auditoria

### 4. **Formato Parquet**
- **Problema:** CSV grande + sem tipos
- **Solução:** Parquet columnar + comprimido
- **Resultado:** 60-75% menor + queries rápidas

### 5. **Serverless (Cloud Run)**
- **Problema:** VM roda 24/7 = caro
- **Solução:** Cloud Run escala 0→1→0 automático
- **Resultado:** Paga só quando executa (~$5/mês)

### 6. **Service Account (IAM)**
- **Problema:** Cloud Run precisa acessar múltiplos serviços
- **Solução:** Service Account com roles mínimas
- **Resultado:** Least privilege + auditável

## 📦 Arquivos do Pipeline

```
loja/
├── Dockerfile                       ← Empacota Python + dependências
├── .dockerignore                    ← Exclui arquivos desnecessários
├── scripts/
│   ├── batch_export_to_bq.py       ← Pipeline principal
│   ├── deploy_cloud_run.sh         ← Script de deploy automatizado
│   └── BATCH_PIPELINE_README.md    ← Este arquivo
```

## 🚀 Pré-Requisitos

### 0. Instalar Dependências Locais

**Importante:** Adicione Flask ao `requirements.txt` se ainda não estiver:
```bash
# Na raiz do projeto
echo "Flask==3.1.0" >> requirements.txt
pip install Flask
```

### 1. Criar Tabelas no BigQuery

**Via Console:** https://console.cloud.google.com/bigquery

**Dataset:** `raw`

**Tabela `raw.orders`:**
```sql
order_id        INTEGER     REQUIRED
customer_id     INTEGER     REQUIRED
order_date      TIMESTAMP   REQUIRED
status          STRING      REQUIRED
total_amount    FLOAT       REQUIRED
created_at      TIMESTAMP   NULLABLE
updated_at      TIMESTAMP   NULLABLE

-- Partition: order_date (Day)
-- Clustering: customer_id, status
```

**Tabela `raw.order_items`:**
```sql
item_id         INTEGER     REQUIRED
order_id        INTEGER     REQUIRED
product_id      INTEGER     REQUIRED
quantity        INTEGER     REQUIRED
unit_price      FLOAT       REQUIRED
created_at      TIMESTAMP   NULLABLE

-- Partition: created_at (Day)
-- Clustering: order_id, product_id
```

### 2. Criar Bucket no Cloud Storage

**Via Console:** https://console.cloud.google.com/storage

- Nome: `loja-raw-data` (ou outro, ajustar em `config_cloud.env`)
- Region: Mesma do Cloud SQL (`us-central1`)
- Storage class: Standard
- Criar pastas:
  - `orders/`
  - `order_items/`
  - `checkpoints/`

### 3. Criar Service Account

**Via Console:** https://console.cloud.google.com/iam-admin/serviceaccounts

- Nome: `etl-batch-runner`
- Roles:
  - ✅ Cloud SQL Client
  - ✅ Storage Object Admin
  - ✅ BigQuery Data Editor
  - ✅ BigQuery Job User

### 4. Ativar APIs

**Via Console:** https://console.cloud.google.com/apis/library

- ✅ Cloud Run API
- ✅ Cloud Build API
- ✅ Artifact Registry API

## 🔧 Deploy

### Opção 0: Teste Local (Antes do Deploy)

**Testar o pipeline localmente antes de fazer deploy:**

```bash
cd pipelines/batch/
./test_local.sh
```

Isso inicia um servidor Flask local na porta 8080. Em outro terminal, teste:

```bash
# Healthcheck
curl http://localhost:8080/health

# Executar pipeline
curl -X POST http://localhost:8080
```

### Opção 1: Script Automatizado (Recomendado)

```bash
cd pipelines/batch/
chmod +x deploy_cloud_run.sh
./deploy_cloud_run.sh
```

### Opção 2: Comando Manual

```bash
cd /path/to/loja

gcloud run deploy etl-batch-orders \
  --source . \
  --region=us-central1 \
  --platform=managed \
  --service-account=etl-batch-runner@lojaroupas.iam.gserviceaccount.com \
  --set-env-vars="CLOUD_SQL_HOST=34.9.183.224,CLOUD_SQL_DB=orders_db,CLOUD_SQL_USER=postgres,CLOUD_SQL_PASS=minhasenhaforte123,GCS_BUCKET=loja-raw-data,GCP_PROJECT_ID=lojaroupas" \
  --allow-unauthenticated \
  --memory=1Gi \
  --timeout=3600 \
  --max-instances=1
```

**Tempo estimado:** 3-5 minutos

**⚠️ IMPORTANTE:** O deploy agora usa `--allow-unauthenticated` para facilitar testes. Em produção, remova essa flag e configure autenticação via Cloud Scheduler com OIDC token.

## 🧪 Testar Manualmente

### Testar via Console (GUI)

1. Vá para: https://console.cloud.google.com/run
2. Clique no service `etl-batch-orders`
3. Copie a **URL do serviço**
4. No navegador: `https://seu-service-url.run.app` (healthcheck GET)
5. Veja logs em tempo real

### Testar via CLI

```bash
# Pegar URL do serviço
SERVICE_URL=$(gcloud run services describe etl-batch-orders --region=us-central1 --format='value(status.url)')

# Healthcheck (GET)
curl $SERVICE_URL/health

# Executar pipeline (POST)
curl -X POST $SERVICE_URL

# Ver logs
gcloud run services logs read etl-batch-orders --region=us-central1 --limit=100 --format=json
```

### Verificar Resultados

**No BigQuery:**
```sql
-- Verificar dados carregados
SELECT COUNT(*) as total_orders FROM `lojaroupas.raw.orders`;
SELECT COUNT(*) as total_items FROM `lojaroupas.raw.order_items`;

-- Ver últimas orders
SELECT * FROM `lojaroupas.raw.orders` ORDER BY updated_at DESC LIMIT 10;
```

**No Cloud Storage:**
```bash
# Listar arquivos exportados
gsutil ls -lh gs://loja-raw-data/orders/
gsutil ls -lh gs://loja-raw-data/order_items/

# Ver checkpoint
gsutil cat gs://loja-raw-data/checkpoints/last_export.txt
```

## ⏰ Agendar Execução Automática (Cloud Scheduler)

### Via Console (GUI)

1. Vá para: https://console.cloud.google.com/cloudscheduler
2. Clique **CREATE JOB**

**Configuração:**

| Campo | Valor |
|-------|-------|
| Name | `daily-orders-export` |
| Region | `us-central1` |
| Frequency | `0 2 * * *` (todo dia 2h AM) |
| Timezone | `America/Sao_Paulo` |
| Target type | **HTTP** |
| URL | `https://etl-batch-orders-xxxxx-uc.a.run.app` (copiar do Cloud Run) |
| HTTP method | POST |
| Auth header | **Add OIDC token** |
| Service account | `etl-batch-runner@projeto.iam.gserviceaccount.com` |

3. Clique **CREATE**

### Via CLI

```bash
# Pegar URL do Cloud Run
SERVICE_URL=$(gcloud run services describe etl-batch-orders --region=us-central1 --format='value(status.url)')

# Criar job no Scheduler
gcloud scheduler jobs create http daily-orders-export \
  --location=us-central1 \
  --schedule="0 2 * * *" \
  --uri="$SERVICE_URL" \
  --http-method=POST \
  --oidc-service-account-email=etl-batch-runner@lojaroupas.iam.gserviceaccount.com
```

## 📊 Monitoramento

### Logs em Tempo Real

```bash
# Cloud Run
gcloud run services logs tail etl-batch-orders --region=us-central1

# Cloud Scheduler
gcloud scheduler jobs describe daily-orders-export --location=us-central1
```

### Métricas (Console)

- **Cloud Run:** https://console.cloud.google.com/run/detail/us-central1/etl-batch-orders/metrics
- **Cloud Scheduler:** https://console.cloud.google.com/cloudscheduler

### Alertas (Opcional)

Criar alerta se pipeline falhar:
1. Console → Monitoring → Alerting
2. Condition: `Cloud Run execution failed`
3. Notification: Email ou Slack

## 🐛 Troubleshooting

### Erro: "Permission denied"
- ✅ Verificar roles do service account
- ✅ Service account correto no Cloud Run?

### Erro: "Connection refused" (Cloud SQL)
- ✅ IP do Cloud SQL correto? (`34.9.183.224`)
- ✅ Cloud SQL aceita conexões externas?
- ✅ Senha correta em `CLOUD_SQL_PASS`?

### Erro: "Bucket not found"
- ✅ Bucket existe? `gsutil ls`
- ✅ Nome correto em `GCS_BUCKET`?
- ✅ Service account tem permissão?

### Pipeline roda mas não carrega dados
- ✅ Ver logs: checkpoint está avançando?
- ✅ Query incremental retorna dados? (testar no psql)
- ✅ Tabelas BigQuery existem com schema correto?

## 💰 Custos Estimados

| Recurso | Uso | Custo/mês |
|---------|-----|-----------|
| Cloud Run | 1x/dia, 5min, 1GB RAM | $1-2 |
| Cloud Storage | 10GB storage + transfer | $0.50 |
| BigQuery | 10GB storage + queries | $1-3 |
| Cloud Scheduler | 1 job | $0.10 |
| **TOTAL** | | **$3-6/mês** |

**Vs alternativas:**
- VM (Compute Engine): $30-50/mês
- Cloud Composer: $300+/mês

## 🎓 Próximos Passos

1. ✅ **Versão 1 (Batch Simples)** ← VOCÊ ESTÁ AQUI
2. 🔄 **Versão 2 (Migrar para Airflow):** Orquestração robusta
3. 🔄 **Versão 3 (CDC com Datastream):** Near real-time
4. 🔄 **Versão 4 (dbt Transformations):** Camadas staging/marts

## 📚 Referências (Certificação)

- [Cloud Run Best Practices](https://cloud.google.com/run/docs/best-practices)
- [BigQuery Load Jobs](https://cloud.google.com/bigquery/docs/loading-data)
- [Cloud Scheduler Cron Syntax](https://cloud.google.com/scheduler/docs/configuring/cron-job-schedules)
- [IAM Best Practices](https://cloud.google.com/iam/docs/best-practices)

