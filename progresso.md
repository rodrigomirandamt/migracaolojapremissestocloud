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

---

## 🗺️ Mapa do Futuro (Próximos Passos)

1.  **Ingestão Real no Google Cloud:**
    *   Subir Cloud SQL e Pub/Sub.
    *   Apontar o simulador para enviar dados reais para a nuvem.
2.  **Camada de Armazenamento (BigLake):**
    *   Criar Bucket GCS.
    *   Configurar Tabela Externa no BigQuery (BigLake) lendo os JSONs.
3.  **Processamento (Dataflow):**
    *   Ler do Pub/Sub -> Gravar no BigQuery (Streaming Insert).
4.  **Governança (Dataplex):**
    *   Catalogar os dados.
    *   Monitorar qualidade (ex: garantir que todo pedido tem um `customer_id` válido).

---

## 🛠️ Comandos Úteis

**Preparar o Banco Local (SQLite):**
```bash
python3 scripts/setup_local_db.py
```

**Rodar o Simulador Unificado (ACID + Clickstream):**
```bash
python3 scripts/unified_simulator.py
```

**Ver os logs gerados (Clickstream):**
```bash
tail -f data_lake/raw/clickstream/events.json
```

**Gerar Reviews com IA:**
```bash
source .venv/bin/activate
python3 scripts/gerador_reviews.py
```

**Inspecionar pedidos e estoque no SQLite (exemplo):**
```bash
sqlite3 database/loja.db "SELECT order_id, status, total_amount FROM orders ORDER BY order_id DESC LIMIT 10;"
```