# 🚀 Projeto Loja Nuvem: Arquitetura de Dados em Tempo Real


Este documento registra a evolução da construção da Plataforma de Dados Moderna para a "Loja Nuvem".

## 🏗️ O Que Já Construímos

### 1. Fundação e Dados Mestres
*   **Catálogo de Produtos (`products.csv`):** Refatorado para trabalhar com **SKUs** (Produto + Cor + Tamanho). Cada linha é um item único de estoque.
*   **Inventário (`inventory.csv`):** Alinhado com os SKUs.
*   **Banco de Dados OLTP Cloud (`init_db.sql`):**
    *   Schema 3NF (Normalizado).
    *   Tabelas `products`, `customers`, `orders`, `order_items`.
    *   Preparado para Cloud SQL (PostgreSQL).
*   **Banco de Dados OLTP Local (`init_sqlite.sql` + `loja.db`):**
    *   Versão equivalente em SQLite para simulação local.
    *   Tabelas populadas a partir dos arquivos de seed (`customers.csv`, `products.csv`, `inventory.csv`) via `scripts/setup_local_db.py`.

### 2. Gerador de Carga Unificado (`unified_simulator.py`)
Criamos um simulador Python avançado que atua como o **Frontend (Google Analytics-like)** e o **Backend (ERP/OMS)** da loja simultaneamente.
*   **Frontend (Clickstream):**
    *   Gera eventos de navegação ricos (Page Views, Clicks, Filtros de Cor/Tamanho).
    *   Modelo mental de "Sessão" e "Máquina de Estados" (Home -> Categoria -> Produto -> Carrinho).
    *   Output: Arquivos JSON (NDJSON) locais simulando ingestão no GCS.
*   **Backend (Transacional / ERP):**
    *   Conectado ao banco local SQLite (`database/loja.db`), usando o schema de `init_sqlite.sql`.
    *   Processa pedidos dentro de **transações** reais (ACID) e baixa estoque em `inventory`.
    *   Implementa fluxo de pagamento assíncrono:
        *   Cria pedido com status **`AWAITING_PAYMENT`** e **reserva** o estoque.
        *   Simula o gateway de pagamento, atualizando para **`PAID`** (sucesso) ou **`CANCELLED`** (falha com estorno do estoque).
*   **Concorrência (Multi-thread):**
    *   Várias sessões de usuário (`UserSession`) rodam em paralelo (threads), cada uma com sua conexão própria ao banco.
    *   Isso permite simular disputas de estoque e treinar conceitos de **concorrência** e **isolamento de transações**.
*   **Clientes:**
    *   Usa a base de clientes de `customers.csv` e gera novos clientes sintéticos, com **cidade/estado** realistas, respeitando unicidade de e-mail/CPF no banco.
*   **Destaque:** O simulador é "SKU Aware". O cliente navega pelo Modelo (Vitrine) mas compra o SKU específico, mantendo consistência entre clickstream e vendas.

### 4. Gerador de Reviews com IA Generativa (`gerador_reviews.py`)
Criamos um pipeline moderno que enriquece os dados transacionais com conteúdo gerado por IA (LLM).
*   **Pipeline de Geração:**
    *   Lê pedidos `PAID` do banco de dados (SQLite local ou Cloud SQL).
    *   Identifica produtos comprados que ainda não têm avaliação.
    *   Utiliza **LangChain + OpenAI (GPT-4o)** para gerar reviews sintéticos realistas.
*   **Paralelismo com Runnables:**
    *   Implementa o padrão `Runnable.batch()` do LangChain para disparar requisições em paralelo, maximizando o throughput sem complexidade de threads manual.
    *   O LLM recebe personas dinâmicas (Nome, Cidade, Produto) e parâmetros de sentimento/estilo para variar o texto.
*   **Arquitetura "Lake-First":**
    *   Não escreve de volta no banco transacional (OLTP) para evitar lock/concorrência.
    *   Salva os reviews diretamente no Data Lake (`data_lake/raw/reviews/reviews.json`) como NDJSON.
    *   Mantém controle de estado local (`processed_ids.json`) para evitar processamento duplicado (idempotência).

### 5. Arquitetura de Dados (Decisões de Design)
*   **Event Sourcing:** O Clickstream não é tabular, é um log de eventos JSON.
*   **Schema Evolution:** JSON permite campos flexíveis (ex: `price` só existe em eventos de transação).
*   **Lakehouse:**
    *   Dados Transacionais -> Cloud SQL (Alta consistência).
    *   Dados de Eventos -> GCS (Baixo custo, Alta escala).
    *   Integração Futura -> BigLake (Unificar tudo via SQL).

