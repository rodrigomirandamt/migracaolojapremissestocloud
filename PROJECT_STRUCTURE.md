# 📁 Estrutura do Projeto - Guia Visual

## 🎯 Organização Lógica

Este projeto está organizado por **tipo de funcionalidade**, facilitando navegação e manutenção:

```
loja/                                    # Raiz do projeto
│
├─📦 PIPELINES/                         # Todos os pipelines de dados
│  ├─ batch/                            # Pipeline Batch diário
│  ├─ streaming/                        # Pipeline Streaming (Dataflow)
│  └─ airflow/                          # DAGs do Airflow
│
├─🔧 SCRIPTS/                           # Geradores e simuladores
│  ├─ unified_simulator.py              # Simulador principal
│  ├─ gerador_reviews.py                # Gerador com IA
│  └─ generate_*/                       # Geradores de dados sintéticos
│
├─⚙️  SETUP/                            # Configuração inicial
│  ├─ setup_cloud_db.py                 # Setup Cloud SQL
│  ├─ setup_local_db.py                 # Setup SQLite
│  └─ seed_data.py                      # Popular bancos
│
├─🗄️  DATABASE/                         # Schemas e bancos
│  ├─ init_db.sql                       # Schema PostgreSQL
│  └─ loja.db                           # SQLite local
│
├─📊 DATA/                              # Dados estáticos
│  ├─ data_seeds/                       # CSVs mestres
│  ├─ data_lake/                        # Simulação de lake
│  ├─ score/                            # Enriquecimento
│  └─ bigquery/                         # Configs BigQuery
│
├─📖 DOCS/                              # Documentação
│  ├─ progresso.md                      # Log técnico
│  ├─ instrucoes.txt                    # Metodologia
│  └─ o-que-aprender.md                 # Certificação
│
└─🔐 CONFIG/                            # Configurações
   ├─ config_cloud.env                  # Variáveis GCP
   ├─ pubsubkey.json                    # Service account
   └─ requirements.txt                  # Dependências Python
```

---

## 🔍 Navegação Rápida

### 💼 "Quero Implementar um Pipeline"
→ `pipelines/`
- `batch/` - Pipeline batch já funcional
- `streaming/` - (próximo passo)
- `airflow/` - (futuro)

### 🎲 "Quero Gerar Dados"
→ `scripts/`
- `unified_simulator.py` - Gera transações reais
- `generate_credit_score.py` - Gera credit scores
- `generate_population/` - Gera 12k personas

### ⚙️ "Quero Configurar do Zero"
→ `setup/`
- `setup_cloud_db.py` - Cloud SQL
- `setup_local_db.py` - SQLite local
- `seed_data.py` - Popular tabelas

### 📚 "Quero Entender o Projeto"
→ `docs/`
- `progresso.md` - Histórico completo
- `instrucoes.txt` - Como o mentor ensina
- `README.md` (raiz) - Visão geral

---

## 📦 Detalhamento: pipelines/

### `pipelines/batch/`
Pipeline de export incremental diário.

```
batch/
├── batch_export_to_bq.py     # Script principal
├── Dockerfile                 # Container Python
├── .dockerignore             # Exclusões do build
├── deploy_cloud_run.sh       # Script de deploy
└── README.md                 # Documentação completa
```

**O que faz:**
1. Lê dados novos do Cloud SQL (incremental)
2. Salva Parquet comprimido no GCS
3. Carrega no BigQuery via load job
4. Mantém checkpoint para idempotência

**Deploy:**
```bash
cd pipelines/batch/
./deploy_cloud_run.sh
```

---

### `pipelines/streaming/` (Em breve)
Pipeline de processamento em tempo real.

**Planejado:**
```
streaming/
├── beam_pipeline.py          # Apache Beam pipeline
├── dataflow_deploy.sh        # Deploy no Dataflow
├── transforms/               # Transformações customizadas
└── README.md                 # Documentação
```

**O que fará:**
- Pub/Sub → Parse JSON → Window → BigQuery
- Windowing (Fixed, Sliding, Session)
- Exactly-once semantics

---

### `pipelines/airflow/` (Futuro)
Orquestração avançada com DAGs.

**Planejado:**
```
airflow/
├── dags/
│   ├── daily_batch_dag.py    # DAG batch
│   ├── quality_check_dag.py  # DAG validação
│   └── ml_pipeline_dag.py    # DAG ML
└── README.md
```

---

## 🔧 Detalhamento: scripts/

### Simuladores
- `unified_simulator.py` - Simulador principal (50 threads)
  - Frontend: Gera clickstream → Pub/Sub
  - Backend: Cria orders → Cloud SQL

### Geradores de Dados
- `generate_credit_score.py` - 12k credit scores (300-850)
- `generate_population/` - 12k personas brasileiras
- `gerador_reviews.py` - Reviews com LangChain + GPT-4

---

## ⚙️ Detalhamento: setup/

Scripts de configuração inicial (rodar UMA vez):

- `setup_cloud_db.py`
  - Cria tabelas no Cloud SQL
  - Popula com data_seeds
  - Reseta sequences

- `setup_local_db.py`
  - Cria banco SQLite
  - Popula com data_seeds
  - Para desenvolvimento local

