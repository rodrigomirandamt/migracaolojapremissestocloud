# Loja Nuvem: Modern Data Platform

A cloud-native e-commerce data platform simulating real-world data engineering scenarios for **Google Cloud Professional Data Engineer Certification** preparation.

## Architecture Overview

```
Simulador (Local)
    ├─→ Pub/Sub (Clickstream Events) ─→ Dataflow ─→ BigQuery (Lakehouse)
    └─→ Cloud SQL (Transactional OLTP) ────────────→ BigQuery (CDC)
```

## Project Structure

### Data Seeds & Generation
- `data_seeds/`: Master data CSVs
  - `customers.csv`: 1,000 historical customers
  - `products.csv`: 1,441 SKUs (product × color × size)
  - `inventory.csv`: Stock levels per SKU
  - `population.csv`: 12,000 synthetic personas for new customers
- `score/`: Enrichment data
  - `credito.csv`: Credit scores (300-850) + age + demographics

### Cloud Infrastructure
- `database/`: SQL schemas for PostgreSQL and SQLite
  - `init_db.sql`: Cloud SQL schema (3NF normalized)
  - `init_sqlite.sql`: Local SQLite equivalent
- `config_cloud.env`: GCP configuration (Cloud SQL, Pub/Sub, BigQuery)
- `pubsubkey.json`: Service Account credentials (gitignored)

### Scripts & Simulators
- `scripts/`:
  - `unified_simulator.py`: **Main simulator** (50 concurrent threads)
    - Frontend: Clickstream events → Pub/Sub
    - Backend: ACID transactions → Cloud SQL
  - `generate_population/`: Synthetic data generator (103k names, 2k surnames)
  - `generate_credit_score.py`: Credit score enrichment engine
  - `setup_cloud_db.py`: Cloud SQL setup + sequence reset fix
  - `gerador_reviews.py`: AI-powered review generator (LangChain + GPT-4)

## Quick Start

### Prerequisites
```bash
# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure GCP credentials
cp config_cloud.env.example config_cloud.env  # Edit with your values
# Place service account key as pubsubkey.json
```

### 1. Generate Synthetic Data
```bash
# Population (12k personas)
python3 scripts/generate_population/generate_population.py

# Credit scores
python3 scripts/generate_credit_score.py
```

### 2. Setup Cloud Infrastructure
```bash
# Cloud SQL + sequences fix
python3 scripts/setup_cloud_db.py

# BigQuery (via console)
# - Create dataset: raw
# - Create table: clickstream
```

### 3. Run Simulator (Generates ~300 transactions/min)
```bash
python3 scripts/unified_simulator.py
```

**What it does:**
- 50 concurrent user sessions
- 50/50 split: returning customers vs new signups
- Real ACID transactions in Cloud SQL (with pessimistic locking)
- Clickstream events published to Pub/Sub
- Simulates payment gateway (90% success rate)

## Key Learning Concepts (For GCP Certification)

### Databases & Transactions
- ✅ ACID properties (PostgreSQL)
- ✅ Pessimistic locking (`FOR UPDATE`)
- ✅ Concurrency control (50 threads = 50 connections)
- ✅ SERIAL sequence management after bulk inserts

### Streaming & Pub/Sub
- ✅ Publisher/Subscriber pattern
- ✅ Service Account authentication
- ✅ Message throughput optimization

### Data Architecture
- ✅ OLTP vs OLAP separation
- ✅ Event Sourcing (clickstream)
- ✅ Lakehouse architecture (Cloud SQL + BigQuery + GCS)
- ✅ Data enrichment pipelines (credit score joins)

### Coming Next
- 🔄 Apache Beam / Dataflow pipeline
- 🔄 BigQuery partitioning & clustering
- 🔄 Datastream (CDC from Cloud SQL)
- 🔄 dbt/Dataform transformations
- 🔄 Dataplex governance

## Documentation

- **[progresso.md](progresso.md)**: Detailed technical progress log (Portuguese)
- **[fix_sequence.sql](fix_sequence.sql)**: SQL to fix SERIAL sequences

## Project Goal

This is a **learning laboratory** for the **Google Cloud Professional Data Engineer** certification. Every design decision is intentional to cover exam topics:
- Streaming vs Batch
- Dataflow vs Dataproc
- BigQuery optimization
- Cloud SQL best practices
- Data governance & security
