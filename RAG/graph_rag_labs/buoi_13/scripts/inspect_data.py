import pandas as pd
import os
import sys

# Ensure UTF-8 output
sys.stdout.reconfigure(encoding='utf-8')

data_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')

files = {
    'RuiRo': 'risk_profiles_seed.csv',
    'KiemSoat': 'controls_seed.csv',
    'SuKienRuiRo': 'risk_events_seed.csv',
    'QuanHe': 'relationships_seed.csv'
}

dfs = {}
for name, filename in files.items():
    path = os.path.join(data_dir, filename)
    if os.path.exists(path):
        dfs[name] = pd.read_csv(path)
    else:
        print(f"File not found: {path}")

# Primary key assumption: typically 'id' or something similar.
print("--- OVERVIEW OF DATA ---")
for name, df in dfs.items():
    print(f"\n[{name}] - {files[name]}")
    print(f"Row count: {len(df)}")
    print(f"Columns: {list(df.columns)}")
    print(f"Nulls per column:\n{df.isnull().sum().to_string()}")
    print(f"Duplicate rows: {df.duplicated().sum()}")
    
    # Guess primary key
    pk_candidates = [col for col in df.columns if 'id' in col.lower() or col.lower() == 'code']
    if len(pk_candidates) > 0:
        print(f"Primary key (candidate): {pk_candidates[0]}")
    else:
        print("Primary key: Unknown")

if 'QuanHe' in dfs:
    df_rel = dfs['QuanHe']
    if 'relationship_type' in df_rel.columns:
        print("\n--- RELATIONSHIP TYPES ---")
        print(df_rel['relationship_type'].value_counts().to_string())

print("\n--- CHECKING FOREIGN KEYS ---")
# Build a set of all valid IDs from node tables
valid_node_ids = set()
for name in ['RuiRo', 'KiemSoat', 'SuKienRuiRo']:
    if name in dfs:
        df = dfs[name]
        pk = [col for col in df.columns if 'id' in col.lower() or col.lower() == 'code']
        if len(pk) > 0:
            valid_node_ids.update(df[pk[0]].astype(str).tolist())

if 'QuanHe' in dfs:
    df_rel = dfs['QuanHe']
    if 'source_id' in df_rel.columns and 'target_id' in df_rel.columns:
        missing_source = df_rel[~df_rel['source_id'].astype(str).isin(valid_node_ids)]
        missing_target = df_rel[~df_rel['target_id'].astype(str).isin(valid_node_ids)]
        
        print(f"Relationships with non-existent source_id: {len(missing_source)}")
        print(f"Relationships with non-existent target_id: {len(missing_target)}")

# Check for other FKs in node tables
print("\n--- FINDING POTENTIAL FOREIGN KEYS WITHOUT MASTER DATA ---")
for name in ['RuiRo', 'KiemSoat', 'SuKienRuiRo']:
    if name in dfs:
        df = dfs[name]
        for col in df.columns:
            if col.endswith('_id') and col != 'risk_id' and col != 'control_id' and col != 'event_id' and col != 'id':
                print(f"Table {name} has column '{col}' which is a foreign key but lacks master data seed file.")
