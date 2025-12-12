-- Fix para ressincronizar a sequência do customer_id
-- Problema: A sequência SERIAL está gerando IDs que já existem na tabela

-- Passo 1: Descobrir o maior ID atual
SELECT MAX(customer_id) FROM customers;

-- Passo 2: Resetar a sequência para o próximo valor disponível
-- Substitua 'customers_customer_id_seq' pelo nome real da sua sequência se for diferente
SELECT setval('customers_customer_id_seq', (SELECT MAX(customer_id) FROM customers));

-- Passo 3: Verificar se a sequência foi atualizada
SELECT currval('customers_customer_id_seq');
