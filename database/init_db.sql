-- Arquivo: database/init_db.sql
-- Objetivo: Inicializar o esquema COMPLETO do banco de dados operacional (OLTP)
-- Modelo: Relacional Normalizado (3NF) - Otimizado para Transações e Integridade.

-- ============================================================================
-- 1. CADASTROS GERAIS (Master Data)
-- Estas tabelas são a base do sistema. Elas mudam com menos frequência.
-- ============================================================================

-- 1.1 Clientes (Quem compra)
-- Armazena dados de quem compra. Essencial para analisar perfil de consumo.
CREATE TABLE IF NOT EXISTS customers (
    customer_id SERIAL PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,  -- Constraint UNIQUE para evitar duplicidade
    cpf VARCHAR(14) UNIQUE,              -- PII: Dado Sensível (Necessita DLP/Mascaramento)
    phone VARCHAR(20),                   -- PII
    ip_address VARCHAR(45),              -- Auditabilidade (IPv4 ou IPv6)
    city VARCHAR(50),
    state VARCHAR(2),                    -- Ex: SP, RJ, MG
    created_at TIMESTAMP DEFAULT NOW()
);

-- 1.2 Produtos (Catálogo)
CREATE TABLE IF NOT EXISTS products (
    product_id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    category VARCHAR(50) NOT NULL,       -- Categoria para drill-down em relatórios
    size VARCHAR(5) NOT NULL,
    color VARCHAR(30),
    price DECIMAL(10, 2) NOT NULL,
    cost_price DECIMAL(10, 2),           -- Novo: Para calcular margem de lucro depois
    created_at TIMESTAMP DEFAULT NOW()
);

-- 1.3 Inventário (Estoque)
CREATE TABLE IF NOT EXISTS inventory (
    inventory_id SERIAL PRIMARY KEY,
    product_id INT NOT NULL,
    quantity INT DEFAULT 100,            -- Começamos com estoque cheio para a simulação
    warehouse_id VARCHAR(20) DEFAULT 'CD_MAIN',
    last_updated TIMESTAMP DEFAULT NOW(),
    CONSTRAINT fk_inv_product FOREIGN KEY(product_id) REFERENCES products(product_id)
);

-- ============================================================================
-- 2. OPERAÇÃO DE VENDAS (Transacional)
-- Estas tabelas crescem muito rápido. É onde as vendas acontecem.
-- ============================================================================

-- 2.1 Cabeçalho do Pedido (Orders)
-- Registra O QUANDO e O QUEM da venda.
CREATE TABLE IF NOT EXISTS orders (
    order_id SERIAL PRIMARY KEY,
    customer_id INT NOT NULL,
    order_date TIMESTAMP DEFAULT NOW(),
    status VARCHAR(20) DEFAULT 'PENDING', -- PENDING, PAID, SHIPPED, CANCELLED
    total_amount DECIMAL(10, 2),          -- Desnormalização leve para performance de leitura rápida
    payment_method VARCHAR(20),           -- Credit Card, Pix, Boleto
    CONSTRAINT fk_order_customer FOREIGN KEY(customer_id) REFERENCES customers(customer_id)
);

-- 2.2 Itens do Pedido (Order Items)
-- Registra O QUE foi vendido. Tabela de ligação N:N entre Pedidos e Produtos.
CREATE TABLE IF NOT EXISTS order_items (
    item_id SERIAL PRIMARY KEY,
    order_id INT NOT NULL,
    product_id INT NOT NULL,
    quantity INT NOT NULL DEFAULT 1,
    unit_price DECIMAL(10, 2) NOT NULL,   -- Preço NO MOMENTO da venda (histórico fiel)
    subtotal DECIMAL(10, 2) GENERATED ALWAYS AS (quantity * unit_price) STORED, -- Coluna calculada (Feature moderna do Postgres)
    
    CONSTRAINT fk_item_order FOREIGN KEY(order_id) REFERENCES orders(order_id),
    CONSTRAINT fk_item_product FOREIGN KEY(product_id) REFERENCES products(product_id)
);

-- 2.3 Avaliações (Reviews) - AI Powered
-- Tabela para armazenar reviews gerados e analisados
CREATE TABLE IF NOT EXISTS reviews (
    review_id SERIAL PRIMARY KEY,
    order_id INT,
    product_id INT,
    rating INT,         -- 1 to 5
    comment TEXT,
    sentiment VARCHAR(20),        -- 'positive', 'negative', 'neutral'
    created_at TIMESTAMP DEFAULT NOW(),
    CONSTRAINT fk_review_order FOREIGN KEY(order_id) REFERENCES orders(order_id),
    CONSTRAINT fk_review_product FOREIGN KEY(product_id) REFERENCES products(product_id)
);

-- ============================================================================
-- 3. ÍNDICES (Performance Tuning)
-- ============================================================================
-- Na prova: Índices aceleram leituras (SELECT) mas deixam escritas (INSERT/UPDATE) levemente mais lentas.
CREATE INDEX IF NOT EXISTS idx_customers_email ON customers(email);
CREATE INDEX IF NOT EXISTS idx_orders_date ON orders(order_date); -- Importante para filtros por período
CREATE INDEX IF NOT EXISTS idx_orders_customer ON orders(customer_id); -- Para ver histórico do cliente
