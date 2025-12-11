import json
import datetime
import os
import sqlite3
import random
import time
import psycopg2
from psycopg2.extras import RealDictCursor
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from dotenv import load_dotenv
from tqdm import tqdm

# Carrega variáveis de ambiente
load_dotenv('.env')             # Carrega .env (API Keys, etc)
load_dotenv('config_cloud.env') # Carrega configs do banco cloud

# ==========================================
# CONFIGURAÇÃO
# ==========================================
USE_CLOUD_DB = False  # Set to False to use local SQLite
DB_PATH = 'database/loja.db'
REVIEWS_OUTPUT_DIR = 'data_lake/raw/reviews'  # Pasta para salvar os JSONs

# Configurações Cloud SQL
DB_HOST = os.getenv('DB_HOST')
DB_NAME = os.getenv('DB_NAME')
DB_USER = os.getenv('DB_USER')
DB_PASS = os.getenv('DB_PASS')

OPENAI_MODEL = "gpt-4o"
MAX_REVIEWS_PER_RUN = 5  # (Mantido como config, mas não usado diretamente para limitar queries no batch se o user quer todos)
# Na versão atual, estamos pegando TODOS os pendentes e o Runnable que se vire para gerenciar o throughput.

# Estilos de escrita para variar os reviews
STYLES = [
    "conciso e direto", 
    "detalhado e técnico", 
    "emocionado e storytelling (contando uma história)", 
    "casual e cheio de gírias", 
    "formal e polido"
]

# ==========================================
# SETUP
# ==========================================

def get_db_connection():
    if USE_CLOUD_DB:
        try:
            conn = psycopg2.connect(
                host=DB_HOST,
                database=DB_NAME,
                user=DB_USER,
                password=DB_PASS
            )
            return conn
        except Exception as e:
            print(f"Erro ao conectar no Cloud SQL: {e}")
            return None
    else:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        return conn

def load_processed_ids():
    """
    Carrega IDs de pedidos/produtos já processados localmente para evitar duplicidade
    sem precisar escrever no banco de dados.
    """
    processed_file = os.path.join(REVIEWS_OUTPUT_DIR, 'processed_ids.json')
    if os.path.exists(processed_file):
        try:
            with open(processed_file, 'r') as f:
                return set(json.load(f))
        except:
            return set()
    return set()

def save_processed_id(order_id, product_id):
    """
    Salva ID processado no arquivo local.
    """
    processed_file = os.path.join(REVIEWS_OUTPUT_DIR, 'processed_ids.json')
    current_ids = load_processed_ids()
    key = f"{order_id}_{product_id}"
    current_ids.add(key)
    
    with open(processed_file, 'w') as f:
        json.dump(list(current_ids), f)

def get_pending_reviews(conn):
    """
    Busca itens comprados (Status=PAID) que ainda não têm review.
    Filtra localmente os IDs já processados.
    """
    query = """
    SELECT 
        oi.order_id,
        oi.product_id,
        p.name AS product_name,
        p.category,
        c.first_name,
        c.city,
        c.state,
        o.order_date
    FROM order_items oi
    JOIN orders o ON oi.order_id = o.order_id
    JOIN products p ON oi.product_id = p.product_id
    JOIN customers c ON o.customer_id = c.customer_id
    LEFT JOIN reviews r ON oi.order_id = r.order_id AND oi.product_id = r.product_id
    WHERE o.status = 'PAID'
      AND r.review_id IS NULL
    ORDER BY RANDOM()
    """
    
    cur = conn.cursor(cursor_factory=RealDictCursor) if USE_CLOUD_DB else conn.cursor()
    
    cur.execute(query)
    results = cur.fetchall()
    
    # Filtra já processados
    processed_ids = load_processed_ids()
    valid_results = []
    
    for row in results:
        key = f"{row['order_id']}_{row['product_id']}"
        if key not in processed_ids:
            valid_results.append(row)
                
    return valid_results

def generate_review_params():
    """
    Sorteia se a pessoa gostou ou não e define a intensidade (estrelas).
    """
    # 70% de chance de gostar (4 ou 5 estrelas)
    # 20% de chance de ser neutro (3 estrelas)
    # 10% de chance de não gostar (1 ou 2 estrelas)
    dice = random.random()
    
    if dice < 0.70:
        rating = random.choice([4, 5])
        sentiment = "positive"
    elif dice < 0.90:
        rating = 3
        sentiment = "neutral"
    else:
        rating = random.choice([1, 2])
        sentiment = "negative"
        
    style = random.choice(STYLES)
    return rating, sentiment, style

