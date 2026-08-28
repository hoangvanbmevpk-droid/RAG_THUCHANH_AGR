import pandas as pd
import json
import os

def run_step6():
    base_dir = r"c:\RAG_THUCHANH_AGR\RAG\graph_rag_labs\ner_kb"
    raw_rel_path = os.path.join(base_dir, "relationships_raw.csv")
    out_rel_path = os.path.join(base_dir, "relationships.csv")
    report_csv_path = os.path.join(base_dir, "validation_report.csv")
    report_json_path = os.path.join(base_dir, "step6_report.json")
    
    df_raw = pd.read_csv(raw_rel_path)
    
    valid_types = [
        "BAN_HANH_BOI", "KY_BOI", "AP_DUNG_CHO", "THUOC_LINH_VUC",
        "THAM_CHIEU", "SUA_DOI_BO_SUNG", "THAY_THE_BOI"
    ]
    
    passed_relations = []
    failed_relations = []
    
    seen = set()
    
    for _, row in df_raw.iterrows():
        src = str(row.get('source', '')).strip()
        tgt = str(row.get('target', '')).strip()
        rel_type = str(row.get('relationship_type', '')).strip()
        evidence = str(row.get('evidence', '')).strip()
        method = row.get('method', '')
        conf = row.get('confidence', '')
        
        reasons = []
        
        if not src or src == 'nan':
            reasons.append("Empty source")
        if not tgt or tgt == 'nan':
            reasons.append("Empty target")
        if rel_type not in valid_types:
            reasons.append(f"Invalid relationship_type: {rel_type}")
        if src == tgt and src:
            reasons.append("Self-loop")
        if not evidence or evidence == 'nan':
            reasons.append("Missing evidence")
            
        dup_key = (src, tgt, rel_type)
        if dup_key in seen:
            reasons.append("Duplicate")
        else:
            seen.add(dup_key)
            
        record = {
            "source": src,
            "target": tgt,
            "relationship_type": rel_type,
            "method": method,
            "confidence": conf,
            "evidence": evidence
        }
        
        if reasons:
            record["fail_reasons"] = "; ".join(reasons)
            failed_relations.append(record)
        else:
            passed_relations.append(record)
            
    df_pass = pd.DataFrame(passed_relations)
    df_fail = pd.DataFrame(failed_relations)
    
    if not df_pass.empty:
        df_pass.to_csv(out_rel_path, index=False, encoding='utf-8')
    else:
        pd.DataFrame(columns=["source", "target", "relationship_type", "method", "confidence", "evidence"]).to_csv(out_rel_path, index=False)
        
    if not df_fail.empty:
        df_fail.to_csv(report_csv_path, index=False, encoding='utf-8')
    else:
        pd.DataFrame(columns=["source", "target", "relationship_type", "method", "confidence", "evidence", "fail_reasons"]).to_csv(report_csv_path, index=False)
        
    total = len(df_raw)
    num_pass = len(df_pass)
    num_fail = len(df_fail)
    
    if not df_pass.empty:
        counts = df_pass['relationship_type'].value_counts().to_dict()
        samples = df_pass.sample(n=min(10, len(df_pass))).to_dict(orient="records")
    else:
        counts = {}
        samples = []
        
    fail_reasons = {}
    if not df_fail.empty:
        for r in df_fail['fail_reasons']:
            for single_r in str(r).split('; '):
                fail_reasons[single_r] = fail_reasons.get(single_r, 0) + 1
                
    report = {
        "total": total,
        "pass": num_pass,
        "fail": num_fail,
        "counts": counts,
        "fail_reasons": fail_reasons,
        "samples": samples
    }
    
    with open(report_json_path, "w", encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

if __name__ == '__main__':
    run_step6()
