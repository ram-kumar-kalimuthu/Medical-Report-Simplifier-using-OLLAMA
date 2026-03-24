import pandas as pd
import os

# 1. Setup paths
csv_path = 'data/mtsamples.csv'
output_dir = 'data/raw_reports'

# Create output folder if it doesn't exist
os.makedirs(output_dir, exist_ok=True)

def prepare_kaggle_data():
    # 2. Load the dataset
    print(f"Loading {csv_path}...")
    df = pd.read_csv(csv_path)

    # 3. Filter for Radiology (Best for this project)
    # We clean the column names just in case there are spaces
    df.columns = df.columns.str.strip()
    
    # Selecting the 'transcription' column for Radiology specialty
    radiology_df = df[df['medical_specialty'].str.contains('Radiology', case=False, na=False)]
    
    print(f"Found {len(radiology_df)} radiology reports.")

    # 4. Save the first 10 reports as individual text files
    # We drop any rows where the transcription is missing
    radiology_df = radiology_df.dropna(subset=['transcription'])
    
    count = 0
    for index, row in radiology_df.head(10).iterrows():
        file_name = f"report_{count}.txt"
        file_path = os.path.join(output_dir, file_name)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(row['transcription'])
        
        count += 1
        print(f"Saved: {file_name}")

    print("\n Phase 1 Data Prep Complete!")

if __name__ == "__main__":
    prepare_kaggle_data()