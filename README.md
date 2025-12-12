# 🏪 Loja Nuvem: Modern Data Platform

> **Laboratório prático** para preparação da certificação **Google Cloud Professional Data Engineer**

Uma plataforma de dados cloud-native para e-commerce que simula cenários reais de engenharia de dados, cobrindo os principais tópicos da certificação GCP.

---

## 🎯 Objetivo

Este projeto não é apenas código — é um **laboratório de aprendizado** onde cada decisão técnica está conectada aos conceitos testados na certificação. Seguimos a metodologia de **story-telling técnico**: problema → restrições → opções → escolha → conceitos.

---

## 🏗️ Arquitetura Geral

```
┌─────────────────────────────────────────────────────────────────┐
│                    GOOGLE CLOUD PLATFORM                         │
│                                                                   │
│  Simulador Local (Python)                                        │
│         │                                                         │
│         ├─→ Cloud SQL (PostgreSQL) ← Transações OLTP            │
│         │      └─→ Pipeline Batch ─→ GCS ─→ BigQuery            │
│         │                                                         │
│         └─→ Pub/Sub (Clickstream) ─→ Dataflow ─→ BigQuery       │
│                                                                   │
│  BigQuery (Lakehouse)                                            │
│      ├─ raw.orders           (CDC/Batch)                         │
│      ├─ raw.order_items      (CDC/Batch)                         │
│      └─ raw.clickstream      (Streaming)                         │
│                                                                   │
└───────────────────────────────────────────────────────────────────┘
```

---

## 📂 Estrutura do Projeto

```
loja/
├── 📁 pipelines/               # Pipelines de dados (separados por tipo)
│   ├── batch/                  # Pipeline Batch: Cloud SQL → BigQuery
│   │   ├── batch_export_to_bq.py
│   │   ├── Dockerfile
│   │   ├── deploy_cloud_run.sh
│   │   └── README.md          # 📖 Documentação completa do batch
│   ├── streaming/              # Pipeline Streaming (Dataflow) - EM BREVE
│   └── airflow/                # DAGs do Airflow (versão avançada) - EM BREVE
│
├── 📁 scripts/                 # Scripts de simulação e geração de dados
│   ├── unified_simulator.py    # Simulador principal (50 threads)
│   ├── gerador_reviews.py      # Gerador de reviews com IA (LangChain)
│   ├── generate_credit_score.py
│   └── generate_population/    # Gerador de população sintética
│
├── 📁 setup/                   # Scripts de configuração inicial
│   ├── setup_cloud_db.py       # Configurar Cloud SQL
│   ├── setup_local_db.py       # Configurar SQLite local
│   ├── seed_data.py            # Popular bancos com dados iniciais
│   └── fix_sequence.sql        # Fix de sequences PostgreSQL
│
├── 📁 database/                # Schemas SQL
│   ├── init_db.sql            # Schema Cloud SQL (PostgreSQL)
│   ├── init_sqlite.sql        # Schema SQLite (local)
│   └── loja.db                # Banco SQLite local
│
├── 📁 data_seeds/              # Dados mestres CSV
│   ├── customers.csv          # 1.000 clientes históricos
│   ├── products.csv           # 1.441 SKUs
│   ├── inventory.csv          # Estoque por SKU
│   └── population.csv         # 12.000 personas sintéticas
│
├── 📁 data_lake/               # Simulação de Data Lake (local)
│   └── raw/
│       ├── clickstream/       # Eventos de navegação (JSON)
│       └── reviews/           # Reviews gerados por IA
│
├── 📁 score/                   # Dados de enriquecimento
│   └── credito.csv            # Credit scores (300-850)
│
├── 📁 bigquery/                # Schemas e configs BigQuery
│   └── events_schema.json     # Schema da tabela clickstream
│
├── 📁 docs/                    # Documentação do projeto
│   ├── progresso.md           # 📖 Log técnico detalhado
│   ├── instrucoes.txt         # Metodologia de mentoria
│   └── o-que-aprender.md      # Tópicos da certificação
│
├── 📄 config_cloud.env         # Configurações GCP (gitignored)
├── 📄 pubsubkey.json          # Service Account keys (gitignored)
├── 📄 requirements.txt         # Dependências Python
└── 📄 README.md               # Este arquivo
```

---

## 🚀 Quick Start

### 1️⃣ Configuração Inicial

