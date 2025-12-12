"""
Script: Gerador de Credit Score e Idade
Objetivo: Enriquecer a população com dados demográficos e score de crédito
Uso futuro: Join com transações no Dataflow para análise de risco
"""

import pandas as pd
import random
import os
from datetime import datetime, timedelta

# Paths
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POPULATION_PATH = os.path.join(PROJECT_ROOT, 'data_seeds', 'population.csv')
OUTPUT_DIR = os.path.join(PROJECT_ROOT, 'score')
OUTPUT_PATH = os.path.join(OUTPUT_DIR, 'credito.csv')

# Garantir que o diretório existe
os.makedirs(OUTPUT_DIR, exist_ok=True)

def generate_birth_date():
    """
    Gera data de nascimento aleatória entre 18 e 80 anos atrás.
    Retorna: (data_nascimento, idade)
    """
    today = datetime.now()
    # Idade entre 18 e 80 anos
    age = random.randint(18, 80)
    # Data de nascimento aproximada (ignorando dia/mês exato para simplicidade)
    birth_year = today.year - age
    birth_month = random.randint(1, 12)
    birth_day = random.randint(1, 28)  # Usa 28 para evitar problemas com fevereiro
    
    birth_date = datetime(birth_year, birth_month, birth_day)
    return birth_date.strftime('%Y-%m-%d'), age

def calculate_credit_score(age):
    """
    Calcula score de crédito baseado na idade com variância.
    
    Lógica:
    - Base: Score cresce com a idade (pessoas mais velhas têm histórico maior)
    - Faixa: 300 (péssimo) a 850 (excelente) - padrão FICO/Serasa
    - Variância: ±50 pontos para não ser totalmente linear
    
    Retorna: (score, categoria)
    """
    # Score base: aumenta com idade
    # Jovens (18-25): 450-550
    # Adultos (26-50): 550-750
    # Maduros (51-80): 650-850
    
    if age <= 25:
        base_score = 300 + (age - 18) * 10  # 300 a 370
    elif age <= 50:
        base_score = 450 + (age - 25) * 8   # 450 a 650
    else:
        base_score = 650 + (age - 50) * 4   # 650 a 770
    
    # Adiciona variância aleatória (±50 pontos)
    variance = random.randint(-50, 50)
    score = base_score + variance
    
    # Limita entre 300 e 850
    score = max(300, min(850, score))
    
    # Categoriza o score
    if score < 400:
        category = 'Muito Baixo'
    elif score < 550:
        category = 'Baixo'
    elif score < 650:
        category = 'Médio'
    elif score < 750:
        category = 'Bom'
    else:
        category = 'Excelente'
    
    return score, category

def main():
    print("=" * 60)
    print("GERADOR DE CREDIT SCORE E IDADE")
    print("=" * 60)
    
    # 1. Carregar população
    print(f"\n1. Carregando população de {POPULATION_PATH}...")
    try:
        df_population = pd.read_csv(POPULATION_PATH)
        print(f"   ✅ {len(df_population)} registros carregados.")
    except FileNotFoundError:
        print(f"   ❌ Arquivo não encontrado: {POPULATION_PATH}")
        return
    
    # 2. Gerar dados de crédito
    print("\n2. Gerando dados de crédito e idade...")
    
    credit_data = []
    
    for idx, row in df_population.iterrows():
        cpf = row['cpf']
        
        # Gera idade e data de nascimento
        birth_date, age = generate_birth_date()
        
        # Calcula score baseado na idade
        credit_score, credit_category = calculate_credit_score(age)
        
        credit_data.append({
            'cpf': cpf,
            'birth_date': birth_date,
            'age': age,
            'credit_score': credit_score,
            'credit_category': credit_category
        })
        
        if (idx + 1) % 2000 == 0:
            print(f"   Processados {idx + 1} registros...")
    
    # 3. Criar DataFrame
    df_credit = pd.DataFrame(credit_data)
    
    # 4. Estatísticas
    print("\n3. Estatísticas:")
    print(f"   Total de registros: {len(df_credit)}")
    print(f"   Idade média: {df_credit['age'].mean():.1f} anos")
    print(f"   Score médio: {df_credit['credit_score'].mean():.0f}")
    print(f"\n   Distribuição de Categoria de Crédito:")
    print(df_credit['credit_category'].value_counts().to_string(header=False))
    
    # 5. Salvar
    print(f"\n4. Salvando em {OUTPUT_PATH}...")
    df_credit.to_csv(OUTPUT_PATH, index=False)
    print(f"   ✅ Arquivo salvo com sucesso!")
    
    # 6. Preview
    print("\n5. Preview dos primeiros 5 registros:")
    print(df_credit.head().to_string(index=False))
    
    print("\n" + "=" * 60)
    print("✅ CONCLUÍDO!")
    print("=" * 60)

if __name__ == "__main__":
    main()
