import pandas as pd
import os

def analyze_excel(file_path, label):
    print(f"--- Analyzing {label} ({file_path}) ---")
    if not os.path.exists(file_path):
        print(f"File not found: {file_path}")
        return

    try:
        # Read only the header to get column names first
        df_head = pd.read_excel(file_path, nrows=5)
        columns = df_head.columns.tolist()
        print(f"Columns: {columns}")
        
        # Check for '索书号' column
        call_number_col = next((col for col in columns if '索书号' in col), None)
        
        if call_number_col:
            print(f"Found Call Number column: '{call_number_col}'")
            # Read just that column to check for duplicates
            df_col = pd.read_excel(file_path, usecols=[call_number_col])
            total_count = len(df_col)
            unique_count = df_col[call_number_col].nunique()
            dup_count = total_count - unique_count
            print(f"Total rows: {total_count}")
            print(f"Unique Call Numbers: {unique_count}")
            print(f"Duplicate rows: {dup_count}")
            
            if dup_count > 0:
                print("Example duplicates:")
                print(df_col[df_col.duplicated(keep=False)].head(5))
        else:
            print("WARNING: '索书号' column not found!")

    except Exception as e:
        print(f"Error reading file: {e}")

analyze_excel('主表.xlsx', 'Main Table')
analyze_excel('对比表.xlsx', 'Comparison Table')
