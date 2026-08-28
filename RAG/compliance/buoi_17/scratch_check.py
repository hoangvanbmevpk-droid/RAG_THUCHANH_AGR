import sys
import os
import pandas as pd

print(f'Python executable: {sys.executable}')
print(f'Is virtual env: {sys.prefix != sys.base_prefix}')

base_path = r'c:\RAG_THUCHANH_AGR\buoi_16\data\processed'
secure_path = os.path.join(base_path, 'chunks_secure.csv')
normalized_path = os.path.join(base_path, 'chunks_normalized.csv')

env_path = r'c:\RAG_THUCHANH_AGR\buoi_17\.env'
print(f'Env buoi_17 exists: {os.path.exists(env_path)}')

try:
    df_secure = pd.read_csv(secure_path)
    print(f'chunks_secure readable: True')
    print(f'chunks_secure cols: {len(df_secure.columns)}')
    print(f'chunks_secure has allowed_roles: {"allowed_roles" in df_secure.columns}')
    secure_rows = len(df_secure)
    print(f'chunks_secure rows: {secure_rows}')
except Exception as e:
    print(f'chunks_secure readable: False, error: {e}')
    secure_rows = -1

try:
    df_norm = pd.read_csv(normalized_path)
    print(f'chunks_normalized readable: True')
    print(f'chunks_normalized cols: {len(df_norm.columns)}')
    norm_rows = len(df_norm)
    print(f'chunks_normalized rows: {norm_rows}')
except Exception as e:
    print(f'chunks_normalized readable: False, error: {e}')
    norm_rows = -2

if secure_rows >= 0 and norm_rows >= 0:
    print(f'Row count match: {secure_rows == norm_rows}')

