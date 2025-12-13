# ✅ Pipeline Batch CORRIGIDO - Resumo das Mudanças

## 🔍 Diagnóstico: O Que Estava Errado?

### 1. **Problema Principal: Cloud Run Esperava HTTP Server**
- ❌ Script executava e terminava imediatamente
- ❌ Cloud Run não conseguia manter o container rodando
- ❌ Erro: "Container failed to start"

**Por quê?**
Cloud Run é **serverless HTTP**, não um cron job. Ele precisa de um servidor que:
1. Inicie na porta especificada (PORT env var)
2. Responda requisições HTTP
3. Continue rodando até ser desligado

### 2. **Arquivos Duplicados e Confusos**
```
❌ ANTES (Bagunçado):
loja/
├── Dockerfile                         # Qual usar?
├── scripts/
│   ├── batch_export_to_bq.py         # Qual usar?
│   ├── deploy_cloud_run.sh           # Qual usar?
│   └── BATCH_PIPELINE_README.md      # Duplicado
└── pipelines/batch/
    ├── Dockerfile                     # Qual usar?
    ├── batch_export_to_bq.py         # Qual usar?
    └── deploy_cloud_run.sh           # Qual usar?
```

### 3. **Deploy Script com Caminhos Errados**
- Fazia `cd ../..` confuso
- Não validava arquivos antes do build
- Dockerfile da raiz vs pipelines/batch/ inconsistentes

---

## ✅ Solução Implementada

### 1. **Adicionado Flask HTTP Server**

**Arquivo:** `pipelines/batch/batch_export_to_bq.py`

```python
from flask import Flask, request, jsonify

app = Flask(__name__)

@app.route("/", methods=["GET", "POST"])
def handle_request():
    if request.method == "GET":
        return jsonify({"status": "healthy"})
    
    # POST: executar pipeline
    result = run_pipeline()
    return jsonify(result), 200

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
```

**Conceito (Certificação):**
- Cloud Run = HTTP-based serverless
- GET = healthcheck (Cloud Run pinga periodicamente)
- POST = trigger do pipeline (Cloud Scheduler envia)

### 2. **Arquitetura Limpa (Uma Única Versão)**

```
✅ DEPOIS (Limpo):
loja/
├── .gcloudignore              # Novo: ignora arquivos no build
├── pipelines/batch/           # ← ÚNICA LOCALIZAÇÃO
│   ├── batch_export_to_bq.py
│   ├── Dockerfile
│   ├── deploy_cloud_run.sh
│   ├── test_local.sh          # Novo: testa localmente
│   ├── README.md
│   ├── TROUBLESHOOTING.md     # Novo: guia de debug
│   └── FIXED_SUMMARY.md       # Este arquivo
```

**Arquivos removidos:**
- ❌ `scripts/batch_export_to_bq.py`
- ❌ `scripts/deploy_cloud_run.sh`
- ❌ `scripts/BATCH_PIPELINE_README.md`
- ❌ `Dockerfile` (raiz)

### 3. **Deploy Script Melhorado**

**Arquivo:** `pipelines/batch/deploy_cloud_run.sh`

```bash
# Navega para raiz de forma robusta
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR/../.."

# Valida arquivos antes do deploy
if [ ! -f "pipelines/batch/Dockerfile" ]; then
    echo "❌ Erro: Dockerfile não encontrado"
    exit 1
fi

# Deploy com flag correta
gcloud run deploy etl-batch-orders \
  --source . \
  --allow-unauthenticated \  # Para testes (remover em prod)
  ...
```

### 4. **Dockerfile Atualizado**

**Arquivo:** `pipelines/batch/Dockerfile`

```dockerfile
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1
ENV PORT=8080  # Novo: porta padrão

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY pipelines/batch/batch_export_to_bq.py .

EXPOSE 8080  # Novo: expõe porta

CMD ["python", "batch_export_to_bq.py"]
```

### 5. **Dependências Atualizadas**

**Arquivo:** `requirements.txt`

```
Flask==3.1.0  # ← NOVO
psycopg2-binary==2.9.11
google-cloud-storage==3.1.1
google-cloud-bigquery==3.38.0
pandas==2.3.3
pyarrow==22.0.0
```

---

## 🧪 Como Testar

### Teste 1: Local (Antes do Deploy)

```bash
cd pipelines/batch/
./test_local.sh
```

**Em outro terminal:**
```bash
# Healthcheck
curl http://localhost:8080/health

# Executar pipeline
curl -X POST http://localhost:8080

# Ver resposta JSON
curl -X POST http://localhost:8080 | jq
```

### Teste 2: Deploy no Cloud Run

```bash
cd pipelines/batch/
./deploy_cloud_run.sh
```

**Após deploy:**
```bash
# Pegar URL do serviço
SERVICE_URL=$(gcloud run services describe etl-batch-orders \
  --region=us-central1 \
  --format='value(status.url)')

# Healthcheck
curl $SERVICE_URL/health

# Executar pipeline
curl -X POST $SERVICE_URL

# Ver logs
gcloud run services logs read etl-batch-orders \
  --region=us-central1 \
  --limit=100
```

