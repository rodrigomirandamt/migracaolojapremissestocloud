import csv
import random
import os

# ==========================================
# CONFIGURAÇÕES
# ==========================================
NUM_BASE_MODELS = 30
DATA_DIR = 'data_seeds'
NUM_CUSTOMERS = 1000

# Garante que a pasta de saída existe
os.makedirs(DATA_DIR, exist_ok=True)

# ==========================================
# GERADOR DE PRODUTOS (CATÁLOGO)
# ==========================================
ADJECTIVES = ["Vintage", "Cyberpunk", "Slim-Fit", "Oversized", "Techwear", "Minimalist", "Retro", "Urban", "Classic", "Street"]

# Categorias com seus modelos específicos
CATEGORIES = {
    "Camiseta": {"price": (29.90, 89.90), "models": ["Estampada", "Básica", "Longline", "Gola V"]},
    "Jaqueta": {"price": (150.00, 499.00), "models": ["Couro Eco", "Jeans", "Bomber", "Puffer", "Corta-Vento"]},
    "Calça": {"price": (89.90, 250.00), "models": ["Jogger", "Cargo", "Jeans Skinny", "Chino", "Alfaiataria"]},
    "Shorts": {"price": (49.90, 120.00), "models": ["Praia", "Esporte", "Moletom"]},
    "Acessório": {"price": (19.90, 150.00), "models": ["Boné", "Cinto", "Meia", "Carteira"]}
}

SIZES = ["PP", "P", "M", "G", "GG", "XG"]
COLORS = ["Preto", "Branco", "Azul Marinho", "Vermelho", "Verde Militar", "Cinza", "Bege", "Roxo"]

def generate_products():
    print(f"--- Gerando catálogo baseado em {NUM_BASE_MODELS} modelos base ---")
    products = []
    
    sku_counter = 1
    
    # Loop para criar os MODELOS (Produtos Pai)
    for _ in range(NUM_BASE_MODELS):
        cat_key = random.choice(list(CATEGORIES.keys()))
        cat_data = CATEGORIES[cat_key]
        
        model = random.choice(cat_data["models"])
        adj = random.choice(ADJECTIVES)
        
        # Nome Limpo: Apenas Modelo + Adjetivo. Ex: "Bomber Vintage"
        base_name = f"{model} {adj}"
        
        # Preço definido no nível do Modelo
        base_price = round(random.uniform(*cat_data["price"]), 2)
        base_cost = round(base_price * random.uniform(0.30, 0.60), 2)
        
        # Explosão de SKUs
        for color in COLORS:
            for size in SIZES:
                products.append({
                    "product_id": sku_counter,
                    "name": base_name,
                    "category": cat_key,
                    "size": size,
                    "color": color,
                    "price": base_price,
                    "cost_price": base_cost
                })
                sku_counter += 1
        
    # Salvar CSV
    filepath = os.path.join(DATA_DIR, 'products.csv')
    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        if products:
            writer = csv.DictWriter(f, fieldnames=products[0].keys())
            writer.writeheader()
            writer.writerows(products)
            
    print(f"✅ {filepath} criado com {len(products)} SKUs.")
    return products

# ==========================================
# GERADOR DE CLIENTES (COM PII)
# ==========================================
FIRST_NAMES = ["Ana", "Bruno", "Carla", "Daniel", "Eduarda", "Felipe", "Gabriela", "Hugo", "Isabela", "João", "Lucas", "Mariana", "Pedro", "Rafael", "Sofia"]
LAST_NAMES = ["Silva", "Santos", "Oliveira", "Souza", "Rodrigues", "Ferreira", "Almeida", "Pereira", "Lima", "Gomes", "Costa", "Martins"]
CITIES = [
    ("São Paulo", "SP"), ("Rio de Janeiro", "RJ"), ("Belo Horizonte", "MG"), 
    ("Curitiba", "PR"), ("Porto Alegre", "RS"), ("Salvador", "BA"), 
    ("Recife", "PE"), ("Brasília", "DF"), ("Fortaleza", "CE"), ("Manaus", "AM")
]
DOMAINS = ["gmail.com", "outlook.com", "uol.com.br", "hotmail.com", "yahoo.com"]

def random_cpf():
    """Gera um CPF fictício com formato válido visualmente"""
    def d(): return random.randint(0, 9)
    return f"{d()}{d()}{d()}.{d()}{d()}{d()}.{d()}{d()}{d()}-{d()}{d()}"

def random_phone():
    """Gera celular formato BR"""
    ddd = random.randint(11, 99)
    part1 = random.randint(90000, 99999)
    part2 = random.randint(1000, 9999)
    return f"({ddd}) {part1}-{part2}"

def random_ip():
    """Gera IPv4"""
    return f"{random.randint(1,255)}.{random.randint(0,255)}.{random.randint(0,255)}.{random.randint(1,254)}"

def generate_customers():
    print(f"--- Gerando {NUM_CUSTOMERS} clientes com PII ---")
    customers = []
    
    for i in range(1, NUM_CUSTOMERS + 1):
        fname = random.choice(FIRST_NAMES)
        lname = random.choice(LAST_NAMES)
        city_data = random.choice(CITIES)
        email = f"{fname.lower()}.{lname.lower()}.{i}@{random.choice(DOMAINS)}"
        
        customers.append({
            "customer_id": i,
            "first_name": fname,
            "last_name": lname,
            "email": email,
            "cpf": random_cpf(),         # NOVO: PII
            "phone": random_phone(),     # NOVO: PII
            "ip_address": random_ip(),   # NOVO: Audit
            "city": city_data[0],
            "state": city_data[1]
        })
        
    filepath = os.path.join(DATA_DIR, 'customers.csv')
    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=customers[0].keys())
        writer.writeheader()
        writer.writerows(customers)
    print(f"✅ {filepath} criado.")
    return customers

# ==========================================
# GERADOR DE INVENTÁRIO
# ==========================================
def generate_inventory(products):
    print(f"--- Gerando Inventário ---")
    inventory = []
    
    for p in products:
        qty = random.randint(10, 100) 
        inventory.append({
            "inventory_id": p['product_id'],
            "product_id": p['product_id'],
            "quantity": qty,
            "warehouse_id": "CD_MAIN"
        })

    filepath = os.path.join(DATA_DIR, 'inventory.csv')
    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=inventory[0].keys())
        writer.writeheader()
        writer.writerows(inventory)
    print(f"✅ {filepath} criado.")


if __name__ == "__main__":
    generated_products = generate_products()
    generate_customers()
    generate_inventory(generated_products)
