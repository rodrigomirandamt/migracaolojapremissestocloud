import pandas as pd
import random
import os
import time

# Paths
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
NOMES_PATH = os.path.join(SCRIPT_DIR, 'nomes.csv')
SOBRENOMES_PATH = os.path.join(SCRIPT_DIR, 'sobrenomes.csv')
OUTPUT_PATH = os.path.abspath(os.path.join(SCRIPT_DIR, '../../data_seeds/population.csv'))

# Constants
EMAIL_DOMAINS = [
    'gmail.com', 'hotmail.com', 'yahoo.com.br', 'outlook.com', 
    'uol.com.br', 'bol.com.br', 'terra.com.br', 'ig.com.br', 
    'r7.com', 'globo.com'
]

LOCATIONS = {
    "SP": ["São Paulo", "Campinas", "Santos"],
    "RJ": ["Rio de Janeiro", "Niterói"],
    "MG": ["Belo Horizonte", "Uberlândia"],
    "RS": ["Porto Alegre", "Caxias do Sul"],
    "PR": ["Curitiba", "Londrina"],
    "BA": ["Salvador"],
    "PE": ["Recife"],
    "DF": ["Brasília"]
}

def calculate_cpf_digit(digits):
    # Weight: len + 1 down to 2
    weight_start = len(digits) + 1
    total = sum(d * (weight_start - i) for i, d in enumerate(digits))
    remainder = (total * 10) % 11
    return 0 if remainder == 10 else remainder

def generate_cpf():
    # Generate first 9 digits
    digits = [random.randint(0, 9) for _ in range(9)]
    
    # First check digit
    d1 = calculate_cpf_digit(digits)
    digits.append(d1)
    
    # Second check digit
    d2 = calculate_cpf_digit(digits)
    digits.append(d2)
    
    return ''.join(map(str, digits))

def format_cpf(cpf):
    return f"{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}"

def generate_phone():
    # DDD 11-99 (roughly)
    ddd = random.randint(11, 99)
    # 9XXXX-XXXX
    first_part = random.randint(90000, 99999)
    second_part = random.randint(1000, 9999)
    return f"({ddd}) {first_part}-{second_part}"

def clean_text(text):
    if not isinstance(text, str):
        return ""
    # Remove accents and lower case for email
    import unicodedata
    nfkd_form = unicodedata.normalize('NFKD', text)
    return "".join([c for c in nfkd_form if not unicodedata.combining(c)]).lower()

def main():
    print("Loading data...")
    try:
        df_nomes = pd.read_csv(NOMES_PATH)
        df_sobrenomes = pd.read_csv(SOBRENOMES_PATH)
    except FileNotFoundError as e:
        print(f"Error loading files: {e}")
        print("Please ensure nomes.csv and sobrenomes.csv exist in the script folder.")
        return

    first_names = df_nomes['name'].tolist()
    surnames = df_sobrenomes['surname'].tolist()
    
    print(f"Loaded {len(first_names)} first names and {len(surnames)} surnames.")
    
    target_unique = 10000
    
    print(f"Generating {target_unique} unique profiles...")
    
    data = []
    generated_cpfs = set()
    generated_emails = set()
    
    while len(data) < target_unique:
        # Pick random name parts
        fname = random.choice(first_names)
        # 80% chance of 1 surname, 20% of 2 surnames
        if random.random() < 0.2:
            lname = f"{random.choice(surnames)} {random.choice(surnames)}"
        else:
            lname = random.choice(surnames)
            
        full_name = f"{fname} {lname}".lower()
        
        # CPF
        while True:
            cpf_raw = generate_cpf()
            if cpf_raw not in generated_cpfs:
                generated_cpfs.add(cpf_raw)
                cpf_fmt = format_cpf(cpf_raw)
                break
        
        # Email
        # Base: fname.lastword_of_lname
        last_surname = lname.split()[-1]
        base_email = f"{clean_text(fname)}.{clean_text(last_surname)}"
        domain = random.choice(EMAIL_DOMAINS)
        email = f"{base_email}@{domain}"
        
        # Handle collision
        counter = 1
        while email in generated_emails:
            email = f"{base_email}{counter}@{domain}"
            counter += 1
        generated_emails.add(email)
        
        # Phone
        phone = generate_phone()
        
        # City & State
        state = random.choice(list(LOCATIONS.keys()))
        city = random.choice(LOCATIONS[state])
        
        data.append({
            'name': full_name,
            'email': email,
            'phone': phone,
            'cpf': cpf_fmt,
            'city': city,
            'state': state
        })
        
        if len(data) % 1000 == 0:
            print(f"Generated {len(data)} profiles...")

    df = pd.DataFrame(data)
    
    # Duplicate 20%
    print("Creating duplicates (20%)...")
    n_duplicates = int(target_unique * 0.20)
    
    # Sample random rows to duplicate
    duplicates = df.sample(n=n_duplicates, random_state=42)
    
    # Concatenate
    final_df = pd.concat([df, duplicates], ignore_index=True)
    
    # Shuffle
    final_df = final_df.sample(frac=1, random_state=42).reset_index(drop=True)
    
    # Metrics
    total_records = len(final_df)
    
    # A "unique client" is defined by unique (cpf, email) pair. 
    # Since we ensured unique CPFs and Emails in the generation phase, 
    # the unique clients should match the original set before duplication.
    unique_clients_df = final_df.drop_duplicates(subset=['cpf', 'email'])
    unique_clients_count = len(unique_clients_df)
    
    # Number of duplicate records is Total - Unique
    duplicate_records_count = total_records - unique_clients_count
    
    print("-" * 30)
    print("METRICS:")
    print(f"Total Records Generated: {total_records}")
    print(f"Unique Clients (Unique CPF & Email): {unique_clients_count}")
    print(f"Duplicate Records: {duplicate_records_count}")
    print("-" * 30)
    
    print(f"Final dataset shape: {final_df.shape}")
    
    # Save
    final_df.to_csv(OUTPUT_PATH, index=False)
    print(f"Saved to {OUTPUT_PATH}")

if __name__ == "__main__":
    main()
