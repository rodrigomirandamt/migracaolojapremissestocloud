from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableMap
from langchain_openai import ChatOpenAI
import pandas as pd
import os
from dotenv import load_dotenv
import json
from tqdm import tqdm

# Load environment variables from .env file
load_dotenv()

# Load the CSV file
varilux_data = pd.read_csv('data2.csv')

model = ChatOpenAI(model = 'ft:gpt-4o-2024-08-06:lentes:lentes:AZNJkTh7',api_key=os.getenv("OPENAI_API_KEY"))

# Function to classify description based on series values
def classify_description(description):
    prompt = f"""
This is the lens description: {description}

### Classification Instructions:
Classify the lens description into the following categories:
1. **Series**: Examples include 'varilux physio 3.0', 'varilux comfort max', 'varilux liberty', 'varilux digitime near', 'eyezen boost' etc. 
   - Ensure you read the description carefully. Do not truncate the series name.

2. **Material**: Common options are 'orma', 'airwear', 'stylis 1.67', or 'stylis 1.74'.
   - '1.50' indicates 'orma'.
   - '1.59' indicates 'airwear'.

3. **Technology**: Examples include 'transitions gen 8 blue uv', 'transitions extractive blue uv', 'blue uv', 'xperio', 'coloracao padrao', 'coloracao especial', or 'no_extra_tech' (if none mentioned).
   - Some abbreviations to note (there are more):
     - 'TRANS', 'TRG8', 'TR8' → 'transitions gen 8 blue uv'.
     - 'TRX', 'TRS XTR', 'TR extractive' → 'transitions extractive blue uv'.
     - 'XPR' → 'xperio'.
   - Do not confuse:
     - 'coloracao padrao' with 'coloracao especial'.
     - 'transitions gen 8 blue uv' with 'transitions extractive blue uv'.

4. **Coating**: Common options include 'crizal easy pro', 'crizal easy clean', 'liberty', etc.
   - Some abbreviations to note (there are more):
   - CRZRCK means crizal rock
   - 'CRZ' (if standalone) → 'crizal easy pro'.
   - 'EASY CLN', 'CZ EASY CLEAN', 'CLN' → 'trio easy clean'.

### Additional Notes:
- Treat 'VX', 'Varilux', and 'VAR' as referring to 'varilux'.
- Ignore the acronym 'PROG'.
- Answer in **lowercase** only.
- Please make sure that you don't miss any abbreviation for transtions gen8: TRG8, TR8, TRANS, TR, TR VIII etc.  This is super important.


### Output Examples:
{{"series": "varilux comfort max", "material": "orma", "technology": "no_extra_tech", "coating": "crizal easy pro"}}
{{"series": "varilux liberty 3.0", "material": "airwear", "technology": "blue uv", "coating": "crizal easy pro"}}
{{"series": "varilux xr design", "material": "orma", "technology": "blue uv", "coating": "crizal easy pro"}}
"""
    return prompt

# Add a new function to get user input for max rows
def get_max_rows():
    while True:
        try:
            max_rows = int(input("Enter the maximum number of rows to process (0 for all rows): "))
            if max_rows < 0:
                print("Please enter a non-negative number.")
            else:
                return max_rows
        except ValueError:
            print("Please enter a valid integer.")

# Get max_rows from user
max_rows = get_max_rows()

# Print column names to verify
print("Column names in the DataFrame:", varilux_data.columns)

# Strip whitespace from column names
varilux_data.columns = varilux_data.columns.str.strip()

# Prepare the list of prompts
prompts = varilux_data.head(max_rows if max_rows > 0 else len(varilux_data))['lente'].apply(classify_description).tolist()

# Prepare the RunnableMap
map_chain = model.map()

# Classify rows with progress bar
tqdm.pandas(desc="Classifying Lenses")
raw_responses = map_chain.invoke(prompts)

# Extract content from AIMessage and convert to classifications
def parse_response(response):
    try:
        return json.loads(response.content)
    except json.JSONDecodeError as e:
        print(f"Error decoding JSON: {e}")
        print(f"Response content: {response.content}")
        return None

# Filter out None responses before creating the DataFrame
parsed_responses = [parse_response(response) for response in raw_responses]
valid_responses = [response for response in parsed_responses if response is not None]

classifications = pd.DataFrame(valid_responses)

# Combine the classifications with the original DataFrame
result_data = pd.concat([varilux_data.reset_index(drop=True), classifications], axis=1)

# Show the result DataFrame
print(result_data.head(max_rows if max_rows > 0 else len(result_data)))

# Save the result
result_data.head(max_rows if max_rows > 0 else len(result_data)).to_csv('salesdata.csv', index=False)

print(f"Processed and saved {min(max_rows, len(result_data)) if max_rows > 0 else len(result_data)} rows to salesdata.csv")