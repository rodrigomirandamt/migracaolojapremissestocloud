# ⚡ Quick Start - Loja Nuvem

> **Para quem quer começar AGORA!** 🚀

## 📍 Onde Estou?

Este é um **projeto de estudos** para a certificação **Google Cloud Professional Data Engineer**. Você tem aqui uma **plataforma de dados completa** para e-commerce com pipelines reais.

---

## 🎯 O Que Você Pode Fazer?

### 1️⃣ Rodar o Simulador (Gerar Dados)
```bash
python3 scripts/unified_simulator.py
```
**O que faz:** Simula 50 usuários comprando na loja simultaneamente → gera dados no Cloud SQL + Pub/Sub

---

### 2️⃣ Deploy do Pipeline Batch (Cloud Run)
```bash
cd pipelines/batch/
./deploy_cloud_run.sh
```
**O que faz:** Exporta dados do Cloud SQL → BigQuery automaticamente todo dia

---

### 3️⃣ Gerar Dados Sintéticos
```bash
# 12.000 pessoas
python3 scripts/generate_population/generate_population.py

# 12.000 credit scores
python3 scripts/generate_credit_score.py
```
**O que faz:** Cria dados realistas para testar pipelines

---

## 📚 Onde Está Cada Coisa?

| Quero... | Ir para... |
|----------|------------|
| **Entender o projeto** | [`README.md`](README.md) |
| **Ver estrutura de pastas** | [`PROJECT_STRUCTURE.md`](PROJECT_STRUCTURE.md) |
| **Implementar pipeline batch** | [`pipelines/batch/README.md`](pipelines/batch/README.md) |
| **Ver histórico técnico** | [`docs/progresso.md`](docs/progresso.md) |
| **Configurar do zero** | `setup/setup_cloud_db.py` |

---

## ⚙️ Setup Inicial (Primeira Vez)

### 1. Instalar Dependências
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configurar GCP
```bash
# Editar com suas credenciais
nano config_cloud.env

# Colocar service account key
cp ~/Downloads/your-key.json pubsubkey.json
```

### 3. Criar Bancos de Dados
```bash
# Local (SQLite - para testes)
python3 setup/setup_local_db.py

# Cloud (PostgreSQL - produção)
python3 setup/setup_cloud_db.py
```

---

## 🎓 Conceitos Aprendidos

Cada arquivo ensina algo para a certificação:

| Arquivo | Conceito |
|---------|----------|
| `pipelines/batch/` | Serverless, idempotência, Cloud Run |
| `scripts/unified_simulator.py` | ACID, concorrência, transações |
| `database/init_db.sql` | Schema design, normalização 3NF |
| `gerador_reviews.py` | IA generativa, LangChain, paralelismo |
| `setup/setup_cloud_db.py` | IAM, service accounts, security |

---

## 🐛 Problemas Comuns

### "ModuleNotFoundError"
```bash
# Ativar venv
source .venv/bin/activate
pip install -r requirements.txt
```

### "Permission denied" no GCP
- Verificar service account em `pubsubkey.json`
- Verificar roles: `storage.admin`, `bigquery.dataEditor`, `cloudsql.client`

### "Connection refused" Cloud SQL
- Verificar IP em `config_cloud.env`
- Verificar firewall: SQL aceita conexões externas?
- Testar: `psql -h IP -U postgres -d orders_db`

---

## 💡 Dica de Ouro

**Leia nesta ordem:**

1. Este arquivo (você está aqui) ✅
2. [`README.md`](README.md) - Overview geral
3. [`docs/progresso.md`](docs/progresso.md) - Histórico técnico
4. [`pipelines/batch/README.md`](pipelines/batch/README.md) - Pipeline detalhado
5. [`PROJECT_STRUCTURE.md`](PROJECT_STRUCTURE.md) - Navegação avançada

---

## 🚀 Próximos Passos

Agora que você configurou, **escolha seu caminho:**

### 🎓 Aprendizado (Certificação)
→ Leia [`docs/progresso.md`](docs/progresso.md) para entender as decisões técnicas

### 💻 Implementação (Hands-on)
→ Deploy do pipeline batch: [`pipelines/batch/`](pipelines/batch/)

### 🔬 Experimentação (Labs)
→ Rode o simulador e veja os dados fluindo em tempo real

---

**Pronto! Agora você sabe por onde começar.** 🎯

Qualquer dúvida, leia a documentação na pasta `docs/` ou os READMEs específicos.

