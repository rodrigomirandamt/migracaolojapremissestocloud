import json
import random
import uuid
import datetime
import time
import os
import sys
import threading
import csv
from collections import defaultdict
from decimal import Decimal # <<< 1. IMPORTAR DECIMAL

# --- NOVAS BIBLIOTECAS ---
from dotenv import load_dotenv
import psycopg2
from psycopg2 import extras
from psycopg2.pool import SimpleConnectionPool
from google.cloud import pubsub_v1


# ==========================================
# CONFIGURAÇÕES (AGORA VEM DO .ENV)
# ==========================================
load_dotenv('config_cloud.env') # Carrega variáveis do .env

# Configs do Banco de Dados Cloud SQL
DB_HOST = os.getenv("DB_HOST")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASS = os.getenv("DB_PASS")
DB_PORT = os.getenv("DB_PORT", "5432")

# Configs do Pub/Sub e GCS
PROJECT_ID = os.getenv("PROJECT_ID")
PUBSUB_TOPIC = os.getenv("PUBSUB_TOPIC")
BUCKET_NAME = os.getenv("BUCKET_NAME")

# Configs do Simulador
MAX_THREADS = 50       # Aumentado de 5 para 50 para compensar latência de rede
SESSION_DURATION = 60  # Sessões mais longas
DELAY_MIN = 0.02       # 50ms (Bot rápido)
DELAY_MAX = 0.1        # 200ms

# --- INICIALIZAÇÃO DOS CLIENTES GLOBAIS ---
# Pool de Conexões para o PostgreSQL (thread-safe)
db_connection_pool = SimpleConnectionPool(
    minconn=1,
    maxconn=MAX_THREADS + 2, # Um pouco a mais que as threads para folga
    host=DB_HOST,
    database=DB_NAME,
    user=DB_USER,
    password=DB_PASS,
    port=DB_PORT
)

# Cliente do Pub/Sub
publisher = pubsub_v1.PublisherClient()
topic_path = publisher.topic_path(PROJECT_ID, PUBSUB_TOPIC)

# ==========================================
# UTILITÁRIOS DE DADOS (Identity Provider)
# ==========================================
EXISTING_CUSTOMERS = [] # Lista de IDs de customers.csv
POPULATION_DATA = []    # Lista de dicts de population.csv