### Teste 3: Verificar Dados no BigQuery

```sql
-- Total de registros
SELECT COUNT(*) FROM `lojaroupas.raw.orders`;

-- Últimos 10 registros
SELECT * FROM `lojaroupas.raw.orders` 
ORDER BY updated_at DESC 
LIMIT 10;
```

---

## 📚 Conceitos Aprendidos (Certificação)

### 1. Cloud Run vs Cloud Functions vs Compute Engine

| Serviço | Timeout | Custo | Quando Usar |
|---------|---------|-------|-------------|
| Cloud Functions | 9min | $ | Scripts simples < 9min |
| **Cloud Run** | **60min** | **$$** | **ETL batch (nossa escolha)** |
| Compute Engine | ∞ | $$$ | Workloads 24/7 |

**Por que Cloud Run?**
- ✅ Timeout de 1h (suficiente para ETL)
- ✅ Escala 0→1→0 (serverless)
- ✅ HTTP-based (integra com Scheduler)
- ✅ Container flexível (qualquer linguagem)

### 2. Por Que Flask e Não Script Simples?

❌ **Script:**
```python
def main():
    run_pipeline()

if __name__ == "__main__":
    main()  # Executa e termina
```
- Termina imediatamente
- Cloud Run não consegue fazer healthcheck
- Sem endpoint para Cloud Scheduler

✅ **Flask Server:**
```python
@app.route("/", methods=["GET", "POST"])
def handle_request():
    if request.method == "GET":
        return {"status": "healthy"}  # Healthcheck
    
    result = run_pipeline()  # POST = executa
    return result
```
- Continua rodando
- Responde healthchecks (GET)
- Recebe triggers (POST)

### 3. Cloud Scheduler + Cloud Run (Pattern)

```
Cloud Scheduler (Cron)
        │
        │ POST (OIDC token)
        ▼
Cloud Run (HTTP Server)
        │
        │ run_pipeline()
        ▼
   Pipeline ETL
```

**Autenticação:**
- Dev: `--allow-unauthenticated` (qualquer um pode chamar)
- Prod: OIDC token (só Cloud Scheduler com SA correto)

### 4. Idempotência com Checkpoint

```python
# Busca último checkpoint
last_date = get_last_checkpoint()  # gs://bucket/checkpoints/last_export.txt

# Query incremental
SELECT * FROM orders WHERE updated_at > '{last_date}'

# Salva novo checkpoint
save_checkpoint(new_date)
```

**Por que importante?**
- Executar 10x = mesmo resultado de 1x
- Retry automático se falhar
- Não duplica dados no BigQuery

### 5. Staging Area (GCS)

```
Cloud SQL → Parquet → GCS → BigQuery
                      ↑
                   staging
```

**Por que não direto?**
- ❌ Insert direto = lento (row-by-row)
- ✅ Load job (Parquet) = 10-100x mais rápido
- ✅ Auditoria (arquivo fica no GCS)
- ✅ Reprocessamento (rerun load job)

---

## 🎯 Próximos Passos

### Produção
1. **Remover `--allow-unauthenticated`**
   ```bash
   gcloud run deploy etl-batch-orders --no-allow-unauthenticated ...
   ```

2. **Configurar Cloud Scheduler com OIDC**
   ```bash
   gcloud scheduler jobs create http daily-orders-export \
     --uri="$SERVICE_URL" \
     --http-method=POST \
     --oidc-service-account-email=etl-batch-runner@PROJECT.iam.gserviceaccount.com
   ```

3. **Adicionar alertas**
   - Email se pipeline falhar
   - Slack notification (opcional)

### Melhorias Futuras
- [ ] Data quality checks (Dataplex)
- [ ] Schema validation
- [ ] Dead letter queue (falhas)
- [ ] Metrics export (Cloud Monitoring)

---

## 📖 Documentação Adicional

- [README.md](README.md) - Guia completo do pipeline
- [TROUBLESHOOTING.md](TROUBLESHOOTING.md) - Debug de problemas
- [../../docs/progresso.md](../../docs/progresso.md) - Histórico técnico
- [../../CHANGELOG.md](../../CHANGELOG.md) - Todas as mudanças

---

## ✅ Checklist de Validação

- [x] Flask server adicionado
- [x] Dockerfile corrigido
- [x] Deploy script atualizado
- [x] Arquivos duplicados removidos
- [x] `.gcloudignore` criado
- [x] Script de teste local (`test_local.sh`)
- [x] Documentação atualizada
- [x] CHANGELOG atualizado
- [x] Guia de troubleshooting criado

**Status:** ✅ PRONTO PARA DEPLOY

---

**Autor:** Rodrigo Miranda  
**Data:** 2024-12-12  
**Versão:** v1.1.1