def get_review_chain():
    """
    Cria e retorna uma cadeia (chain) LangChain para gerar reviews.
    """
    
    # Template do prompt
    template = """
    Você é {first_name}, morador(a) de {city}, que comprou o produto '{product_name}' (Categoria: {category}) em um e-commerce.
    
    Sua tarefa é escrever uma avaliação (review) para este produto.
    
    Parâmetros:
    - Nota dada: {rating}/5 estrelas.
    - Seu sentimento: {sentiment_desc}.
    - Estilo de escrita: {style}.
    
    Regras:
    - Seja autêntico, como um cliente real escrevendo no site da loja.
    - Mencione características específicas do produto (invente detalhes plausíveis baseados na categoria).
    - O texto deve ter entre 20 e 80 palavras.
    - Não use aspas no início ou fim.
    """
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", "Você é um assistente criativo que gera dados sintéticos realistas para um e-commerce."),
        ("user", template)
    ])
    
    llm = ChatOpenAI(
        model=OPENAI_MODEL,
        temperature=0.8,
        max_tokens=150,
        api_key=os.environ.get("OPENAI_API_KEY")
    )
    
    # Chain: Prompt -> LLM -> OutputParser (String)
    chain = prompt | llm | StrOutputParser()
    
    return chain

def main():
    if not os.environ.get("OPENAI_API_KEY"):
        print("Erro: Variável de ambiente OPENAI_API_KEY não definida.")
        return

    print(f"--- 🌟 Gerador de Reviews (AI Powered com LangChain) Iniciado ---")
    
    # Cria diretório de output se não existir
    os.makedirs(REVIEWS_OUTPUT_DIR, exist_ok=True)
    
    conn = get_db_connection()
    
    try:
        pending_items = get_pending_reviews(conn)
        
        if not pending_items:
            print("Nenhum item pendente de review encontrado (Verifique se há pedidos com status 'PAID').")
            return

        print(f"Encontrados {len(pending_items)} itens para avaliar.")
        
        # Prepara os inputs para o batch em um único objeto
        batch_inputs = []
        for item in pending_items:
            rating, sentiment, style = generate_review_params()
            sentiment_desc = 'Muito Satisfeito' if rating >=4 else 'Neutro/Regular' if rating == 3 else 'Insatisfeito/Irritado'
            
            # Combina dados do prompt e metadados em um único dicionário
            input_data = {
                "first_name": item['first_name'],
                "city": item['city'],
                "product_name": item['product_name'],
                "category": item['category'],
                "rating": rating,
                "sentiment_desc": sentiment_desc,
                "style": style,
                # Metadados que serão passados através da chain
                "original_item": item,
                "sentiment": sentiment,
            }
            batch_inputs.append(input_data)
            print(f" -> Preparando batch para: {item['product_name']} (Cliente: {item['first_name']})")

        # Executa em paralelo usando Runnable.batch_as_completed
        print(f"\n🚀 Enviando batch de {len(batch_inputs)} requisições para OpenAI...")
        start_time = time.time()
        
        review_chain = get_review_chain()
        
        # A chain principal passa os dados originais e adiciona o 'review_text'
        main_chain = RunnablePassthrough.assign(
            review_text=review_chain
        )
        
        # Processa os resultados em tempo real com uma barra de progresso
        with tqdm(total=len(batch_inputs), desc="Gerando reviews") as pbar:
            for result in main_chain.batch_as_completed(batch_inputs, config={"max_concurrency": 100}):
                item = result['original_item']
                review_text = result.get('review_text', '').strip()

                if review_text:
                    print(f"\n📝 Review Gerado para: {item['product_name']}")
                    print(f"   Rating: {result['rating']}⭐ | Estilo: {result['style']}")
                    print(f"   💬 \"{review_text}\"")

                    # Monta objeto do Review
                    review_event = {
                        "event_type": "review_created",
                        "event_timestamp": datetime.datetime.now().isoformat(),
                        "order_id": item['order_id'],
                        "product_id": item['product_id'],
                        "customer_id": None, 
                        "rating": result['rating'],
                        "comment": review_text,
                        "sentiment_label": result['sentiment'],
                        "ai_style": result['style']
                    }

                    # Salvar em JSON (NDJSON)
                    output_file = f'{REVIEWS_OUTPUT_DIR}/reviews.json'
                    with open(output_file, 'a', encoding='utf-8') as f:
                        f.write(json.dumps(review_event) + "\n")
                    
                    print(f"   ✅ Salvo em JSON: {output_file}")
                    
                    # Salva ID no controle local para não repetir
                    save_processed_id(item['order_id'], item['product_id'])
                else:
                    pbar.set_description(f"Review vazio para {item['product_name']}, pulando...")

                pbar.update(1)

        end_time = time.time()
        print(f"✅ Batch concluído em {end_time - start_time:.2f} segundos.")

    except Exception as e:
        import traceback
        print(f"Erro fatal: {e}")
        traceback.print_exc()
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    main()
