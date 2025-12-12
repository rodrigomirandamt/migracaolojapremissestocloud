# 📝 Changelog - Loja Nuvem

Histórico de mudanças significativas no projeto.

---

## [v1.1.0] - 2024-12-12 - Reorganização Profissional

### ✨ Novo
- **Estrutura de pastas enterprise-grade**
  - `pipelines/` - Todos os pipelines separados por tipo
  - `setup/` - Scripts de configuração inicial
  - `docs/` - Documentação centralizada

- **Pipeline Batch Completo** (`pipelines/batch/`)
  - Export incremental Cloud SQL → BigQuery
  - Deploy automatizado via Cloud Run
  - Documentação completa com conceitos da certificação
  - Scripts: `batch_export_to_bq.py`, `deploy_cloud_run.sh`
  - Dockerfile otimizado

- **Documentação Expandida**
  - `README.md` - Overview geral atualizado
  - `PROJECT_STRUCTURE.md` - Guia visual de navegação
  - `QUICKSTART.md` - Início rápido para novos usuários
  - `pipelines/batch/README.md` - Documentação técnica do pipeline
  - `.gitignore` - Proteção de secrets

### 🔄 Movido
- `Dockerfile` → `pipelines/batch/`
- `.dockerignore` → `pipelines/batch/`
- `scripts/batch_export_to_bq.py` → `pipelines/batch/`
- `scripts/deploy_cloud_run.sh` → `pipelines/batch/`
- `scripts/setup_*.py` → `setup/`
- `scripts/seed_data.py` → `setup/`
- `fix_sequence.sql` → `setup/`
- `instrucoes.txt` → `docs/`
- `progresso.md` → `docs/`
- `o-que-aprender.md` → `docs/`

### 📚 Estrutura Final
```
loja/
├── pipelines/          # Pipelines organizados
│   ├── batch/         # ✅ Implementado
│   ├── streaming/     # 🔄 Em breve
│   └── airflow/       # 🔄 Planejado
├── setup/             # Configuração inicial
├── scripts/           # Geradores e simuladores
├── docs/              # Toda documentação
├── database/          # Schemas SQL
├── data_seeds/        # CSVs mestres
├── data_lake/         # Simulação de lake
├── score/             # Enriquecimento
└── bigquery/          # Configs BigQuery
```

### 🎓 Conceitos Adicionados
- Idempotência com checkpointing em GCS
- Query incremental otimizada
- Formato Parquet (compressão + performance)
- Serverless compute (Cloud Run)
- IAM best practices (least privilege)
- Particionamento e clustering no BigQuery

---

## [v1.0.0] - 2024-12-10 - Base Sólida

### ✨ Implementado
- Infraestrutura Cloud completa (Cloud SQL, Pub/Sub, BigQuery)
- Simulador unificado (50 threads, ~300 tx/min)
- Gerador de população sintética (12k personas)
- Gerador de credit scores (300-850)
- Gerador de reviews com IA (LangChain + GPT-4)
- Schemas SQL normalizados (3NF)
- Data seeds (customers, products, inventory)

### 🏗️ Arquitetura
- OLTP: Cloud SQL (PostgreSQL)
- Messaging: Pub/Sub
- Analytics: BigQuery
- Storage: Cloud Storage (simulado localmente)

---

## Versionamento

Formato baseado em [Keep a Changelog](https://keepachangelog.com/)

- **[Major.Minor.Patch]**
  - Major: Mudanças incompatíveis (breaking changes)
  - Minor: Novas funcionalidades (backward compatible)
  - Patch: Bug fixes

---

## Próximas Versões

### [v1.2.0] - Pipeline Streaming (Planejado)
- [ ] Apache Beam pipeline (Pub/Sub → BigQuery)
- [ ] Windowing (Fixed, Sliding, Session)
- [ ] Exactly-once semantics
- [ ] Deploy no Dataflow

### [v1.3.0] - CDC com Datastream (Planejado)
- [ ] Configuração Datastream
- [ ] Replicação near real-time
- [ ] Schema evolution handling

### [v2.0.0] - Orquestração Airflow (Planejado)
- [ ] Cloud Composer environment
- [ ] DAGs de produção
- [ ] Monitoring e alertas
- [ ] Data quality checks