### 6. Infraestrutura Cloud (Google Cloud Platform)
*   **Cloud SQL (PostgreSQL 17):**
    *   Instância: `caixa-registradora`
    *   IP Público: `34.9.183.224`
    *   Database: `orders_db`
    *   Conectado ao simulador via `config_cloud.env`
    *   **Fix Crítico:** Implementado reset de sequências SERIAL após COPY com IDs explícitos (evita `UniqueViolation` no `customer_id`)
*   **Pub/Sub:**
    *   Tópico: `orders-events`
    *   Autenticação via Service Account (`pubsubkey.json`)
    *   Recebendo eventos de clickstream em tempo real (50 threads simultâneas)
*   **BigQuery:**
    *   Dataset: `raw` (camada de dados brutos)
    *   Tabela: `clickstream` (pronta para receber dados do Pub/Sub via Dataflow)
    *   Estrutura preparada para Lakehouse multi-fonte

### 7. Gerador de População e Enriquecimento (`generate_population.py`)
*   **População Sintética (`population.csv`):**
    *   12.000 pessoas com nome, email, telefone, CPF, cidade e estado
    *   Nomes realistas (103k+ primeiro nomes, 2k+ sobrenomes)
    *   20% de duplicatas intencionais (simula clientes recorrentes)
    *   Diversidade geográfica (8 estados brasileiros)
*   **Dados de Enriquecimento (`score/credito.csv`):**
    *   Credit Score por CPF (300-850, padrão FICO/Serasa)
    *   Idade calculada (18-80 anos)
    *   Score correlacionado com idade + variância aleatória
    *   Categorização: Muito Baixo, Baixo, Médio, Bom, Excelente
    *   **Uso futuro:** Join no Dataflow para análise de risco e segmentação

### 8. Simulador Cloud-Native (`unified_simulator.py` v2.0)
**Melhorias de Performance e Realismo:**
*   **Throughput:** 50 threads simultâneas (aumento de 10x)
*   **Latência:** Delays reduzidos para 20-200ms (simula bots rápidos)
*   **Lógica de Clientes (50/50):**
    *   50% logins de clientes históricos (`customers.csv`)
    *   50% cadastros novos da população (`population.csv`)
    *   Fallback inteligente: se CPF/email já existe, reutiliza ID (evita abandono)
*   **Logs Detalhados:**
    *   `✅ Cliente X cadastrado com ID Y` (novos cadastros)
    *   `🔄 CPF/Email já existe. Usando ID Z` (reutilização)
    *   `👤 Login: Cliente #N (Recorrente)` (clientes históricos)
    *   `🆕 Cadastro: Nome (Novo - População)` (novos da população)
*   **Volume de Dados:** Gerando centenas de transações/minuto para o Cloud SQL e Pub/Sub

### 9. Pipeline Batch: Cloud SQL → BigQuery (`pipelines/batch/`)
Implementamos o primeiro pipeline de dados completo usando arquitetura serverless.
*   **Arquitetura em 3 Etapas:**
    *   **Export:** Cloud SQL → Parquet comprimido (60-75% menor que CSV)
    *   **Staging:** Upload para Cloud Storage (auditoria + reprocessamento)
    *   **Load:** BigQuery load job (10-100x mais rápido que inserts manuais)
*   **Cloud Run (Serverless):**
    *   Container Docker com Python 3.11
    *   Escala automático 0→1→0 (paga só quando executa)
    *   Service Account com IAM roles mínimas (least privilege)
    *   Variáveis de ambiente para configs (sem hardcode)
*   **Query Incremental:**
    *   `WHERE updated_at > checkpoint` (processa só dados novos)
    *   Índice em `updated_at` para performance
    *   Evita full table scan que travaria o banco
*   **Idempotência (Checkpointing):**
    *   Checkpoint salvo no GCS (`gs://bucket/checkpoints/last_export.txt`)
    *   Permite reruns sem duplicatas
    *   Rodar 10x = mesmo resultado de rodar 1x
*   **Formato Parquet:**
    *   Columnar storage (BigQuery lê só colunas usadas)
    *   Compressão Snappy (reduz custos de storage + transfer)
    *   Schema embutido (evita erros de casting)
*   **BigQuery Tables:**
    *   `raw.orders` - Particionado por `order_date` (reduz custo de queries)
    *   `raw.order_items` - Clustering por `order_id` e `product_id` (joins rápidos)
