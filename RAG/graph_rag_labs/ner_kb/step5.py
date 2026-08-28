import pandas as pd
import json
import os

def run_step5():
    base_dir = r"c:\RAG_THUCHANH_AGR\RAG\graph_rag_labs\ner_kb"
    doc_path = os.path.join(base_dir, "cleaned_documents.csv")
    cands_path = os.path.join(base_dir, "relation_candidates.csv")
    entities_path = os.path.join(base_dir, "entities.csv")
    meta_path = os.path.join(base_dir, "enriched_metadata.csv")
    out_path = os.path.join(base_dir, "relationships_raw.csv")
    
    df_doc = pd.read_csv(doc_path)
    df_cands = pd.read_csv(cands_path) if os.path.exists(cands_path) else pd.DataFrame()
    df_entities = pd.read_csv(entities_path)
    df_meta = pd.read_csv(meta_path)
    
    entity_map = {}
    for _, row in df_entities.iterrows():
        entity_map[row['original_name']] = row['canonical_name']
        
    relations = []
    
    # 1. Document -> Entity
    for _, row in df_meta.iterrows():
        skh = row.get('so_ky_hieu')
        if pd.isna(skh) or not str(skh).strip():
            continue
        skh = str(skh).strip()
        
        # BAN_HANH_BOI
        coquan = row.get('co_quan_ban_hanh')
        if not pd.isna(coquan) and str(coquan).strip() not in ["Chưa phân loại", "NULL", "nan", "None", ""]:
            for cq in str(coquan).split(','):
                cq = cq.strip()
                if cq:
                    canon = entity_map.get(cq, cq)
                    relations.append({
                        "source": skh,
                        "target": canon,
                        "relationship_type": "BAN_HANH_BOI",
                        "method": "Rule_based",
                        "confidence": "High",
                        "evidence": f"Trích xuất từ metadata: {cq}"
                    })
                    
        # KY_BOI
        nguoiky = row.get('nguoi_ky')
        if not pd.isna(nguoiky) and str(nguoiky).strip() not in ["Chưa phân loại", "NULL", "nan", "None", ""]:
            canon = entity_map.get(str(nguoiky).strip(), str(nguoiky).strip())
            relations.append({
                "source": skh,
                "target": canon,
                "relationship_type": "KY_BOI",
                "method": "Rule_based",
                "confidence": "High",
                "evidence": f"Trích xuất từ metadata: {nguoiky}"
            })
            
        # THUOC_LINH_VUC
        linhvuc = row.get('linh_vuc')
        if not pd.isna(linhvuc) and str(linhvuc).strip() not in ["Chưa phân loại", "NULL", "nan", "None", ""]:
            canon = entity_map.get(str(linhvuc).strip(), str(linhvuc).strip())
            relations.append({
                "source": skh,
                "target": canon,
                "relationship_type": "THUOC_LINH_VUC",
                "method": "Rule_based",
                "confidence": "High",
                "evidence": f"Trích xuất từ metadata: {linhvuc}"
            })
            
        # AP_DUNG_CHO
        dt = row.get('thong_tin_ap_dung')
        if not pd.isna(dt) and str(dt).strip() not in ["Chưa phân loại", "NULL", "nan", "None", ""]:
            canon = entity_map.get(str(dt).strip(), str(dt).strip())
            relations.append({
                "source": skh,
                "target": canon,
                "relationship_type": "AP_DUNG_CHO",
                "method": "Rule_based",
                "confidence": "High",
                "evidence": f"Trích xuất từ metadata: {dt}"
            })
            
    # 2. Document -> Document
    for _, row in df_cands.iterrows():
        source_skh = row.get('source_so_ky_hieu')
        target_skh = row.get('target_so_ky_hieu')
        trigger = str(row.get('trigger', '')).strip()
        evidence = str(row.get('evidence', '')).strip()
        
        if pd.isna(source_skh) or pd.isna(target_skh):
            continue
            
        if trigger == "Sửa đổi, bổ sung":
            rel_type = "SUA_DOI_BO_SUNG"
            relations.append({
                "source": source_skh,
                "target": target_skh,
                "relationship_type": rel_type,
                "method": "Rule_based",
                "confidence": "High",
                "evidence": evidence
            })
        elif trigger in ["Căn cứ", "Nhắc đến"]:
            rel_type = "THAM_CHIEU"
            relations.append({
                "source": source_skh,
                "target": target_skh,
                "relationship_type": rel_type,
                "method": "Rule_based",
                "confidence": "High",
                "evidence": evidence
            })
        elif trigger in ["Thay thế", "Bãi bỏ"]:
            # THAY_THE_BOI: Document cũ -> Document mới
            rel_type = "THAY_THE_BOI"
            relations.append({
                "source": target_skh,   # Document cũ
                "target": source_skh,   # Document mới
                "relationship_type": rel_type,
                "method": "Rule_based",
                "confidence": "High",
                "evidence": evidence
            })
            
    df_rel = pd.DataFrame(relations)
    if df_rel.empty:
        df_rel = pd.DataFrame(columns=["source", "target", "relationship_type", "method", "confidence", "evidence"])
    
    # Drop duplicates
    df_rel = df_rel.drop_duplicates(subset=["source", "target", "relationship_type"])
    
    # Drop empty source or target
    df_rel = df_rel[df_rel['source'].astype(bool) & df_rel['target'].astype(bool)]
    
    df_rel.to_csv(out_path, index=False, encoding='utf-8')
    
    counts = df_rel['relationship_type'].value_counts().to_dict()
    samples = df_rel.sample(n=min(10, len(df_rel))).to_dict(orient="records")
    
    report = {
        "counts": counts,
        "samples": samples
    }
    
    with open(os.path.join(base_dir, "step5_report.json"), "w", encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

if __name__ == '__main__':
    run_step5()
