import os
import psycopg2
import csv
from dotenv import load_dotenv

# Carrega variáveis
load_dotenv('config_cloud.env')

# Configurações
DB_HOST = os.getenv('DB_HOST')
DB_NAME = os.getenv('DB_NAME')
DB_USER = os.getenv('DB_USER')
DB_PASS = os.getenv('DB_PASS')
DATA_DIR = 'data_seeds'
SQL_SCRIPT = 'database/init_db.sql'

def get_connection():
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASS
        )
        return conn
    except Exception as e:
        print(f"❌ Erro de Conexão: {e}")
        return None

def setup_cloud_database():
    print(f"--- ☁️  Conectando ao Google Cloud SQL ({DB_HOST}) ---")
    
    conn = get_connection()
    if not conn:
        return

    cursor = conn.cursor()

    # 1. Criar Tabelas (DDL)
    print("1. Criando tabelas (init_db.sql)...")
    try:
        with open(SQL_SCRIPT, 'r') as f:
            sql_commands = f.read()
        cursor.execute(sql_commands)
        conn.commit()
        print("   ✅ Tabelas criadas com sucesso.")
    except Exception as e:
        print(f"   ⚠️  Erro ao criar tabelas (talvez já existam): {e}")
        conn.rollback()

    # 2. Carga de Dados (Bulk Load)
    print("2. Enviando dados (CSV Upload)...")
    
    tables_files = [
        ('customers', 'customers.csv'),
        ('products', 'products.csv'),
        ('inventory', 'inventory.csv')
    ]

    for table, filename in tables_files:
        filepath = os.path.join(DATA_DIR, filename)
        print(f"   ⬆️  Enviando {table}...")
        
        try:
            with open(filepath, 'r') as f:
                # Lê a primeira linha para pegar os nomes das colunas
                reader = csv.reader(f)
                headers = next(reader) # ['name', 'category', 'price'...]
                f.seek(0) # Volta para o início do arquivo
                
                # Monta a string de colunas: "name, category, price"
                # Importante: Protege com aspas duplas caso tenha palavras reservadas
                columns_str = ",".join([f'"{h}"' for h in headers])
                
                # Comando COPY especificando as colunas
                # Ex: COPY products(name, price) FROM STDIN...
                # Assim o Postgres preenche 'id' e 'created_at' automaticamente
                sql = f"COPY {table}({columns_str}) FROM STDIN WITH CSV HEADER"
                
                cursor.copy_expert(sql, f)
            conn.commit()
            print(f"      ✅ {table} carregada.")
        except Exception as e:
            print(f"      ❌ Falha ao carregar {table}: {e}")
            conn.rollback()

    # 3. Resetar Sequências (CRITICAL: Sincroniza SERIAL após COPY com IDs)
    print("3. Sincronizando sequências SERIAL...")
    try:
        # Lista de tabelas que usam SERIAL e foram populadas com IDs do CSV
        sequences_to_fix = [
            ('customers', 'customers_customer_id_seq', 'customer_id'),
            ('products', 'products_product_id_seq', 'product_id'),
            ('inventory', 'inventory_inventory_id_seq', 'inventory_id')
        ]
        
        for table, sequence, id_column in sequences_to_fix:
            # Busca o maior ID atual na tabela
            cursor.execute(f"SELECT MAX({id_column}) FROM {table}")
            max_id = cursor.fetchone()[0]
            
            if max_id:
                # Atualiza a sequência para o próximo valor disponível
                cursor.execute(f"SELECT setval('{sequence}', {max_id})")
                print(f"   ✅ Sequência {sequence} ajustada para começar em {max_id + 1}")
            else:
                print(f"   ⚠️  Tabela {table} está vazia, sequência não ajustada.")
        
        conn.commit()
    except Exception as e:
        print(f"   ❌ Erro ao resetar sequências: {e}")
        conn.rollback()

    conn.close()
    print("--- 🚀 Loja Pronta no Cloud! ---")

if __name__ == "__main__":
    setup_cloud_database()