*   **Custo Estimado:** $3-6/mês (vs $30+ com VM tradicional)

### 10. Reorganização do Projeto (Estrutura Profissional)
Refatoramos toda a estrutura de pastas para organização enterprise-grade:
*   **`pipelines/`** - Todos os pipelines separados por tipo
    *   `batch/` - Pipeline batch completo (Dockerfile, deploy, docs)
    *   `streaming/` - (próximo: Dataflow)
    *   `airflow/` - (futuro: DAGs Composer)
*   **`setup/`** - Scripts de configuração inicial (setup_*.py, seed_data.py)
*   **`docs/`** - Documentação centralizada (progresso.md, instrucoes.txt)
*   **`scripts/`** - Geradores e simuladores (unified_simulator.py, gerador_reviews.py)
*   **Documentação Completa:**
    *   `README.md` - Overview geral do projeto
    *   `PROJECT_STRUCTURE.md` - Guia visual de navegação
    *   `pipelines/batch/README.md` - Documentação detalhada do pipeline batch
    *   `.gitignore` - Proteção de secrets e dados sensíveis

---

## 🗺️ Mapa do Futuro (Próximos Passos)

### **FASE ATUAL: Versão 1 - Pipeline Batch Completo**
1.  ✅ Infraestrutura Cloud configurada (Cloud SQL, Pub/Sub, BigQuery)
2.  ✅ Dados de enriquecimento gerados (credit score)
3.  ✅ **CONCLUÍDO:** Pipeline Batch Cloud SQL → BigQuery
    *   Cloud Run serverless (deploy via script)
    *   Export incremental com checkpointing
    *   Formato Parquet otimizado
    *   Tabelas particionadas e clusterizadas
    *   Documentação completa em `pipelines/batch/README.md`
4.  🔄 **PRÓXIMO:** Pipeline Dataflow Pub/Sub → BigQuery
    *   Apache Beam com Python
    *   Parse JSON → Schema estruturado
    *   Streaming inserts no BigQuery `raw.clickstream`
    *   Teste local (DirectRunner) antes do deploy

### **Versão 2 - Transformações Intermediárias**
4.  **Windowing por Sessão:**
    *   Agregar eventos por `session_id` (métricas: duração, conversão, abandono)
5.  **Particionamento Temporal:**
    *   Particionar `raw.clickstream` por `event_timestamp` (reduz custo de queries)
6.  **Backup em GCS:**
    *   Escrita dupla: BigQuery + Cloud Storage (auditoria, reprocessamento)

### **Versão 3 - Enriquecimento Avançado**
7.  **CDC do Cloud SQL:**
    *   Replicar `orders`, `customers`, `products` para BigQuery via Datastream ou Dataflow
8.  **Joins Multi-Fonte:**
    *   Clickstream + Orders + Credit Score → Tabela enriquecida
9.  **Agregações em Tempo Real:**
    *   Métricas de sessão, funil de conversão, análise de risco
10. **Camada de Transformação (dbt/Dataform):**
    *   Orquestração de transformações SQL (staging → marts)
11. **Governança (Dataplex):**
    *   Catalogação, linhagem de dados, monitoramento de qualidade

---

## 🛠️ Comandos Úteis

**Preparar o Banco Local (SQLite):**
```bash
python3 scripts/setup_local_db.py
```

**Rodar o Simulador Cloud (50 threads, Cloud SQL + Pub/Sub):**
```bash
python3 scripts/unified_simulator.py
```

**Gerar População Sintética:**
```bash
python3 scripts/generate_population/generate_population.py
```

**Gerar Dados de Credit Score:**
```bash
python3 scripts/generate_credit_score.py
```

**Gerar Reviews com IA:**
```bash
source .venv/bin/activate
python3 scripts/gerador_reviews.py
```

**Configurar Cloud SQL (resetar sequências após seed):**
```bash
python3 scripts/setup_cloud_db.py
```

**Inspecionar dados no Cloud SQL (via psql):**
```bash
psql -h 34.9.183.224 -U postgres -d orders_db -c "SELECT order_id, status, total_amount FROM orders ORDER BY order_id DESC LIMIT 10;"
```

**Verificar mensagens no Pub/Sub (via gcloud):**
```bash
gcloud pubsub topics publish orders-events --message='{"test": "ping"}'
gcloud pubsub subscriptions pull orders-events-sub --limit=5
```