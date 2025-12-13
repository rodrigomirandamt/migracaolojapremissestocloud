# 🐛 Troubleshooting - Pipeline Batch

## Problema: "Container failed to start" no Cloud Run

### Sintoma
```
ERROR: (gcloud.run.deploy) Container failed to start. Failed to start and then listen on the port defined by the PORT environment variable.
```

### Causa
O script Python executa e **termina imediatamente**. Cloud Run espera um **servidor HTTP** que continue rodando e respondendo requisições.

### Solução ✅
Pipeline agora usa **Flask server**:
- GET `/` → Healthcheck
- POST `/` → Executa pipeline

---

## Problema: "No such file or directory" no build

### Sintoma
```
COPY pipelines/batch/batch_export_to_bq.py .
ERROR: failed to compute cache key: "/pipelines/batch/batch_export_to_bq.py" not found
```

### Causa
Dockerfile está copiando de caminho errado ou `gcloud run deploy --source` está no diretório incorreto.

### Solução ✅
1. **Dockerfile em `pipelines/batch/Dockerfile`** copia: `COPY pipelines/batch/batch_export_to_bq.py .`
2. **Deploy script** faz `cd` para raiz do projeto antes do `gcloud run deploy --source .`
3. **`.gcloudignore`** evita enviar arquivos desnecessários

---

## Problema: Arquivos duplicados causando confusão

### Sintoma
- `Dockerfile` na raiz **E** em `pipelines/batch/`
- `batch_export_to_bq.py` em `scripts/` **E** em `pipelines/batch/`
- Qual versão está sendo usada no deploy?

### Solução ✅
**Arquitetura limpa:**
```
loja/
├── pipelines/batch/           ← ÚNICA VERSÃO
│   ├── Dockerfile
│   ├── batch_export_to_bq.py
│   ├── deploy_cloud_run.sh
│   └── README.md
```

Arquivos removidos:
- ❌ `scripts/batch_export_to_bq.py`
- ❌ `scripts/deploy_cloud_run.sh`
- ❌ `Dockerfile` (raiz)

---

## Problema: "Permission denied" no Cloud Run

### Sintoma
```
Error 403: The caller does not have permission
```

### Causa
Service account sem roles necessários.

### Solução ✅
Service account precisa de:
```bash
gcloud projects add-iam-policy-binding PROJECT_ID \
  --member="serviceAccount:etl-batch-runner@PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/cloudsql.client"

gcloud projects add-iam-policy-binding PROJECT_ID \
  --member="serviceAccount:etl-batch-runner@PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/storage.objectAdmin"

gcloud projects add-iam-policy-binding PROJECT_ID \
  --member="serviceAccount:etl-batch-runner@PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/bigquery.dataEditor"

gcloud projects add-iam-policy-binding PROJECT_ID \
  --member="serviceAccount:etl-batch-runner@PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/bigquery.jobUser"
```

---

## Problema: Cloud Run não aceita requisições

### Sintoma
```
Error: Forbidden
Your client does not have permission to get URL / from this server.
```

### Causa
Service deployed com `--no-allow-unauthenticated` mas sem configurar OIDC token.

### Solução ✅

**Para testes (development):**
```bash
gcloud run deploy etl-batch-orders \
  --allow-unauthenticated \
  ...
```

**Para produção:**
```bash
# Deploy sem autenticação pública
gcloud run deploy etl-batch-orders \
  --no-allow-unauthenticated \
  ...

# Cloud Scheduler com OIDC token
gcloud scheduler jobs create http daily-orders-export \
  --uri="https://etl-batch-orders-xxx.run.app" \
  --http-method=POST \
  --oidc-service-account-email=etl-batch-runner@PROJECT.iam.gserviceaccount.com
```

---

## Problema: Pipeline executa mas não carrega dados

### Sintoma
Logs mostram "✅ Pipeline concluído" mas BigQuery continua vazio.

### Diagnóstico
1. **Verificar checkpoint:**
   ```bash
   gsutil cat gs://BUCKET/checkpoints/last_export.txt
   ```
   - Se data é futura, nenhum dado será processado

2. **Verificar se há dados novos no Cloud SQL:**
   ```sql
   SELECT COUNT(*) FROM orders WHERE updated_at > '2024-12-12 00:00:00';
   ```

3. **Verificar se arquivos foram criados no GCS:**
   ```bash
   gsutil ls -lh gs://BUCKET/orders/
   ```

4. **Verificar logs do BigQuery load job:**
   ```bash
   gcloud run services logs read etl-batch-orders --region=us-central1 | grep "Load completo"
   ```

### Solução ✅
- **Reset checkpoint** (se necessário):
  ```bash
  gsutil rm gs://BUCKET/checkpoints/last_export.txt
  ```
  Próxima execução buscará últimos 7 dias (default)

---

## Problema: Build muito lento (>5 minutos)

### Causa
Cloud Build está enviando arquivos desnecessários (data_seeds, docs, etc).

### Solução ✅
Arquivo `.gcloudignore` criado na raiz:
```
.git
.venv/
data_lake/
data_seeds/
docs/
*.db
```

---

## Problema: "Connection refused" ao Cloud SQL

### Sintoma
```
psycopg2.OperationalError: could not connect to server: Connection refused
```

### Diagnóstico
```bash
# Testar conexão manualmente
psql -h DB_HOST -U postgres -d orders_db -c "SELECT 1;"
```

### Soluções ✅
1. **IP correto?** Verificar em `config_cloud.env`
2. **Cloud SQL aceita conexões externas?**
   - Console → SQL → Connections → Public IP → Autorizar rede
3. **Senha correta?** Verificar `CLOUD_SQL_PASS`

---

## Como Debugar Localmente

```bash
cd pipelines/batch/
./test_local.sh
```

Isso roda o Flask server localmente. Em outro terminal:

```bash
# Healthcheck
curl http://localhost:8080/health

# Executar pipeline (olhe os logs no terminal do servidor)
curl -X POST http://localhost:8080
```

**Vantagens:**
- Vê erros imediatamente
- Não consome quota do GCP
- Iteração rápida

---

## Checklist Antes de Fazer Deploy

- [ ] `config_cloud.env` configurado
- [ ] `pubsubkey.json` presente
- [ ] Flask instalado (`pip install Flask`)
- [ ] Testado localmente (`./test_local.sh`)
- [ ] Service account criado com roles corretos
- [ ] Tabelas BigQuery existem (ver README)
- [ ] Bucket GCS existe
- [ ] Cloud SQL aceita conexões

---

## Logs Úteis

```bash
# Ver logs do Cloud Run
gcloud run services logs tail etl-batch-orders --region=us-central1

# Ver logs do último deploy
gcloud builds list --limit=5

# Ver logs detalhados de um build
gcloud builds log BUILD_ID

# Ver logs do BigQuery
bq ls -j -a -n 50
```

---

## Conceitos para Certificação

### Por que não usar cron job tradicional?
- ❌ VM com cron = $30-50/mês rodando 24/7
- ✅ Cloud Run = $2-5/mês, escala 0→1→0

### Por que Flask e não apenas script?
- Cloud Run é **serverless HTTP**
- Precisa responder requisições
- Flask = padrão da indústria para APIs Python

### Por que Cloud Scheduler + Cloud Run (não apenas Cloud Functions)?
- Cloud Functions: 540s timeout (9min)
- Cloud Run: 3600s timeout (1h)
- Pipeline batch pode demorar >10min com muitos dados

---

**Dica:** Se ainda tiver problemas, rode localmente primeiro. É mais rápido debugar!


