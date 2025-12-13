# 🏗️ Arquitetura do Pipeline Batch - Fluxo Detalhado

## 📊 Visão Geral

```
┌─────────────────────────────────────────────────────────────────┐
│                    GOOGLE CLOUD PLATFORM                         │
│                                                                   │
│  ┌──────────────────┐                                            │
│  │ Cloud Scheduler  │  Cron: 0 2 * * * (2h AM diariamente)      │
│  │   daily-export   │                                            │
│  └────────┬─────────┘                                            │
│           │                                                       │
│           │ HTTP POST (OIDC token)                               │
│           │ https://etl-batch-orders-xxx.run.app                 │
│           ▼                                                       │
│  ┌──────────────────┐                                            │
│  │   Cloud Run      │  Container: Python + Flask                │
│  │ etl-batch-orders │  Memory: 1GB, Timeout: 1h                 │
│  └────────┬─────────┘                                            │
│           │                                                       │
│           │ 1. GET /health → {"status": "healthy"}              │
│           │ 2. POST / → run_pipeline()                          │
│           │                                                       │
│           ▼                                                       │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │                 PIPELINE EXECUTION                        │   │
│  │                                                            │   │
│  │  Step 1: Checkpoint                                       │   │
│  │    ├─ Read gs://bucket/checkpoints/last_export.txt       │   │
│  │    └─ Default: now() - 7 days                            │   │
│  │                                                            │   │
│  │  Step 2: Extract (Cloud SQL)                              │   │
│  │    ├─ SELECT * FROM orders                                │   │
│  │    │  WHERE updated_at > '{checkpoint}'                   │   │
│  │    └─ SELECT * FROM order_items                           │   │
│  │       JOIN orders ON ... WHERE updated_at > '{checkpoint}'│   │
│  │                                                            │   │
│  │  Step 3: Transform (Local)                                │   │
│  │    ├─ pd.read_sql() → DataFrame                           │   │
│  │    └─ df.to_parquet() → /tmp/*.parquet                    │   │
│  │                                                            │   │
│  │  Step 4: Load (GCS)                                       │   │
│  │    ├─ Upload: gs://bucket/orders/orders_20241212.parquet │   │
│  │    └─ Upload: gs://bucket/order_items/items_20241212...  │   │
│  │                                                            │   │
│  │  Step 5: Load (BigQuery)                                  │   │
│  │    ├─ bq.load_table_from_uri(gs://...)                    │   │
│  │    └─ WriteDisposition: APPEND                            │   │
│  │                                                            │   │
│  │  Step 6: Checkpoint Update                                │   │
│  │    └─ Write max(updated_at) to GCS                        │   │
│  └────────────────────────────────────────────────────────────┘   │
│           │                                                       │
│           ▼                                                       │
│      Return 200 OK                                               │
│      {"status": "success", "checkpoint": "2024-12-12 14:30:00"}  │
│                                                                   │
└───────────────────────────────────────────────────────────────────┘
```

---

## 🔄 Fluxo Detalhado por Componente

### 1️⃣ Cloud Scheduler (Trigger)

**Configuração:**
```bash
Name: daily-orders-export
Schedule: 0 2 * * *  # 2h AM (horário de baixa carga)
Timezone: America/Sao_Paulo
Target: Cloud Run (HTTP)
Method: POST
Auth: OIDC token (service account)
```

**Por que 2h AM?**
- ✅ Baixa carga no banco de dados
- ✅ Janela para reprocessamento (se falhar)
- ✅ Dados disponíveis para análise no início do dia

**Conceito (Certificação):**
Cloud Scheduler = Cloud Cron
- Alternativas: Cloud Tasks (ad-hoc), Airflow (complexo)
- **Escolha:** Scheduler (simples, confiável, $0.10/mês)

---

### 2️⃣ Cloud Run (Compute)

**Container:**
```dockerfile
FROM python:3.11-slim
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY pipelines/batch/batch_export_to_bq.py .
CMD ["python", "batch_export_to_bq.py"]
```

**Endpoints Flask:**
```python
GET /        → Healthcheck (200 OK)
GET /health  → Healthcheck alternativo
POST /       → Trigger pipeline
```

**Escalabilidade:**
```
Instâncias:
  Min: 0 (escala para 0 quando ocioso)
  Max: 1 (pipeline batch não precisa de paralelismo)
  
Cold start: ~10s
Warm start: <1s
```

**Conceito (Certificação):**
- Cold start = tempo para iniciar container do zero
- Warm start = reutiliza container existente
- **Trade-off:** Min=0 (barato) vs Min=1 (sem cold start)

---

### 3️⃣ Cloud SQL (Source - OLTP)