```bash
# Clone e entre no projeto
cd loja/

# Crie ambiente virtual
python3 -m venv .venv
source .venv/bin/activate

# Instale dependências
pip install -r requirements.txt

# Configure credenciais GCP
cp config_cloud.env.example config_cloud.env  # Edite com seus valores
# Coloque sua service account key como pubsubkey.json
```

### 2️⃣ Gerar Dados Sintéticos

```bash
# População (12k personas)
python3 scripts/generate_population/generate_population.py

# Credit scores
python3 scripts/generate_credit_score.py
```

### 3️⃣ Configurar Infraestrutura

**Local (Desenvolvimento):**
```bash
python3 setup/setup_local_db.py
```

**Cloud (Produção):**
```bash
python3 setup/setup_cloud_db.py
```

### 4️⃣ Rodar Simulador (Gera Dados)

```bash
# Simulador completo: 50 threads, Cloud SQL + Pub/Sub
python3 scripts/unified_simulator.py
```

**O que ele faz:**
- ✅ 50 sessões de usuário simultâneas
- ✅ Transações ACID no Cloud SQL
- ✅ Eventos de clickstream no Pub/Sub
- ✅ Mix 50/50: clientes recorrentes vs novos
- ✅ ~300 transações/minuto

---

## 🔄 Pipelines Implementados

### ✅ Pipeline 1: Batch (Cloud SQL → BigQuery)

**Status:** Implementado e documentado

**Tecnologias:** Cloud Run + Cloud Storage + BigQuery

**Documentação completa:** [`pipelines/batch/README.md`](pipelines/batch/README.md)

**Deploy:**
```bash
cd pipelines/batch/
./deploy_cloud_run.sh
```

**Conceitos cobertos:**
- Idempotência e checkpointing
- Query incremental (otimização)
- Formato Parquet (compressão columnar)
- Serverless compute (Cloud Run)
- IAM e service accounts

---

### 🔄 Pipeline 2: Streaming (Pub/Sub → Dataflow → BigQuery)

**Status:** Em desenvolvimento

**Tecnologias:** Apache Beam + Dataflow

**Conceitos a cobrir:**
- Windowing (Fixed, Sliding, Session)
- Exactly-once semantics
- Watermarks e late data
- Stateful processing
- Autoscaling

---

### 🔄 Pipeline 3: CDC (Cloud SQL → Datastream → BigQuery)

**Status:** Planejado

**Tecnologias:** Datastream + Pub/Sub + Dataflow

**Conceitos a cobrir:**
- Change Data Capture (WAL)
- Near real-time replication
- Schema evolution
- Backfill vs streaming

---

### 🔄 Pipeline 4: Orquestração (Airflow/Composer)

**Status:** Planejado

**Tecnologias:** Cloud Composer (Apache Airflow)

**Conceitos a cobrir:**
- DAGs e dependências
- Retry strategies
- Sensors e triggers
- XComs e taskflow
- Monitoring e alertas

---

## 🎓 Conceitos da Certificação

### Databases & Storage
- ✅ ACID transactions (PostgreSQL)
- ✅ Pessimistic locking (`FOR UPDATE`)
- ✅ Concurrency control (50 threads = 50 connections)
- ✅ OLTP vs OLAP separation
- ✅ Lakehouse architecture

### Streaming & Pub/Sub
- ✅ Publisher/Subscriber pattern
- ✅ Service Account authentication
- ✅ Message throughput optimization
- 🔄 Exactly-once vs at-least-once
- 🔄 Dataflow windowing

### BigQuery Optimization
- ✅ Partitioning (cost reduction)
- ✅ Clustering (query performance)
- ✅ Load jobs (Parquet)
- 🔄 Materialized views
- 🔄 BI Engine

### Data Engineering Patterns
- ✅ Event sourcing (clickstream)
- ✅ Idempotency (checkpointing)
- ✅ Incremental loads
- ✅ Staging area (GCS)
- 🔄 CDC (Change Data Capture)
- 🔄 Data quality checks

### Cloud Services
- ✅ Cloud SQL (managed PostgreSQL)
- ✅ Cloud Storage (data lake)
- ✅ Cloud Run (serverless compute)
- ✅ Pub/Sub (messaging)
- ✅ BigQuery (data warehouse)
- 🔄 Dataflow (stream processing)
- 🔄 Datastream (CDC)
- 🔄 Cloud Composer (orchestration)

### Security & IAM
- ✅ Service accounts
- ✅ Least privilege (role assignment)
- ✅ Secret management (env vars)
- 🔄 VPC connectors
- 🔄 Customer-managed encryption keys

