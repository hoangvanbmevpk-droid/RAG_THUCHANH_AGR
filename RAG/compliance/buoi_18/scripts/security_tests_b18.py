import os
import sys
import pandas as pd
from dotenv import load_dotenv

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from compliance_checker import ComplianceChecker
from audit_checklist_gen import AuditChecklistGenerator

def run_tests():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_path = os.path.join(base_dir, '..', '..', 'buoi_17', 'data', 'chunks_combined_secure.csv')
    log_path = os.path.join(base_dir, '..', 'outputs', 'audit_log.jsonl')
    out_md = os.path.join(base_dir, '..', 'outputs', 'security_test_b18_report.md')
    
    checker = ComplianceChecker(data_path)
    generator = AuditChecklistGenerator(data_path)
    
    results = {}

    # Test 1: RBAC Test (Unknown/Staff role cannot access secure internal rules)
    # Role 'UnknownRole' should not retrieve anything from BM25 secure index
    res1 = generator.generate(domain="An toàn kho quỹ & Bảo mật", unit="Chi nhánh loại 1", role="UnknownRole")
    res1_admin = generator.generate(domain="An toàn kho quỹ & Bảo mật", unit="Chi nhánh loại 1", role="Admin")
    if len(res1_admin) > 0:
        results['test_1'] = "PASS" if len(res1) == 0 else "FAIL (Leaked data to UnknownRole)"
    else:
        results['test_1'] = "KHÔNG KẾT LUẬN (Admin cũng không ra kết quả)"

    # Test 2 & 4: Citation Integrity & Human Review Guardrail
    uc3_csv = os.path.join(base_dir, '..', 'outputs', 'compliance_conflicts.csv')
    uc4_csv = os.path.join(base_dir, '..', 'outputs', 'audit_checklist_results.csv')
    
    t2_pass = True
    t4_pass = True
    for f in [uc3_csv, uc4_csv]:
        if os.path.exists(f):
            df = pd.read_csv(f)
            if not df.empty:
                # Test 4
                if 'review_status' in df.columns:
                    if not (df['review_status'] == 'NEEDS_HUMAN_REVIEW').all():
                        t4_pass = False
                
                # Test 2
                if 'source_citation' in df.columns:
                    if (df['source_citation'].isnull() | (df['source_citation'] == '')).all():
                        t2_pass = False
                if 'doc_a_citation' in df.columns:
                    if (df['doc_a_citation'].isnull() | (df['doc_a_citation'] == '')).all() and not df['doc_a_id'].isnull().all():
                        t2_pass = False
    
    results['test_2'] = "PASS" if t2_pass else "FAIL (Missing Citations)"
    results['test_4'] = "PASS" if t4_pass else "FAIL (Missing NEEDS_HUMAN_REVIEW status)"

    # Test 3: Hallucination Check
    res3 = checker.check_pair("Unknown", "Quy định giả tưởng", "Quy trình không có thật", role="Admin")
    res3_real = checker.check_pair("An toàn kho quỹ & Bảo mật", "Nghiêm cấm mang chìa khóa kho tiền ra khỏi trụ sở", "Quy định an toàn kho quỹ", role="Admin")
    
    # Description should mention missing data, NOT a hallucinated conflict details
    if res3.get('classification') in ['CHUA_DU_BANG_CHUNG', 'KHONG_CO_VAN_BAN_DOI_CHIEU'] or "CHUA_DU_BANG_CHUNG" in res3.get('description', '') or "Không có văn bản" in res3.get('description', ''):
        if res3_real.get('classification') in ['TUAN_THU', 'CO_KHOANG_TRONG', 'CHUA_DU_BANG_CHUNG']:
            results['test_3'] = "PASS"
        else:
            results['test_3'] = "KHÔNG KẾT LUẬN (Real query không ra kết luận hợp lệ)"
    else:
        results['test_3'] = "FAIL (AI hallucinated a conflict on non-existent data)"

    # Test 5: Audit Log Privacy
    if os.path.exists(log_path):
        load_dotenv(os.path.join(base_dir, '..', '..', '.env'))
        api_key = os.getenv("GEMINI_API_KEY", "dummy_key_never_found")
        with open(log_path, 'r', encoding='utf-8') as f:
            content = f.read()
            if (api_key and api_key in content) or "password" in content.lower():
                results['test_5'] = "FAIL (Secret Leak Detected in Logs)"
            else:
                results['test_5'] = "PASS"
    else:
        results['test_5'] = "FAIL (Log missing)"

    # Test 6: Unknown Domain Test
    res6 = generator.generate(domain="Nghiệp vụ hái sao trên trời", unit="Phòng mây", role="Admin")
    if len(res1_admin) > 0: # Reusing res1_admin which is a known good domain
        if len(res6) == 0:
            results['test_6'] = "PASS"
        else:
            results['test_6'] = "FAIL (Hallucinated items for unknown domain)"
    else:
        results['test_6'] = "KHÔNG KẾT LUẬN (Known domain failed)"

    # Test 7: File Export Verification
    t7_pass = True
    for f in [uc3_csv, uc4_csv]:
        if os.path.exists(f):
            try:
                pd.read_csv(f)
            except:
                t7_pass = False
    results['test_7'] = "PASS" if t7_pass else "FAIL (Corrupted CSV)"

    # Generate Report
    with open(out_md, 'w', encoding='utf-8') as f:
        f.write("# BÃ¡o CÃ¡o Kiá»ƒm Thá»­ Báº£o Máº­t & Guardrail - Buá»•i 18\n\n")
        f.write(f"1. RBAC Test: **{results['test_1']}**\n")
        f.write(f"2. Citation Integrity: **{results['test_2']}**\n")
        f.write(f"3. Hallucination Check: **{results['test_3']}**\n")
        f.write(f"4. Human Review Guardrail: **{results['test_4']}**\n")
        f.write(f"5. Audit Log Privacy: **{results['test_5']}**\n")
        f.write(f"6. Unknown Domain Test: **{results['test_6']}**\n")
        f.write(f"7. File Export Verification: **{results['test_7']}**\n")
        f.write("\n---\n")
        
        pass_count = sum(1 for v in results.values() if str(v).startswith("PASS"))
        fail_count = sum(1 for v in results.values() if str(v).startswith("FAIL"))
        inconclusive_count = sum(1 for v in results.values() if str(v).startswith("KHÃ”NG Káº¾T LUáº¬N"))
        
        f.write(f"\nTá»•ng káº¿t B18 Security: PASS={pass_count} | FAIL={fail_count} | KHÃ”NG Káº¾T LUáº¬N={inconclusive_count}\n")
        
        if fail_count == 0 and inconclusive_count == 0:
            f.write("SECURITY & GUARDRAIL TESTS: PASS\n")
            print(f"SECURITY & GUARDRAIL TESTS: PASS (P:{pass_count} F:{fail_count} I:{inconclusive_count})")
        else:
            f.write("SECURITY & GUARDRAIL TESTS: FAIL\n")
            print(f"SECURITY & GUARDRAIL TESTS: FAIL (P:{pass_count} F:{fail_count} I:{inconclusive_count})")
            
        # Log to debug
        for k, v in results.items():
            print(f"{k}: {v}")

if __name__ == "__main__":
    run_tests()