**Query Incremental:**
```sql
SELECT 
    order_id,
    customer_id,
    order_date,
    status,
    total_amount,
    created_at,
    updated_at
FROM orders
WHERE updated_at > '2024-12-11 14:30:00'  -- checkpoint
ORDER BY updated_at
```

**Otimizações:**
- ✅ Índice em `updated_at` (B-tree)
- ✅ WHERE clause = só dados novos
- ✅ LIMIT não usado (queremos tudo incremental)

**Alternativas:**
| Abordagem | Custo Query | Dados Processados | Complexidade |
|-----------|-------------|-------------------|--------------|
| Full scan | Alto 🔴 | 100% | Baixa |
| **Incremental** | **Baixo 🟢** | **1-5%** | **Média** ← Nossa escolha |
| CDC (Datastream) | Muito baixo 🟢 | ~0.1% | Alta |

**Conceito (Certificação):**
- Full scan = simples mas não escala
- Incremental = otimizado (nossa escolha)
- CDC = ideal mas complexo (próximo pipeline)

---

### 4️⃣ Cloud Storage (Staging)

**Estrutura:**
```
gs://loja-raw-data/
├── orders/
│   ├── orders_20241210_143000.parquet
│   ├── orders_20241211_143000.parquet
│   └── orders_20241212_143000.parquet  ← Novo
├── order_items/
│   └── items_20241212_143000.parquet
└── checkpoints/
    └── last_export.txt  ← "2024-12-12 14:30:00"
```

**Formato Parquet:**
```python
df.to_parquet(
    path='orders.parquet',
    engine='pyarrow',
    compression='snappy',  # 70% redução vs CSV
    index=False
)
```

**Comparação:**
| Formato | Tamanho | Query Speed | Schema | BigQuery Load |
|---------|---------|-------------|--------|---------------|
| CSV | 100 MB | Lento 🔴 | Texto | Lento |
| JSON | 80 MB | Lento 🔴 | Texto | Médio |
| **Parquet** | **30 MB** | **Rápido 🟢** | **Binário** | **Rápido** ← Nossa escolha |
| Avro | 35 MB | Rápido 🟢 | Binário | Rápido |

**Conceito (Certificação):**
- CSV = legado, não usar em prod
- JSON = bom para semi-estruturado
- **Parquet** = ideal para analytics (columnar)
- Avro = bom para streaming

---

### 5️⃣ BigQuery (Destination - OLAP)

**Load Job:**
```python
job_config = bigquery.LoadJobConfig(
    source_format=bigquery.SourceFormat.PARQUET,
    write_disposition=bigquery.WriteDisposition.WRITE_APPEND,  # Não sobrescreve
    autodetect=False  # Schema já definido
)

load_job = bq_client.load_table_from_uri(
    'gs://bucket/orders/orders_20241212.parquet',
    'lojaroupas.raw.orders',
    job_config=job_config
)
```

**Write Dispositions:**
| Modo | Comportamento | Quando Usar |
|------|---------------|-------------|
| WRITE_TRUNCATE | Sobrescreve tabela | Full refresh |
| **WRITE_APPEND** | **Adiciona dados** | **Incremental (nossa escolha)** |
| WRITE_EMPTY | Falha se tabela não vazia | Segurança |

**Particionamento:**
```sql
CREATE TABLE raw.orders (
  ...
)
PARTITION BY DATE(order_date)
CLUSTER BY customer_id, status
```

**Benefícios:**
- ✅ Queries em 1 dia = escaneia só 1 partição
- ✅ Clustering = dados relacionados juntos
- ✅ Redução de custo (menos bytes escaneados)

**Conceito (Certificação):**
- Partitioning = divide tabela por data (obrigatório >50GB)
- Clustering = ordena dentro das partições
- **Quando usar:** Partition (filtro comum) + Cluster (GROUP BY comum)

---

## 🔐 IAM e Segurança

**Service Account:** `etl-batch-runner@lojaroupas.iam.gserviceaccount.com`

**Roles (Least Privilege):**
```
Cloud SQL:
  ✅ roles/cloudsql.client  (conectar ao banco)

Cloud Storage:
  ✅ roles/storage.objectAdmin  (ler/gravar GCS)

BigQuery:
  ✅ roles/bigquery.dataEditor  (insert dados)
  ✅ roles/bigquery.jobUser     (rodar load jobs)
```

**Por que NÃO dar roles/owner?**
- ❌ Acesso demais (princípio do menor privilégio)
- ❌ Risco de segurança
- ✅ Roles específicas = auditável e seguro

**Conceito (Certificação):**
- Predefined roles = Google gerencia
- Custom roles = você define (advanced)
- **Escolha:** Predefined (mais simples, suficiente)

---

## 💰 Análise de Custos

### Opção 1: Cloud Run (Nossa Escolha)

