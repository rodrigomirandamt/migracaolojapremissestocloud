import pandas as pd
import re
import os

# Paths
# Get the directory where this script is located
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(os.path.dirname(SCRIPT_DIR))

# Input files
# User moved grupos.csv.gz to the same folder as this script
GRUPOS_PATH = os.path.join(SCRIPT_DIR, 'grupos.csv.gz')
# sobrenomes.txt might still be in data_seeds or locally. Checking both to be safe, defaulting to data_seeds if not found locally.
SOBRENOMES_PATH_LOCAL = os.path.join(SCRIPT_DIR, 'sobrenomes.txt')
SOBRENOMES_PATH_ORIGINAL = os.path.join(BASE_DIR, 'data_seeds', 'sobrenomes.txt')

if os.path.exists(SOBRENOMES_PATH_LOCAL):
    SOBRENOMES_PATH = SOBRENOMES_PATH_LOCAL
else:
    SOBRENOMES_PATH = SOBRENOMES_PATH_ORIGINAL

# Output directory (same as script directory)
OUTPUT_DIR = SCRIPT_DIR

def extract_sobrenomes():
    print("Extracting surnames...")
    sobrenomes = []
    
    if not os.path.exists(SOBRENOMES_PATH):
        print(f"File not found: {SOBRENOMES_PATH}")
        return

    with open(SOBRENOMES_PATH, 'r', encoding='utf-8') as f:
        lines = f.readlines()
        
    print(f"Total lines in sobrenomes.txt: {len(lines)}")
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        if '|' in line:
            parts = line.split('|', 1)
            content = parts[1].strip()
        else:
            content = line

        match = re.search(r'^\d+\.\s+(.*?)(?:\s+\(\d+\))?$', content)
        if match:
            surname = match.group(1).strip()
            if surname and surname.lower() != 'para o topo' and len(surname) > 1:
                sobrenomes.append(surname)

    # Save to CSV
    df_sobrenomes = pd.DataFrame(sobrenomes, columns=['surname'])
    output_path = os.path.join(OUTPUT_DIR, 'sobrenomes.csv')
    df_sobrenomes.to_csv(output_path, index=False)
    print(f"Saved {len(df_sobrenomes)} surnames to {output_path}")

def extract_names():
    print(f"Extracting first names from {GRUPOS_PATH}...")
    
    # We always re-extract if the user asks to run this, or check if we want to overwrite.
    # Given the instructions, let's just run it.
    
    if not os.path.exists(GRUPOS_PATH):
        print(f"Error: grupos.csv.gz not found at {GRUPOS_PATH}")
        return

    try:
        df = pd.read_csv(GRUPOS_PATH, compression='gzip')
        all_names = set()
        
        for _, row in df.iterrows():
            if pd.notna(row['name']):
                all_names.add(row['name'])
            
            if pd.notna(row['names']):
                variations = [n for n in row['names'].split('|') if n.strip()]
                all_names.update(variations)
        
        sorted_names = sorted(list(all_names))
        df_names = pd.DataFrame(sorted_names, columns=['name'])
        output_path = os.path.join(OUTPUT_DIR, 'nomes.csv')
        df_names.to_csv(output_path, index=False)
        print(f"Saved {len(df_names)} first names to {output_path}")
        
    except Exception as e:
        print(f"Error extracting names: {e}")

if __name__ == "__main__":
    extract_sobrenomes()
    extract_names()
