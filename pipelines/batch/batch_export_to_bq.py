"""
Pipeline Batch: Cloud SQL → GCS → BigQuery
Executa export incremental diário via Cloud Run
"""

import os
import sys
import psycopg2
import pandas as pd
from google.cloud import storage, bigquery
from datetime import datetime, timedelta
from pathlib import Path
import logging
from flask import Flask, request, jsonify

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)

# Flask app para Cloud Run
app = Flask(__name__)

# ============================================================================
# CONFIGURAÇÃO (Variáveis de Ambiente)
# ============================================================================

DB_HOST = os.getenv("CLOUD_SQL_HOST", "34.9.183.224")
DB_NAME = os.getenv("CLOUD_SQL_DB", "orders_db")
DB_USER = os.getenv("CLOUD_SQL_USER", "postgres")
DB_PASS = os.getenv("CLOUD_SQL_PASS", "minhasenhaforte123")

GCS_BUCKET = os.getenv("GCS_BUCKET", "loja-raw-data")  # Ajuste conforme seu bucket
GCP_PROJECT = os.getenv("GCP_PROJECT_ID", "lojaroupas")

BQ_DATASET = "raw"
BQ_TABLE_ORDERS = "orders"
BQ_TABLE_ITEMS = "order_items"

# Checkpoint (para controle incremental)
CHECKPOINT_GCS = "checkpoints/last_export.txt"

# ============================================================================
# FUNÇÕES DE CHECKPOINT
# ============================================================================

def get_last_checkpoint():
    """Busca último checkpoint do GCS (ou padrão se primeira vez)"""
    try:
        storage_client = storage.Client()
        bucket = storage_client.bucket(GCS_BUCKET)
        blob = bucket.blob(CHECKPOINT_GCS)
        
        if blob.exists():
            last_date = blob.download_as_text().strip()
            logger.info(f"📍 Checkpoint encontrado: {last_date}")
            return last_date
    except Exception as e:
        logger.warning(f"⚠️  Erro lendo checkpoint: {e}")
    
    # Primeira execução: últimos 7 dias
    default_date = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d %H:%M:%S')
    logger.info(f"🆕 Primeira execução. Buscando desde: {default_date}")
    return default_date


def save_checkpoint(date_str):
    """Salva checkpoint no GCS"""
    try:
        storage_client = storage.Client()
        bucket = storage_client.bucket(GCS_BUCKET)
        blob = bucket.blob(CHECKPOINT_GCS)
        blob.upload_from_string(date_str)
        logger.info(f"✅ Checkpoint salvo: {date_str}")
    except Exception as e:
        logger.error(f"❌ Erro salvando checkpoint: {e}")
        raise


# ============================================================================
# EXPORT PARA GCS
# ============================================================================

def export_orders_to_gcs(last_date):
    """Exporta orders incrementalmente para GCS"""
    logger.info("="*60)
    logger.info("📦 EXPORTANDO ORDERS")
    logger.info("="*60)
    
    # Conectar Cloud SQL
    conn = psycopg2.connect(
        host=DB_HOST,
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASS,
        connect_timeout=10
    )
    
    # Query incremental
    query = f"""
        SELECT 
            order_id,
            customer_id,
            order_date,
            status,
            total_amount,
            created_at,
            updated_at
        FROM orders
        WHERE updated_at > '{last_date}'
        ORDER BY updated_at
    """
    
    logger.info(f"🔍 Query: WHERE updated_at > '{last_date}'")
    
    df = pd.read_sql(query, conn)
    conn.close()
    
    logger.info(f"📊 Registros encontrados: {len(df)}")
    
    if len(df) == 0:
        logger.info("⏭️  Nenhum dado novo. Pulando orders.")
        return None
    
    # Salvar como Parquet local
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"orders_{timestamp}.parquet"
    local_path = f"/tmp/{filename}"
    
    df.to_parquet(local_path, engine='pyarrow', compression='snappy', index=False)
    
    file_size_mb = Path(local_path).stat().st_size / (1024**2)
    logger.info(f"💾 Arquivo criado: {filename} ({file_size_mb:.2f} MB)")
    
    # Upload para GCS
    storage_client = storage.Client()
    bucket = storage_client.bucket(GCS_BUCKET)
    blob = bucket.blob(f"orders/{filename}")
    blob.upload_from_filename(local_path)
    
    gcs_uri = f"gs://{GCS_BUCKET}/orders/{filename}"
    logger.info(f"☁️  Upload completo: {gcs_uri}")
    
    # Retornar última data e URI do arquivo
    last_updated = df['updated_at'].max()
    return last_updated, gcs_uri


