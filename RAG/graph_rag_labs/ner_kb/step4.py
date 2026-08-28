import pandas as pd
import json
import unicodedata
import os
import re

def normalize_unicode_whitespace(text):
    if pd.isna(text):
        return ""
    text = str(text)
    text = unicodedata.normalize('NFC', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text

ALIAS_MAP = {
    "nhnn": "Ngân hàng Nhà nước Việt Nam",
    "nhnn vn": "Ngân hàng Nhà nước Việt Nam",
    "ngân hàng nhà nước": "Ngân hàng Nhà nước Việt Nam",
    "ngân hàng nn": "Ngân hàng Nhà nước Việt Nam",
    "ubnd": "Ủy ban nhân dân",
    "cp": "Chính phủ",
    "chính phu": "Chính phủ",
    "qh": "Quốc hội",
    "btc": "Bộ Tài chính",
    "bộ tc": "Bộ Tài chính",
    "bkhđt": "Bộ Kế hoạch và Đầu tư",
    "bnnptnt": "Bộ Nông nghiệp và Phát triển nông thôn",
    "bộ lđtbxh": "Bộ Lao động - Thương binh và Xã hội"
}

def get_canonical_name(name):
    norm_name = name.lower()
    if norm_name in ALIAS_MAP:
        return ALIAS_MAP[norm_name]
    return name

def run_step4():
    base_dir = r"c:\RAG_THUCHANH_AGR\RAG\graph_rag_labs\ner_kb"
    raw_entities_path = os.path.join(base_dir, "extracted_entities_raw.csv")
    enriched_meta_path = os.path.join(base_dir, "enriched_metadata.csv")
    out_path = os.path.join(base_dir, "entities.csv")
    
    if os.path.exists(raw_entities_path):
        df_raw = pd.read_csv(raw_entities_path)
    else:
        df_raw = pd.DataFrame(columns=["id", "entity", "entity_type", "source", "method", "confidence", "evidence"])
        
    df_meta = pd.read_csv(enriched_meta_path)
    
    all_entities = []
    
    # 1. raw entities
    if not df_raw.empty:
        for _, row in df_raw.iterrows():
            ent = normalize_unicode_whitespace(row.get('entity', ''))
            etype = row.get('entity_type', '')
            if ent:
                all_entities.append({"original_name": ent, "entity_type": etype})
                
    # 2. metadata
    for _, row in df_meta.iterrows():
        co_quan = normalize_unicode_whitespace(row.get('co_quan_ban_hanh', ''))
        if co_quan and co_quan not in ["Chưa phân loại", "NULL", "nan", "None"]:
            for cq in co_quan.split(','):
                cq = cq.strip()
                if cq:
                    all_entities.append({"original_name": cq, "entity_type": "CoQuan"})
            
        nguoi_ky = normalize_unicode_whitespace(row.get('nguoi_ky', ''))
        if nguoi_ky and nguoi_ky not in ["Chưa phân loại", "NULL", "nan", "None"]:
            all_entities.append({"original_name": nguoi_ky, "entity_type": "NguoiKy"})
            
        linh_vuc = normalize_unicode_whitespace(row.get('linh_vuc', ''))
        if linh_vuc and linh_vuc not in ["Chưa phân loại", "NULL", "nan", "None"]:
            all_entities.append({"original_name": linh_vuc, "entity_type": "LinhVuc"})
            
        dt = normalize_unicode_whitespace(row.get('thong_tin_ap_dung', ''))
        if dt and dt not in ["Chưa phân loại", "NULL", "nan", "None"]:
            all_entities.append({"original_name": dt, "entity_type": "DoiTuongApDung"})
            
        skh = normalize_unicode_whitespace(row.get('so_ky_hieu', ''))
        if skh:
             all_entities.append({"original_name": skh, "entity_type": "VanBan"})
             
    df_all = pd.DataFrame(all_entities)
    df_all = df_all[df_all['original_name'] != '']
    
    df_unique = df_all.drop_duplicates(subset=["original_name", "entity_type"]).copy()
    count_before = len(df_unique)
    
    canonical_names = []
    merged_aliases = []
    
    for _, row in df_unique.iterrows():
        orig = row['original_name']
        etype = row['entity_type']
        canon = get_canonical_name(orig)
        
        # Simple fix for all caps
        if orig.isupper() and etype in ['CoQuan', 'NguoiKy', 'LinhVuc'] and canon == orig:
            canon = orig.title()
            
        canonical_names.append(canon)
        if canon != orig:
            merged_aliases.append(f"{orig} -> {canon}")
            
    df_unique['canonical_name'] = canonical_names
    
    count_after = len(df_unique.drop_duplicates(subset=["canonical_name", "entity_type"]))
    
    df_final = df_unique.drop_duplicates(subset=["original_name", "canonical_name", "entity_type"])
    
    df_final.to_csv(out_path, index=False, encoding='utf-8')
    
    samples = df_final.sample(n=min(10, len(df_final))).to_dict(orient="records")
    
    report = {
        "count_before": count_before,
        "count_after": count_after,
        "merged_aliases": list(set(merged_aliases)),
        "samples": samples
    }
    
    with open(os.path.join(base_dir, "step4_report.json"), "w", encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

if __name__ == '__main__':
    run_step4()
