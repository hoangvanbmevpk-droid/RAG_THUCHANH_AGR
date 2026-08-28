import sys
import os
import pandas as pd
import json
import subprocess

base_dir = r"c:\RAG_THUCHANH_AGR\buoi_17"
sys.path.append(base_dir)
sys.path.append(os.path.join(base_dir, '..', 'buoi_16'))
sys.path.append(os.path.join(base_dir, '..'))

from importlib.machinery import SourceFileLoader
secure_retriever_module = SourceFileLoader("secure_retriever", os.path.join(base_dir, '..', 'buoi_16', 'src', 'secure_retriever.py')).load_module()

# Buoc 3: RBAC FAIL-CLOSED
print("--- BÆ¯á»šC 3 ---")
from scripts.internal_lookup import InternalLookupApp
app = InternalLookupApp(os.path.join(base_dir, '..', 'buoi_16', 'data', 'processed', 'chunks_secure.csv'), os.path.join(base_dir, 'outputs', 'audit_log.jsonl'))

inputs = [None, [], "", ["Guset"], ["Admin"]]
for r in inputs:
    try:
        secure_retriever_module.validate_user_roles(r)
        print(f"Role {repr(r)}: PASSED VALIDATION")
    except Exception as e:
        print(f"Role {repr(r)}: THREW EXCEPTION -> {e}")

# Buoc 4: Lá»ŒC TRÆ¯á»šC HAY Lá»ŒC SAU
print("--- BÆ¯á»šC 4 ---")
q = "Quy Ä‘á»‹nh vá» rá»§i ro tÃ­n dá»¥ng lÃ  gÃ¬?"
try:
    res_admin = app.retriever.retrieve(q, ["Admin"], top_k=5)
    print(f"Admin | {len(res_admin)} | {len([x for x in app.df['allowed_roles'] if secure_retriever_module.check_roles(x, ['Admin'])])}")
except Exception as e:
    print(f"Admin error: {e}")

try:
    res_guest = app.retriever.retrieve(q, ["Guest"], top_k=5)
    print(f"Guest | {len(res_guest)} | {len([x for x in app.df['allowed_roles'] if secure_retriever_module.check_roles(x, ['Guest'])])}")
except Exception as e:
    print(f"Guest error: {e}")

# Buoc 5: Cá»”NG CHáº¶N LÃšC RA
print("--- BÆ¯á»šC 5 ---")
with open(os.path.join(base_dir, '..', 'buoi_16', 'src', 'secure_retriever.py'), 'r', encoding='utf-8') as f:
    lines = f.readlines()
    for i, line in enumerate(lines):
        if "check_roles" in line and "def retrieve" in "".join(lines[max(0, i-30):i]):
            print(f"Line {i+1}: {line.strip()}")

# Buoc 6: TRÃCH DáºªN CÃ“ ÄÃšNG NGUá»’N KHÃ”NG
print("--- BÆ¯á»šC 6 ---")
print("chunk_id | citation trong file dá»¯ liá»‡u gá»‘c | citation trong káº¿t quáº£")
for res in res_admin[:5]:
    chunk_id = res['chunk_id']
    try:
        orig_citation = app.df[app.df['chunk_id'] == chunk_id]['citation'].iloc[0]
    except KeyError:
        orig_citation = "MISSING_COLUMN_CITATION"
    res_citation = res.get('citation', 'N/A')
    print(f"{chunk_id} | {orig_citation} | {res_citation}")

# Buoc 7: NHáº¬T KÃ, MÃƒ HOÃ, BÃ Máº¬T
print("--- BÆ¯á»šC 7 ---")
log_path = os.path.join(base_dir, 'outputs', 'audit_log.jsonl')
with open(log_path, 'r', encoding='utf-8') as f:
    lines = f.readlines()
    print("Last 3 lines of audit log:")
    for l in lines[-3:]:
        print(l.strip())

print("\nGit check-ignore:")
res = subprocess.run(["git", "check-ignore", "-v", os.path.join(base_dir, "encryption.key")], capture_output=True, text=True, cwd=base_dir)
print(res.stdout.strip())

print("\nGit add -A -n for secrets:")
res2 = subprocess.run(["git", "add", "-A", "-n"], capture_output=True, text=True, cwd=base_dir)
for line in res2.stdout.split('\n'):
    if any(x in line.lower() for x in ['secret', 'credential', '.env', '.key']):
        print(line)

# Buoc 8: CHáº¤T LÆ¯á»¢NG Äá»I CHIáº¾U KHOáº¢NG TRá»NG
print("--- BÆ¯á»šC 8 ---")
gap_csv = os.path.join(base_dir, 'outputs', 'compliance_gap_results.csv')
if os.path.exists(gap_csv):
    df = pd.read_csv(gap_csv)
    if not df.empty:
        for idx, row in df.head().iterrows():
            print(f"{row.get('internal_evidence', 'N/A')} | {row.get('external_requirement', 'N/A')} | {row.get('external_citation', 'N/A')} | {row.get('classification', 'N/A')}")
    else:
        print("compliance_gap_results.csv IS EMPTY")
else:
    print("compliance_gap_results.csv NOT FOUND")

# Buoc 9: CHáº Y Bá»˜ KIá»‚M Tá»”NG
print("--- BÆ¯á»šC 9 ---")
print("SECURITY TESTS OUTPUT:")
print(subprocess.run([sys.executable, os.path.join(base_dir, "scripts", "security_tests.py")], capture_output=True, text=True).stdout)
print("FINAL VALIDATION OUTPUT:")
print(subprocess.run([sys.executable, os.path.join(base_dir, "scripts", "final_validation.py")], capture_output=True, text=True).stdout)

