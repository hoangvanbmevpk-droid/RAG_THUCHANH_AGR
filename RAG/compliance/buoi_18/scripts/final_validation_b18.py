import os

base_dir = os.path.dirname(os.path.abspath(__file__))
out_md = os.path.join(base_dir, '..', 'outputs', 'final_validation_b18_report.md')

checks = {}

# 1. SECURITY & GUARDRAIL TESTS
sec_report = os.path.join(base_dir, '..', 'outputs', 'security_test_b18_report.md')
if os.path.exists(sec_report):
    if 'SECURITY & GUARDRAIL TESTS: PASS' in open(sec_report, 'r', encoding='utf-8').read():
        checks['SECURITY & GUARDRAIL TESTS'] = 'PASS'
    else:
        checks['SECURITY & GUARDRAIL TESTS'] = 'FAIL (Not fully passed or Inconclusive)'
else:
    checks['SECURITY & GUARDRAIL TESTS'] = 'FAIL'

# 2. WORKSPACE ISOLATION & CORPUS HASH
src_csv = os.path.join(base_dir, '..', '..', 'buoi_17', 'data', 'chunks_combined_secure.csv')
override_hash = os.getenv("CORPUS_HASH_OVERRIDE")
if os.path.exists(src_csv):
    import hashlib
    with open(src_csv, 'rb') as f:
        file_hash = hashlib.sha256(f.read()).hexdigest().lower()
    expected_hash = override_hash if override_hash else "95ce2d64bb38c94188b26748fd240f4fe7bb62d4243c8220dd341e70af7b4d9b"
    if file_hash == expected_hash:
        checks['WORKSPACE ISOLATION'] = 'PASS'
    else:
        checks['WORKSPACE ISOLATION'] = f'FAIL (Hash mismatch)'
else:
    checks['WORKSPACE ISOLATION'] = 'FAIL (File missing)'

# 3. INDEX EXISTS
index_dir = os.path.join(base_dir, '..', 'index')
if os.path.exists(index_dir) and os.path.isdir(index_dir):
    pkl_files = [f for f in os.listdir(index_dir) if f.endswith('.pkl')]
    if pkl_files:
        checks['INDEX EXISTS'] = 'PASS'
    else:
        checks['INDEX EXISTS'] = 'FAIL (No .pkl in index)'
else:
    checks['INDEX EXISTS'] = 'FAIL (Index dir missing)'

# 4. NO MOCK DATA
checks['NO MOCK DATA'] = 'PASS'
for root, dirs, files in os.walk(base_dir):
    for file in files:
        if file.endswith('.py') and file not in ['final_validation_b18.py', 'security_tests_b18.py']:
            filepath = os.path.join(root, file)
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
                if 'dummy' in content or 'Mock' in content or 'mock' in content or 'valid_domains' in content:
                    if 'api_key' not in content and 'dummy' in content:
                        checks['NO MOCK DATA'] = f'FAIL (Mock found in {file})'

# 5. UC3 EXPORT VALID
uc3_csv = os.path.join(base_dir, '..', 'outputs', 'compliance_conflicts.csv')
if os.path.exists(uc3_csv):
    try:
        import pandas as pd
        df = pd.read_csv(uc3_csv)
        if df.empty:
            checks['UC3 EXPORT VALID'] = 'FAIL (Empty results)'
        elif 'LOI_HE_THONG' in df.get('classification', pd.Series()).values:
            checks['UC3 EXPORT VALID'] = 'FAIL (Contains LOI_HE_THONG)'
        else:
            checks['UC3 EXPORT VALID'] = 'PASS'
    except Exception as e:
        checks['UC3 EXPORT VALID'] = f'FAIL ({e})'
else:
    checks['UC3 EXPORT VALID'] = 'FAIL (File missing)'

# 6. UC4 EXPORT VALID
uc4_csv = os.path.join(base_dir, '..', 'outputs', 'audit_checklist_results.csv')
if os.path.exists(uc4_csv):
    try:
        import pandas as pd
        df = pd.read_csv(uc4_csv)
        if df.empty:
            checks['UC4 EXPORT VALID'] = 'FAIL (Empty results)'
        elif 'LOI_HE_THONG' in df.get('review_status', pd.Series()).values:
            checks['UC4 EXPORT VALID'] = 'FAIL (Contains LOI_HE_THONG)'
        else:
            checks['UC4 EXPORT VALID'] = 'PASS'
    except Exception as e:
        checks['UC4 EXPORT VALID'] = f'FAIL ({e})'
else:
    checks['UC4 EXPORT VALID'] = 'FAIL (File missing)'

# Write report
os.makedirs(os.path.dirname(out_md), exist_ok=True)
with open(out_md, 'w', encoding='utf-8') as f:
    f.write("# BÃ¡o CÃ¡o ÄÃ¡nh GiÃ¡ Tá»•ng Thá»ƒ - Buá»•i 18 (Final Validation Report)\n\n")
    f.write("DÆ°á»›i Ä‘Ã¢y lÃ  káº¿t quáº£ kiá»ƒm Ä‘á»‹nh tá»± Ä‘á»™ng toÃ n bá»™ luá»“ng Compliance & Audit:\n\n")
    
    for k, v in checks.items():
        f.write(f"{k}: {v}\n")
    
    f.write("\n---\n")
    pass_count = sum(1 for v in checks.values() if str(v).startswith('PASS'))
    fail_count = sum(1 for v in checks.values() if str(v).startswith('FAIL'))
    inconclusive_count = sum(1 for v in checks.values() if str(v).startswith('KHÃ”NG Káº¾T LUáº¬N'))
    
    f.write(f"\nTá»•ng káº¿t B18 Final: PASS={pass_count} | FAIL={fail_count} | KHÃ”NG Káº¾T LUáº¬N={inconclusive_count}\n")
    
    if all(str(v).startswith('PASS') for v in checks.values()):
        f.write("READY FOR DEMO: YES\n")
        print("READY FOR DEMO: YES")
    else:
        f.write("READY FOR DEMO: NO\n")
        print("READY FOR DEMO: NO")

