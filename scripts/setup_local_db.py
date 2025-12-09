import sqlite3
import pandas as pd
import os
import sys

# Configurações
DB_PATH = 'database/loja.db'
SQL_INIT_PATH = 'database/init_sqlite.sql'
SEEDS_DIR = 'data_seeds'

def setup_database():
    print(f"--- 🛠️  Configurando Banco de Dados Local (SQLite) ---")
    
    # 1. Conectar ao SQLite (Cria o arquivo se não existir)
    # Garante que o diretório existe
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        print(f"✅ Conexão estabelecida com {DB_PATH}")
    except Exception as e:
        print(f"❌ Erro ao conectar no banco: {e}")
        sys.exit(1)

    # 2. Executar o Script de Inicialização (DDL)
    try:
        with open(SQL_INIT_PATH, 'r', encoding='utf-8') as f:
            sql_script = f.read()
            cursor.executescript(sql_script)
        print(f"✅ Tabelas criadas com sucesso (Schema: {SQL_INIT_PATH})")
    except FileNotFoundError:
        print(f"❌ Arquivo SQL não encontrado: {SQL_INIT_PATH}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Erro ao executar script SQL: {e}")
        sys.exit(1)

    # 3. Carregar Dados Semente (Seed Data)
    # Vamos carregar os CSVs para as tabelas recém-criadas
    seeds = {
        'customers': 'customers.csv',
        'products': 'products.csv',
        'inventory': 'inventory.csv'
    }

    print("\n--- 🌱 Semeando Dados Iniciais ---")
    
    for table, filename in seeds.items():
        file_path = os.path.join(SEEDS_DIR, filename)
        if os.path.exists(file_path):
            try:
                # Pandas é ótimo para ler CSV e jogar no SQL
                df = pd.read_csv(file_path)
                
                # Ajuste para Products (Cost Price pode vir vazio/nulo)
                if table == 'products' and 'cost_price' not in df.columns:
                     # Se não tiver preço de custo no CSV, assume 70% do preço de venda
                     df['cost_price'] = df['price'] * 0.7

                # O SQLite é tolerante, mas é bom garantir que as colunas batam
                # 'if_exists="append"' adiciona aos dados. Como acabamos de criar, vai encher a tabela.
                df.to_sql(table, conn, if_exists='append', index=False)
                print(f"✅ {table.upper()}: {len(df)} registros inseridos.")
            except Exception as e:
                print(f"⚠️  Erro ao importar {filename} para {table}: {e}")
        else:
            print(f"⚠️  Arquivo semente não encontrado: {filename}")

    # Commit e Fechar
    conn.commit()
    conn.close()
    print("\n🚀 Setup Concluído! O banco local está pronto para uso.")

if __name__ == "__main__":
    setup_database()

