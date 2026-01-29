import pandas as pd
import sys

# Force utf-8 output for the console if possible, though Windows console might struggle
sys.stdout.reconfigure(encoding='utf-8')

def peek_excel(file_path):
    print(f"--- Peeking {file_path} ---")
    try:
        # Load without header to see raw data first few rows
        df = pd.read_excel(file_path, header=None, nrows=3)
        print(df.to_string())
    except Exception as e:
        print(f"Error: {e}")

peek_excel('主表.xlsx')
peek_excel('对比表.xlsx')