---

## 📊 Dados Gerados

| Dataset | Volume | Localização | Uso |
|---------|--------|-------------|-----|
| **Customers** | 1.000 históricos + 12.000 novos | Cloud SQL + population.csv | Transações |
| **Products** | 1.441 SKUs | Cloud SQL | Catálogo |
| **Orders** | ~300/min | Cloud SQL → BigQuery | Analytics |
| **Clickstream** | ~500 eventos/min | Pub/Sub → BigQuery | Behavior analysis |
| **Reviews** | IA-generated | GCS (NDJSON) | Sentiment analysis |
| **Credit Score** | 12.000 registros | score/credito.csv | Enrichment joins |

---

## 💰 Custos Estimados (GCP)

| Recurso | Uso | Custo/mês |
|---------|-----|-----------|
| Cloud SQL (db-f1-micro) | 24/7 | ~$15 |
| Cloud Storage | 50GB + transfers | ~$2 |
| BigQuery | 20GB storage + queries | ~$5 |
| Pub/Sub | 1M messages | ~$1 |
| Cloud Run (batch) | 1x/dia, 5min | ~$2 |
| Dataflow (streaming) | Small workers | ~$50-100 |
| **TOTAL SEM STREAMING** | | **~$25/mês** |
| **TOTAL COM STREAMING** | | **~$75-125/mês** |

**Dica:** Use [GCP Free Tier](https://cloud.google.com/free) ($300 créditos iniciais)

---

## 🧪 Testando o Sistema

### 1. Verificar Cloud SQL
```bash
psql -h 34.9.183.224 -U postgres -d orders_db -c "SELECT COUNT(*) FROM orders;"
```

### 2. Verificar Cloud Storage
```bash
gsutil ls -lh gs://loja-raw-data/orders/
```

### 3. Verificar BigQuery
```sql
SELECT COUNT(*) as total FROM `lojaroupas.raw.orders`;
SELECT * FROM `lojaroupas.raw.orders` ORDER BY updated_at DESC LIMIT 10;
```

### 4. Verificar Pub/Sub
```bash
gcloud pubsub topics list
gcloud pubsub subscriptions pull orders-events-sub --limit=5
```

---

## 🐛 Troubleshooting

### Problema: "Connection refused" ao Cloud SQL
**Solução:**
1. Verificar IP público habilitado
2. Verificar firewall rules
3. Testar com `psql` manualmente

### Problema: Pipeline batch não encontra dados
**Solução:**
1. Verificar checkpoint em `gs://bucket/checkpoints/`
2. Ajustar data inicial no código
3. Verificar logs: `gcloud run services logs read`

### Problema: Pub/Sub não recebe mensagens
**Solução:**
1. Verificar service account em `pubsubkey.json`
2. Verificar IAM roles: `pubsub.publisher`
3. Testar com mensagem manual

---

## 📚 Recursos Adicionais

### Documentação do Projeto
- [Progresso Técnico Detalhado](docs/progresso.md)
- [Pipeline Batch - Guia Completo](pipelines/batch/README.md)
- [Metodologia de Mentoria](docs/instrucoes.txt)

### Links Úteis (Certificação)
- [Google Cloud Documentation](https://cloud.google.com/docs)
- [Data Engineer Learning Path](https://cloud.google.com/training/data-engineering-and-analytics)
- [Exam Guide](https://cloud.google.com/certification/guides/data-engineer)
- [Practice Exam](https://cloud.google.com/certification/practice-exam/data-engineer)

---

## 🎯 Roadmap

- [x] Fundação (Cloud SQL, dados mestres)
- [x] Simulador unificado (clickstream + transações)
- [x] Gerador de dados sintéticos (população, credit score)
- [x] Gerador de reviews com IA (LangChain + GPT)
- [x] **Pipeline Batch (Cloud Run)** ← Você está aqui
- [ ] Pipeline Streaming (Dataflow)
- [ ] Pipeline CDC (Datastream)
- [ ] Orquestração (Airflow/Composer)
- [ ] Transformações (dbt/Dataform)
- [ ] Data Quality (Dataplex)
- [ ] BI Dashboards (Looker Studio)

---

## 👨‍💻 Autor

Rodrigo Miranda  
Preparação para: **Google Cloud Professional Data Engineer Certification**

---

## 📝 Licença

Este projeto é para fins educacionais. Dados sintéticos gerados artificialmente.