**Configuração:**
- 1 execução/dia
- 5 minutos/execução
- 1GB RAM

**Cálculo:**
```
Execuções: 30/mês
CPU time: 30 × 5min = 150 min = 9000 CPU-s
Memory: 1GB × 150min = 150 GB-min

Custo: ~$1.50/mês
```

### Opção 2: Cloud Functions

**Limitação:** 9min timeout
- ❌ Pipeline pode demorar >9min com muitos dados
- ❌ Não escalável

### Opção 3: Compute Engine (VM)

**Configuração:**
- e2-micro (1 vCPU, 1GB RAM)
- 24/7 rodando

**Cálculo:**
```
VM: $7.30/mês (24/7)
IP estático: $3/mês
Disco: $0.40/mês

Total: ~$11/mês (5-10x mais caro que Cloud Run)
```

**Comparação:**
| Serviço | Custo/mês | Escalável | Manutenção | Recomendado |
|---------|-----------|-----------|------------|-------------|
| **Cloud Run** | **$1.50** | **Auto** | **Zero** | **✅ SIM** |
| Cloud Functions | $1.00 | Auto | Zero | ❌ Timeout 9min |
| Compute Engine | $11.00 | Manual | Alta | ❌ Caro |
| Cloud Composer | $300+ | Auto | Média | ❌ Overkill |

---

## 🎓 Conceitos de Certificação

### 1. ETL vs ELT

**ETL (Nosso Pipeline):**
```
Extract → Transform → Load
Cloud SQL → Parquet → BigQuery
```

**ELT (Alternativa):**
```
Extract → Load → Transform
Cloud SQL → BigQuery → dbt
```

**Quando usar cada um?**
- ETL = transformações leves (nosso caso)
- ELT = transformações pesadas (usar SQL do BigQuery)

### 2. Batch vs Streaming

**Batch (Este Pipeline):**
- Latência: horas (roda 1x/dia)
- Custo: baixo ($1.50/mês)
- Complexidade: baixa
- **Quando:** Analytics, relatórios diários

**Streaming (Próximo Pipeline):**
- Latência: segundos
- Custo: médio-alto ($50-100/mês)
- Complexidade: média-alta
- **Quando:** Real-time dashboards, alertas

### 3. Idempotência

**Problema:**
```
Execução 1: Carrega 100 orders
Execução 2 (retry): Carrega 100 orders NOVAMENTE
BigQuery: 200 orders (ERRO: duplicatas)
```

**Solução (Checkpoint):**
```
Execução 1: 
  - Busca checkpoint: 2024-12-11
  - Carrega 100 orders (updated_at > 2024-12-11)
  - Salva checkpoint: 2024-12-12

Execução 2 (retry):
  - Busca checkpoint: 2024-12-12
  - Nenhum dado novo (updated_at > 2024-12-12)
  - Pula carregamento
```

**Resultado:** Executar 10x = mesmo que executar 1x ✅

---

## 📊 Monitoramento

### Métricas Importantes

**Cloud Run:**
- Request count (quantas execuções)
- Request latency (tempo de execução)
- Container CPU utilization
- Container memory utilization

**BigQuery:**
- Bytes processed (custo)
- Query execution time
- Slots used (performance)

**Cloud Storage:**
- Storage size (GB)
- Data transfer (GB)

### Alertas Recomendados

```yaml
Alert 1:
  Condição: Pipeline execution time > 30min
  Ação: Email para time
  Razão: Pode estar processando dados demais

Alert 2:
  Condição: Pipeline failed (HTTP 500)
  Ação: Email + Slack
  Razão: Requer ação imediata

Alert 3:
  Condição: BigQuery bytes processed > 100GB/dia
  Ação: Email
  Razão: Custo inesperado
```

---

## 🚀 Evolução Futura

### Versão Atual (v1.1.1)
```
Cloud SQL → GCS → BigQuery
Batch (1x/dia)
Latência: horas
```

### Próxima (v1.2.0) - Streaming
```
Pub/Sub → Dataflow → BigQuery
Streaming
Latência: segundos
```

### Futura (v1.3.0) - CDC
```
Cloud SQL WAL → Datastream → BigQuery
Near real-time
Latência: <1min
```

### Avançada (v2.0.0) - Orquestração
```
Airflow (Composer)
  ├─ Task 1: Batch pipeline
  ├─ Task 2: Transformações (dbt)
  ├─ Task 3: Data quality
  └─ Task 4: Notificações
```

---

**Documentação Relacionada:**
- [README.md](README.md) - Guia completo
- [TROUBLESHOOTING.md](TROUBLESHOOTING.md) - Debug
- [FIXED_SUMMARY.md](FIXED_SUMMARY.md) - Mudanças recentes