- `seed_data.py`
  - Carrega CSVs → banco
  - Tratamento de duplicatas
  - Validação de dados

---

## 🗄️ Detalhamento: database/

Schemas SQL para diferentes ambientes:

- `init_db.sql` - PostgreSQL (Cloud SQL)
  - Normalizado 3NF
  - Foreign keys
  - Índices otimizados

- `init_sqlite.sql` - SQLite (local)
  - Mesma estrutura
  - Compatível para testes

- `loja.db` - Banco SQLite gerado
  - ~1000 customers
  - ~1441 products
  - Usado pelo simulador local

---

## 📊 Detalhamento: Dados

### `data_seeds/` (Dados Mestres)
```
customers.csv     1.000 clientes históricos
products.csv      1.441 SKUs (produto × cor × tamanho)
inventory.csv     Estoque por SKU
population.csv    12.000 personas sintéticas
sobrenomes.txt    2.000+ sobrenomes brasileiros
```

### `data_lake/raw/` (Simulação de Lake)
```
clickstream/      Eventos JSON (Page View, Click, Add to Cart)
reviews/          Reviews gerados por IA (NDJSON)
```

### `score/` (Enriquecimento)
```
credito.csv       12.000 CPFs com credit score (300-850)
```

### `bigquery/` (Configs)
```
events_schema.json    Schema da tabela clickstream
```

---

## 📖 Detalhamento: docs/

- `progresso.md` - **LEIA ESTE PRIMEIRO**
  - Histórico técnico completo
  - Decisões arquiteturais
  - Conceitos aprendidos

- `instrucoes.txt` - Metodologia de mentoria
  - Story-telling técnico
  - Pirâmide de whys/hows
  - Checklist de respostas

- `o-que-aprender.md` - Tópicos certificação
  - Mapa de conceitos
  - Links úteis

---

## 🔐 Detalhamento: Configs

### `config_cloud.env`
```bash
DB_HOST=34.9.183.224
DB_NAME=orders_db
DB_USER=postgres
DB_PASS=***
PROJECT_ID=lojaroupas
PUBSUB_TOPIC=orders-events
BUCKET_NAME=loja-raw-data
```

### `pubsubkey.json`
Service account key (JSON)
- **NUNCA commitar no git!**
- Permissões: pubsub.publisher, storage.admin, bigquery.dataEditor

### `requirements.txt`
Todas as dependências Python do projeto.

---

## 🎯 Fluxo de Trabalho Recomendado

### 1️⃣ Primeira Vez (Setup)
```bash
# 1. Instalar dependências
pip install -r requirements.txt

# 2. Configurar bancos
python3 setup/setup_local_db.py      # Local
python3 setup/setup_cloud_db.py      # Cloud

# 3. Gerar dados sintéticos
python3 scripts/generate_population/generate_population.py
python3 scripts/generate_credit_score.py
```

### 2️⃣ Desenvolvimento (Iteração)
```bash
# 1. Rodar simulador (gera dados)
python3 scripts/unified_simulator.py

# 2. Testar pipeline local
cd pipelines/batch/
python3 batch_export_to_bq.py

# 3. Deploy no GCP
./deploy_cloud_run.sh
```

### 3️⃣ Aprendizado (Certificação)
```bash
# 1. Ler documentação
cat docs/progresso.md

# 2. Implementar pipeline
cd pipelines/batch/
cat README.md  # Guia completo

# 3. Testar conceitos
# - Idempotência: rodar pipeline 2x
# - Incremental: verificar checkpoint
# - Custo: analisar uso BigQuery
```

---

## 🔄 Ciclo de Vida dos Dados

```
1. GERAÇÃO (scripts/)
   └─> unified_simulator.py
       ├─> Cloud SQL (orders, customers)
       └─> Pub/Sub (clickstream)

2. STAGING (pipelines/batch/)
   └─> batch_export_to_bq.py
       ├─> Cloud SQL → GCS (Parquet)
       └─> GCS → BigQuery (load job)

3. ANÁLISE (BigQuery)
   └─> raw.orders
   └─> raw.clickstream
   └─> (futuro) staging.* → marts.*

4. CONSUMO (BI Tools)
   └─> Looker Studio, Tableau, etc.
```

---

## ✅ Checklist de Navegação

**Quero...**

- [ ] Implementar novo pipeline → `pipelines/`
- [ ] Gerar dados de teste → `scripts/`
- [ ] Configurar ambiente → `setup/`
- [ ] Entender decisões → `docs/progresso.md`
- [ ] Ver schemas → `database/`
- [ ] Acessar dados → `data_seeds/`, `score/`
- [ ] Ler overview → `README.md` (raiz)

---

## 🎓 Mapeamento: Arquivos → Conceitos Certificação

| Arquivo | Conceito Testado |
|---------|------------------|
| `pipelines/batch/` | Serverless compute, idempotência |
| `scripts/unified_simulator.py` | ACID, concorrência, locking |
| `database/init_db.sql` | Schema design, normalização |
| `bigquery/events_schema.json` | Partitioning, clustering |
| `setup/setup_cloud_db.py` | IAM, service accounts |
| `gerador_reviews.py` | AI/ML integration, unstructured data |

---

**Pronto!** Agora você sabe onde está cada coisa e por quê. 🎯