def export_order_items_to_gcs(last_date):
    """Exporta order_items incrementalmente"""
    logger.info("="*60)
    logger.info("📦 EXPORTANDO ORDER_ITEMS")
    logger.info("="*60)
    
    conn = psycopg2.connect(
        host=DB_HOST,
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASS,
        connect_timeout=10
    )
    
    query = f"""
        SELECT 
            oi.item_id,
            oi.order_id,
            oi.product_id,
            oi.quantity,
            oi.unit_price,
            oi.created_at
        FROM order_items oi
        JOIN orders o ON oi.order_id = o.order_id
        WHERE o.updated_at > '{last_date}'
        ORDER BY oi.created_at
    """
    
    logger.info(f"🔍 Query: JOIN orders WHERE updated_at > '{last_date}'")
    
    df = pd.read_sql(query, conn)
    conn.close()
    
    logger.info(f"📊 Registros encontrados: {len(df)}")
    
    if len(df) == 0:
        logger.info("⏭️  Nenhum dado novo. Pulando order_items.")
        return None
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"order_items_{timestamp}.parquet"
    local_path = f"/tmp/{filename}"
    
    df.to_parquet(local_path, engine='pyarrow', compression='snappy', index=False)
    
    file_size_mb = Path(local_path).stat().st_size / (1024**2)
    logger.info(f"💾 Arquivo criado: {filename} ({file_size_mb:.2f} MB)")
    
    storage_client = storage.Client()
    bucket = storage_client.bucket(GCS_BUCKET)
    blob = bucket.blob(f"order_items/{filename}")
    blob.upload_from_filename(local_path)
    
    gcs_uri = f"gs://{GCS_BUCKET}/order_items/{filename}"
    logger.info(f"☁️  Upload completo: {gcs_uri}")
    
    return gcs_uri


# ============================================================================
# LOAD NO BIGQUERY
# ============================================================================

def load_to_bigquery(gcs_uri, table_name):
    """Carrega arquivo Parquet do GCS para BigQuery"""
    logger.info(f"📥 Carregando {gcs_uri} → {BQ_DATASET}.{table_name}")
    
    bq_client = bigquery.Client()
    table_id = f"{GCP_PROJECT}.{BQ_DATASET}.{table_name}"
    
    job_config = bigquery.LoadJobConfig(
        source_format=bigquery.SourceFormat.PARQUET,
        write_disposition=bigquery.WriteDisposition.WRITE_APPEND,  # Append (não sobrescreve)
        autodetect=False,  # Schema já definido na tabela
    )
    
    load_job = bq_client.load_table_from_uri(
        gcs_uri,
        table_id,
        job_config=job_config
    )
    
    logger.info(f"⏳ Job iniciado: {load_job.job_id}")
    load_job.result()  # Aguarda conclusão
    
    logger.info(f"✅ Load completo: {load_job.output_rows} linhas inseridas")


# ============================================================================
# MAIN
# ============================================================================

def run_pipeline():
    """Executa o pipeline completo"""
    logger.info("\n🚀 PIPELINE BATCH: Cloud SQL → GCS → BigQuery")
    logger.info(f"⏰ Início: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    try:
        # 1. Buscar checkpoint
        last_date = get_last_checkpoint()
        
        # 2. Exportar orders
        result_orders = export_orders_to_gcs(last_date)
        
        if result_orders is None:
            logger.info("\n✅ Nenhum dado novo para processar")
            return {"status": "success", "message": "Nenhum dado novo"}
        
        last_updated, orders_uri = result_orders
        
        # 3. Exportar order_items
        items_uri = export_order_items_to_gcs(last_date)
        
        # 4. Load no BigQuery
        load_to_bigquery(orders_uri, BQ_TABLE_ORDERS)
        
        if items_uri:
            load_to_bigquery(items_uri, BQ_TABLE_ITEMS)
        
        # 5. Salvar checkpoint
        new_checkpoint = last_updated.strftime('%Y-%m-%d %H:%M:%S')
        save_checkpoint(new_checkpoint)
        
        logger.info("\n" + "="*60)
        logger.info("✅ PIPELINE CONCLUÍDO COM SUCESSO")
        logger.info(f"⏰ Fim: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("="*60)
        
        return {"status": "success", "checkpoint": new_checkpoint}
        
    except Exception as e:
        logger.error(f"\n❌ ERRO NO PIPELINE: {e}", exc_info=True)
        return {"status": "error", "message": str(e)}


# ============================================================================
# FLASK ENDPOINTS (Para Cloud Run)
# ============================================================================

@app.route("/", methods=["GET", "POST"])
def handle_request():
    """
    Endpoint principal do Cloud Run
    - GET: healthcheck
    - POST: trigger do pipeline
    """
    if request.method == "GET":
        return jsonify({
            "status": "healthy",
            "service": "etl-batch-orders",
            "timestamp": datetime.now().isoformat()
        })
    
    # POST: executar pipeline
    logger.info("🔔 Requisição recebida. Iniciando pipeline...")
    result = run_pipeline()
    
    if result["status"] == "success":
        return jsonify(result), 200
    else:
        return jsonify(result), 500


@app.route("/health", methods=["GET"])
def health():
    """Healthcheck endpoint"""
    return jsonify({"status": "healthy"}), 200


if __name__ == "__main__":
    # Para desenvolvimento local
    port = int(os.getenv("PORT", 8080))
    app.run(host="0.0.0.0", port=port)