def load_data_seeds():
    """Carrega dados estáticos para memória"""
    global EXISTING_CUSTOMERS, POPULATION_DATA
    
    print("⏳ Carregando seeds...")
    
    # 1. Carregar Clientes Existentes (Base Histórica)
    try:
        with open('data_seeds/customers.csv', 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            # Armazena apenas IDs para economizar memória, já que o login só precisa do ID
            # Mas para simular 'login' talvez precisemos do email, mas o ID basta para o backend processar o pedido
            EXISTING_CUSTOMERS = [int(row['customer_id']) for row in reader]
        print(f"   ✅ {len(EXISTING_CUSTOMERS)} clientes existentes carregados.")
    except Exception as e:
        print(f"   ⚠️ Erro ao carregar customers.csv: {e}")

    # 2. Carregar População (Novos Clientes Potenciais)
    try:
        with open('data_seeds/population.csv', 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            POPULATION_DATA = list(reader)
        print(f"   ✅ {len(POPULATION_DATA)} pessoas na população carregadas.")
    except Exception as e:
        print(f"   ⚠️ Erro ao carregar population.csv: {e}")

SEARCH_TERMS = ["camiseta", "calça jeans", "vestido festa", "promoção", "verão", "lançamento", "tenis", "bolsa", "casaco", "oferta"]

def get_db_connection():
    """Pega uma conexão do pool. É thread-safe."""
    return db_connection_pool.getconn()

def release_db_connection(conn):
    """Devolve a conexão para o pool."""
    db_connection_pool.putconn(conn)

# ==========================================
# SIMULADOR ERP (BACKEND)
# ==========================================
class LojaBackend:
    def __init__(self):
        pass

    def register_customer(self, conn, customer_data):
        """Tenta registrar um novo cliente no banco (ACID: Atomicidade)"""
        try:
            with conn.cursor() as cur:
                # SQL ajustado para PostgreSQL (placeholders %s)
                cur.execute("""
                    INSERT INTO customers (first_name, last_name, email, cpf, phone, ip_address, city, state)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING customer_id
                """, (
                    customer_data['first_name'], customer_data['last_name'], 
                    customer_data['email'], customer_data['cpf'], customer_data['phone'],
                    customer_data['ip_address'], customer_data['city'], customer_data['state']
                ))
                new_id = cur.fetchone()[0]
                conn.commit()
                print(f"✅ Cliente {customer_data['email']} cadastrado com ID {new_id}")
                return new_id
        except psycopg2.errors.UniqueViolation as e:
            conn.rollback()
            # Captura detalhes do erro para debug
            error_detail = str(e).lower()
            print(f"🔍 UniqueViolation detalhado: {e}")
            
            # Fallback: Se já existe (UniqueViolation), recupera o ID do cliente existente.
            # Pode ser violação de email OU cpf (ambos são UNIQUE).
            try:
                with conn.cursor() as cur:
                    # Tenta buscar por email primeiro (ignora case e espaços)
                    cur.execute("SELECT customer_id, email, cpf FROM customers WHERE LOWER(TRIM(email)) = LOWER(TRIM(%s))", (customer_data['email'],))
                    row = cur.fetchone()
                    if row:
                        print(f"🔄 Email {customer_data['email']} já existe (ID {row[0]}). Usando esse cliente.")
                        return row[0]
                    
                    # Se não achou por email, tenta por CPF (remove formatação)
                    cpf_clean = customer_data['cpf'].replace('.', '').replace('-', '')
                    cur.execute("SELECT customer_id, email, cpf FROM customers WHERE REPLACE(REPLACE(cpf, '.', ''), '-', '') = %s", (cpf_clean,))
                    row = cur.fetchone()
                    if row:
                        print(f"🔄 CPF {customer_data['cpf']} já existe no banco como {row[2]} (ID {row[0]}). Usando esse cliente.")
                        return row[0]
                    
                    # Se não achou nem por email nem por CPF, algo estranho aconteceu
                    print(f"⚠️ UniqueViolation mas não encontramos {customer_data['email']} nem {customer_data['cpf']}.")
                    return None
            except Exception as e2:
                print(f"❌ Erro ao recuperar cliente existente: {e2}")
            return None
        except Exception as e:
            conn.rollback()
            print(f"Erro ao registrar cliente: {e}")
            return None

    def login_customer(self, conn, email):
        """Busca cliente pelo email"""
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            cur.execute("SELECT customer_id, email, first_name FROM customers WHERE email = %s", (email,))
            return cur.fetchone()

    def get_product_details(self, conn, product_id):
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            cur.execute("SELECT * FROM products WHERE product_id = %s", (product_id,))
            return cur.fetchone()

    def process_order(self, conn, customer_id, cart_items):
        """ 
        TRANSAÇÃO ACID no POSTGRES.
        Retorna: (Success: Bool, Message: Str, OrderID: Int)
        """
        try:
            with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
                total_amount = Decimal('0.0') # <<< 2. INICIAR COMO DECIMAL
                
                # Validação prévia
                for item in cart_items:
                    # LOCK PESSIMISTA: "FOR UPDATE" trava a linha do produto no inventário
                    cur.execute("SELECT quantity FROM inventory WHERE product_id = %s FOR UPDATE", (item['product_id'],))
                    inv = cur.fetchone()
                    if not inv or inv['quantity'] < item['qty']:
                        conn.rollback()
                        return False, f"Estoque insuficiente para produto {item['product_id']}", None

                    cur.execute("SELECT price FROM products WHERE product_id = %s", (item['product_id'],))
                    prod = cur.fetchone()
                    total_amount += prod['price'] * item['qty']
                
                # Criar Pedido (Header)
                cur.execute("""
                    INSERT INTO orders (customer_id, total_amount, status) VALUES (%s, %s, 'AWAITING_PAYMENT')
                    RETURNING order_id
                """, (customer_id, total_amount))
                order_id = cur.fetchone()['order_id']

                # Atualizar Estoque e Itens
                for item in cart_items:
                    cur.execute("""
                        UPDATE inventory SET quantity = quantity - %s 
                        WHERE product_id = %s AND quantity >= %s
                    """, (item['qty'], item['product_id'], item['qty']))
                    
                    if cur.rowcount == 0:
                        conn.rollback() 
                        return False, f"Erro de Concorrência: Produto {item['product_id']} acabou agora!", None

                    cur.execute("SELECT price FROM products WHERE product_id = %s", (item['product_id'],))
                    price = cur.fetchone()['price']
                    
                    cur.execute("""
                        INSERT INTO order_items (order_id, product_id, quantity, unit_price)
                        VALUES (%s, %s, %s, %s)
                    """, (order_id, item['product_id'], item['qty'], price))

                conn.commit()
                return True, "Pedido criado. Aguardando pagamento.", order_id

        except Exception as e:
            conn.rollback()
            return False, f"Erro interno: {e}", None

    def process_payment(self, conn, order_id):
        """Simula o processamento do pagamento (Gateway)"""
        try:
            with conn.cursor() as cur:
                # time.sleep removido ou reduzido drasticamente para performance
                # time.sleep(random.uniform(0.01, 0.05)) 
                payment_success = random.random() < 0.9
                
                if payment_success:
                    cur.execute("UPDATE orders SET status = 'PAID' WHERE order_id = %s", (order_id,))
                    conn.commit()
                    return True, "Pagamento Aprovado"
                else:
                    cur.execute("UPDATE orders SET status = 'CANCELLED' WHERE order_id = %s", (order_id,))
                    
                    cur.execute("SELECT product_id, quantity FROM order_items WHERE order_id = %s", (order_id,))
                    items = cur.fetchall()
                    for product_id, quantity in items:
                        cur.execute("UPDATE inventory SET quantity = quantity + %s WHERE product_id = %s", (quantity, product_id))
                    
                    conn.commit()
                    return False, "Pagamento Recusado (Estoque Estornado)"
                    
        except Exception as e:
            conn.rollback()
            return False, f"Erro no processamento: {e}"


# ==========================================
# SIMULADOR FRONTEND (GOOGLE ANALYTICS)
# ==========================================
class UserSession(threading.Thread):
    def __init__(self, thread_id):
        threading.Thread.__init__(self)
        self.thread_id = thread_id
        self.backend = LojaBackend()
        self.session_id = str(uuid.uuid4())
        self.conn = None # Conexão com DB (Cada thread tem a sua)
        
        # Estado da Sessão
        self.user_id = None # None = Visitante
        self.cart = [] # Lista de {product_id, qty}

    def track(self, event_type, params=None):
        """Grava log no Pub/Sub"""
        if params is None: params = {}
        event = {
            "event_timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "event_type": event_type,
            "session_id": self.session_id,
            "user_id": self.user_id if self.user_id else "anonymous",
            "thread": self.thread_id,
            "params": params
        }
        
        # Converte para bytes e publica
        try:
            data = json.dumps(event, default=str).encode("utf-8") # Adicionado default=str para converter Decimals
            # A linha abaixo é assíncrona. O publisher gerencia o envio em background.
            publisher.publish(topic_path, data)
        except Exception as e:
            print(f"❌ Erro ao publicar no Pub/Sub: {e}")

    def generate_fake_user_data(self):
        """
        Gera dados de cliente novo usando a base de população (population.csv)
        se disponível. Se não, retorna None para evitar dados sujos.
        """
        if not POPULATION_DATA:
             print("❌ ERRO: population.csv vazio ou não carregado. Impossível gerar novos clientes.")
             return None

        person = random.choice(POPULATION_DATA)
        # population.csv: name,email,phone,cpf,city,state
        full_name = person['name'].split(' ')
        first_name = full_name[0].capitalize()
        last_name = " ".join(full_name[1:]).title() if len(full_name) > 1 else "Silva"
        
        return {
            "first_name": first_name,
            "last_name": last_name,
            "email": person['email'],
            "cpf": person['cpf'],
            "phone": person['phone'],
            "ip_address": f"{random.randint(1,255)}.{random.randint(0,255)}.{random.randint(0,255)}.{random.randint(0,255)}",
            "city": person['city'],
            "state": person['state']
        }

    def run(self):
        self.conn = get_db_connection()
        try:
            self.track("session_start")
            
            state = "HOME"
            current_product = None
            start_time = time.time()
            
            while (time.time() - start_time) < SESSION_DURATION:
                time.sleep(random.uniform(DELAY_MIN, DELAY_MAX))
                
                if state == "HOME":
                    self.track("page_view", {"page_title": "Home", "page_url": "/"})
                    dice = random.random()
                    if dice < 0.15: state = "EXIT"
                    elif dice < 0.40: state = "SEARCH"
                    elif dice < 0.80: state = "CATEGORY"
                    else: state = "PRODUCT"
                    
                elif state == "SEARCH":
                    term = random.choice(SEARCH_TERMS)
                    self.track("search", {"search_term": term})
                    if random.random() < 0.6: state = "PRODUCT"
                    else: state = "HOME"
                    
                elif state == "CATEGORY":
                    cats = ["Calças", "Camisetas", "Vestidos", "Casacos", "Acessórios"]
                    cat = random.choice(cats)
                    self.track("view_item_list", {"item_list_name": cat, "page_url": f"/category/{cat.lower()}"})
                    print(f"📂 [T{self.thread_id}] Explorando Categoria: {cat}")
                    if random.random() < 0.7: state = "PRODUCT"
                    else: state = "HOME"
                    
                elif state == "PRODUCT":
                    with self.conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
                        cur.execute("SELECT * FROM products ORDER BY RANDOM() LIMIT 1")
                        current_product = dict(cur.fetchone())
                    
                    self.track("view_item", {
                        "item_id": current_product['product_id'],
                        "item_name": current_product['name'],
                        "price": float(current_product['price']), # Garante que é JSON serializável
                        "item_category": current_product['category'],
                        "page_url": f"/product/{current_product['product_id']}"
                    })
                    
                    if random.random() < 0.4:
                        self.track("select_item", {
                            "item_id": current_product['product_id'],
                            "variant_color": current_product['color'],
                            "variant_size": current_product['size']
                        })
                        if random.random() < 0.6:
                            state = "ADD_TO_CART"
                        else:
                            state = "CATEGORY"
                    else:
                        state = "HOME"
                
                elif state == "ADD_TO_CART":
                    if current_product:
                        qty = random.randint(1, 2)
                        self.cart.append({"product_id": current_product['product_id'], "qty": qty})
                        
                        self.track("add_to_cart", {
                            "item_id": current_product['product_id'],
                            "item_name": current_product['name'],
                            "quantity": qty,
                            "price": float(current_product['price'])
                        })
                        print(f"🛒 [T{self.thread_id}] Adicionou: {current_product['name']}")
                        
                        if random.random() < 0.5: state = "CHECKOUT"
                        else: state = "HOME"
                    else:
                        state = "HOME"

                elif state == "CHECKOUT":
                    if not self.cart:
                        state = "HOME"
                        continue
                    
                    self.track("begin_checkout", {"items_count": len(self.cart)})
                    
                    if not self.user_id:
                        # Lógica 50/50 estrita: Base Histórica vs População
                        # Garante a proporção independentemente do tamanho das listas
                        
                        has_existing = len(EXISTING_CUSTOMERS) > 0
                        has_population = len(POPULATION_DATA) > 0
                        
                        use_existing = False
                        
                        if has_existing and has_population:
                            use_existing = random.random() < 0.5
                        elif has_existing:
                            use_existing = True
                        else:
                            use_existing = False

                        if use_existing:
                             # Simula Login de cliente existente
                             self.user_id = random.choice(EXISTING_CUSTOMERS)
                             self.track("login", {"method": "email", "type": "returning"})
                             print(f"👤 [T{self.thread_id}] Login: Cliente #{self.user_id} (Recorrente)")
                        else:
                            # Simula Cadastro de cliente novo via População
                            new_data = self.generate_fake_user_data()
                            if new_data is None:
                                print(f"❌ [T{self.thread_id}] Erro: generate_fake_user_data retornou None")
                            else:
                                new_id = self.backend.register_customer(self.conn, new_data)
                                if new_id:
                                    self.user_id = new_id
                                    self.track("sign_up", {"method": "email", "type": "new"})
                                    print(f"🆕 [T{self.thread_id}] Cadastro: {new_data['first_name']} {new_data['last_name']} (Novo - População)")
                                else:
                                    print(f"⚠️ [T{self.thread_id}] Falha ao cadastrar {new_data['email']}")
                    
                    if not self.user_id:
                        print(f"⚠️ [T{self.thread_id}] Abandono no Login")
                        state = "EXIT"
                        continue

                    success, msg, order_id = self.backend.process_order(self.conn, self.user_id, self.cart)
                    
                    if success:
                        print(f"💳 [T{self.thread_id}] Processando Pagamento Pedido #{order_id}...")
                        pay_success, pay_msg = self.backend.process_payment(self.conn, order_id)
                        
                        if pay_success:
                            self.track("purchase", {"transaction_id": order_id, "currency": "BRL"})
                            print(f"✅ [T{self.thread_id}] COMPRA SUCESSO! Pedido #{order_id}")
                        else:
                            self.track("purchase_fail", {"error": pay_msg, "transaction_id": order_id})
                            print(f"❌ [T{self.thread_id}] RECUSADO: {pay_msg}")
                        
                        self.cart = []
                        state = "EXIT"
                    else:
                        self.track("purchase_fail", {"error": msg})
                        print(f"⚠️ [T{self.thread_id}] Falha Estoque: {msg}")
                        state = "CART"
                
                elif state == "EXIT":
                    break
        finally:
            if self.conn:
                release_db_connection(self.conn)

# ==========================================
# MAESTRO (MAIN)
# ==========================================
def run_simulation():
    print(f"--- 🚀 Simulador Cloud Conectado ({MAX_THREADS} Threads) ---")
    load_data_seeds() # Carrega dados para memória
    print(f"Publicando eventos no tópico: {PUBSUB_TOPIC}")
    print(f"Gravando transações no Cloud SQL: {DB_HOST}")
    print("Pressione Ctrl+C para parar.")

    try:
        while True:
            # Mantém sempre MAX_THREADS rodando
            active_threads = threading.enumerate()
            # O Python sempre tem a MainThread, então descontamos 1
            num_workers = len(active_threads) - 1
            
            if num_workers < MAX_THREADS:
                # Cria novas threads para preencher as vagas
                new_thread = UserSession(thread_id=random.randint(100,999))
                new_thread.start()
            
            time.sleep(1) # Verifica a cada segundo

    except KeyboardInterrupt:
        print("\n🛑 Parando simulador...")
        db_connection_pool.closeall()


if __name__ == "__main__":
    run_simulation()
