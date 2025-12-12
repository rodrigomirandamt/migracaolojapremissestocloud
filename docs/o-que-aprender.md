# 🚀 Projeto de Estudo: Real-Time Orders Analytics
**Preparação para Google Cloud Professional Data Engineer**

Este projeto foi desenhado para simular um cenário real de engenharia de dados, cobrindo todo o ciclo de vida do dado: ingestão, processamento em streaming, armazenamento (Data Lake/Lakehouse) e análise (Data Warehouse).

---

## 1. A História (O Problema de Negócio)

Imagine que você foi contratado como Engenheiro de Dados da **"Loja Nuvem"**, um e-commerce em rápido crescimento.

**O Cenário Atual:**
A empresa opera com um banco de dados transacional (PostgreSQL) que guarda tudo: clientes, produtos e pedidos.

**As Dores:**
1.  **Lentidão no Site:** Toda vez que o time de BI roda um relatório pesado de vendas no meio do dia, o banco de dados trava e o site fica lento para os clientes.
2.  **Cegueira de Dados:** O CEO quer saber o faturamento em *tempo real* durante a Black Friday, mas os relatórios atuais (D-1) só mostram os dados do dia anterior.
3.  **Silos de Dados:** Existem logs de acesso em arquivos JSON soltos e dados de vendas no banco, e ninguém consegue cruzar essas informações.

**Sua Missão:**
Criar uma **Plataforma de Dados Moderna** no Google Cloud que:
*   Desacople a análise da operação (para não derrubar o banco).
*   Processe vendas em tempo real (Streaming).
*   Crie um Data Lake robusto e barato para histórico.
*   Entregue dashboards rápidos no Data Warehouse.

---

## 2. Big Picture (Arquitetura da Solução)

Para resolver isso, utilizaremos a seguinte arquitetura de referência do GCP:

1.  **Fonte (OLTP):** Cloud SQL (PostgreSQL) + Script Python Gerador de Pedidos.
2.  **Ingestão (Messaging):** Pub/Sub (Buffer para desacoplar sistemas).
3.  **Processamento (Compute):** Dataflow (Apache Beam) para ler do Pub/Sub, tratar e escrever nos destinos.
4.  **Armazenamento Híbrido (Lakehouse):**
    *   **Data Lake:** Google Cloud Storage (GCS) com arquivos JSON (Raw) e tabelas Iceberg (Curated).
    *   **Camada de Acesso:** BigLake (Permite consultar arquivos no GCS usando SQL).
5.  **Analytics (Data Warehouse):** BigQuery (Tabelas nativas para alta performance).

### 🧠 Mapa Mental de Conceitos

| Conceito | No Projeto | Papel Mental (Para a prova) |
| :--- | :--- | :--- |
| **OLTP** | Cloud SQL (`orders_db`) | Registrar transações "vivas". Onde a venda acontece. |
| **Event Bus** | Pub/Sub (`orders-events`) | O "correio" rápido. Garante que nenhuma mensagem se perca entre sistemas. |
| **Streaming ETL** | Dataflow | O "cérebro" que processa dados em movimento (contínuo). |
| **Data Lake** | GCS (`gs://rt-orders...`) | Armazenamento barato, infinito e flexível (arquivos). |
| **Iceberg** | Formato de Tabela | Traz regras de banco de dados (ACID, Update, Delete) para arquivos no Lake. |
| **BigLake** | Conector/Governança | A "ponte". Permite que o BigQuery leia o Lake como se fosse uma tabela dele. |
| **Data Warehouse** | BigQuery Nativo | A "biblioteca organizada". Dados limpos, modelados e prontos para o BI. |

---

## 3. Plano de Execução (Passo a Passo)

### FASE 1: A Fundação (OLTP & Eventos)
*Foco: Gerar dados e desacoplar sistemas.*

1.  **Infraestrutura Inicial:**
    *   Criar instância **Cloud SQL** (PostgreSQL).
    *   Criar banco `orders_db` e tabelas: `customers`, `products`, `orders`, `order_items`.
    *   Criar tópico no **Pub/Sub**: `orders-events`.

2.  **Simulador de Vendas (Python):**
    *   Criar script `producer.py`.
    *   **Lógica:** A cada X segundos, cria um pedido falso.
    *   **Ação Dupla:**
        1.  Insere no Cloud SQL (simulando a aplicação real).
        2.  Publica a mensagem JSON no Pub/Sub (avisando o sistema de dados).

---

### FASE 2: Streaming Pipeline (Dataflow)
*Foco: Processamento em tempo real e Ingestão.*

1.  **Pipeline Dataflow (Apache Beam com Python):**
    *   **Input:** Ler do Pub/Sub (`ReadFromPubSub`).
    *   **Transformation:**
        *   Parse do JSON.
        *   Limpeza básica e tipagem de dados.
        *   Adição de `ingestion_timestamp`.
    *   **Outputs (Fork):**
        1.  **Caminho Quente:** Escrever direto numa tabela nativa do BigQuery (`dw_stream.orders_realtime`) para visualização imediata.
        2.  **Caminho Frio (Lake):** Escrever arquivos JSON brutos no GCS (`gs://bucket/raw/`).

---

### FASE 3: O Lakehouse Moderno (Iceberg & BigLake)
*Foco: Conceitos avançados de armazenamento e governança.*

1.  **Camada Raw (BigLake sobre JSON):**
    *   Criar uma tabela externa BigLake apontando para os JSONs sujos no GCS.
    *   *Objetivo:* Permitir um `SELECT *` rápido sobre os arquivos brutos sem precisar carregar nada.

2.  **Refinamento (Iceberg):**
    *   Criar um Job Batch (Dataflow ou Dataproc/Spark).
    *   Ler os JSONs brutos.
    *   Converter e escrever em formato **Apache Iceberg** (Parquet) no GCS.
    *   *Ganho:* Agora temos dados compactados, particionados e com suporte a transações (ACID) dentro do Lake.

3.  **Integração Final:**
    *   Registrar a tabela Iceberg como uma tabela BigLake no BigQuery.
    *   Resultado: O BigQuery lê os dados do Iceberg com alta performance, mas o armazenamento continua barato no GCS.

---

### FASE 4: Data Warehouse (Analytics)
*Foco: Modelagem Dimensional e BI.*

1.  **Modelagem Estrela:**
    *   Criar tabelas de dimensão (`dim_customer`, `dim_product`) no BigQuery.
    *   Criar tabela fato consolidada (`fact_order`).

2.  **Carga (ELT):**
    *   Usar SQL no BigQuery para popular a `fact_order` lendo da tabela Iceberg (via BigLake).
    *   Aplicar particionamento (por data) e clusterização (por cliente) para otimizar custos de query.

---

## 4. Próximos Passos (Extras)
*   **Dataplex:** Implementar regras de qualidade de dados (ex: impedir pedidos com valor negativo).
*   **Looker Studio:** Conectar no BigQuery e criar o dashboard final para o CEO.

