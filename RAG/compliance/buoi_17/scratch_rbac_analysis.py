import os
import json
import pandas as pd

# 1. Analyse data
data_path = r'c:\RAG_THUCHANH_AGR\buoi_16\data\processed\chunks_secure.csv'
df = pd.read_csv(data_path)

print("--- DATA ANALYSIS ---")
print(f"Total chunks: {len(df)}")
roles_count = {}
multi_roles_count = 0
restricted_count = 0
parse_success = 0
parse_failed = 0

for idx, row in df.iterrows():
    roles_str = str(row['allowed_roles'])
    try:
        roles_list = json.loads(roles_str)
        parse_success += 1
        
        # Count roles
        for r in roles_list:
            roles_count[r] = roles_count.get(r, 0) + 1
            
        if len(roles_list) > 1:
            multi_roles_count += 1
            
        if "Guest" not in roles_list and "Staff" not in roles_list:
            restricted_count += 1
    except Exception as e:
        parse_failed += 1

print(f"Roles found: {list(roles_count.keys())}")
print(f"Chunks per role: {roles_count}")
print(f"Chunks with multiple roles: {multi_roles_count}")
print(f"Chunks with restricted roles (e.g. only Admin/HR/Risk_Manager): {restricted_count}")
print(f"Parse success: {parse_success}, Parse failed: {parse_failed}")

# 2. Test SecureBM25Retriever
import sys
sys.path.append(r'c:\RAG_THUCHANH_AGR\buoi_16')

from importlib.machinery import SourceFileLoader
secure_retriever = SourceFileLoader("secure_retriever", r"c:\RAG_THUCHANH_AGR\buoi_16\src\secure_retriever.py").load_module()

print("\n--- RETRIEVER TEST ---")
bm25 = secure_retriever.SecureBM25Retriever(df)
query = "Quy Ä‘á»‹nh vá» rá»§i ro vÃ  quáº£n trá»‹ ná»™i bá»™"

for role in ["Admin", "HR", "Risk_Manager", "Staff", "Guest"]:
    try:
        results = bm25.retrieve(query, user_roles=[role], top_k=3)
        print(f"Role: {role}, Retrieved: {len(results)} chunks")
    except Exception as e:
        print(f"Role: {role}, Error: {e}")

try:
    results = bm25.retrieve(query, user_roles=["UnknownRole"], top_k=3)
    print(f"Role: UnknownRole, Retrieved: {len(results)} chunks")
except Exception as e:
    print(f"Role: UnknownRole, Expected Error: {e}")

