import pandas as pd
import re
import os
import json

def extract_candidates():
    base_dir = r"c:\RAG_THUCHANH_AGR\RAG\graph_rag_labs\ner_kb"
    input_path = os.path.join(base_dir, "cleaned_documents.csv")
    out_path = os.path.join(base_dir, "relation_candidates.csv")
    
    df = pd.read_csv(input_path)
    
    # Regex to match Vietnamese legal document numbers
    # e.g., 32/2024/QH15, 73/2016/NĐ-CP, 52/VBHN-NHNN
    # Lookbehind and lookahead to avoid partial matches
    so_ky_hieu_pattern = re.compile(r"(?<!\w)(\d+/(?:\d{4}/)?[A-ZĐ]+(?:-[A-ZĐ]+)*)(?!\w)", re.IGNORECASE)
    
    triggers = {
        r"căn cứ": "Căn cứ",
        r"sửa đổi|bổ sung": "Sửa đổi, bổ sung",
        r"bãi bỏ": "Bãi bỏ",
        r"thay thế": "Thay thế"
    }
    
    candidates = []
    
    for idx, row in df.iterrows():
        source_id = str(row['id'])
        source_so_ky_hieu = str(row['so_ky_hieu']).strip()
        content = str(row['content_clean'])
        
        if pd.isna(content) or not content:
            continue
            
        # Split content into sentences/clauses
        # Splitting by . ! ? ; followed by space
        sentences = re.split(r'(?<=[.!?;])\s+', content)
        
        for sentence in sentences:
            if not sentence.strip():
                continue
                
            matches = so_ky_hieu_pattern.findall(sentence)
            if not matches:
                continue
                
            for match in matches:
                target_so_ky_hieu = match.strip().upper()
                
                # Loại self-referencing
                if target_so_ky_hieu == source_so_ky_hieu.upper():
                    continue
                    
                # Find triggers in the sentence
                sentence_lower = sentence.lower()
                matched_trigger = "Nhắc đến"
                
                # Priority: Căn cứ, Thay thế, Bãi bỏ, Sửa đổi bổ sung
                for pattern, trigger_name in triggers.items():
                    if re.search(pattern, sentence_lower):
                        matched_trigger = trigger_name
                        break
                        
                candidates.append({
                    "source_id": source_id,
                    "source_so_ky_hieu": source_so_ky_hieu,
                    "target_so_ky_hieu": target_so_ky_hieu,
                    "trigger": matched_trigger,
                    "evidence": sentence.strip()
                })
                
    df_candidates = pd.DataFrame(candidates)
    
    report = []
    if not df_candidates.empty:
        # Drop duplicates
        # If same source, target and trigger, keep the first evidence
        df_candidates = df_candidates.drop_duplicates(subset=["source_id", "target_so_ky_hieu", "trigger"])
        
        df_candidates.to_csv(out_path, index=False, encoding='utf-8')
        
        report.append(f"Tổng số candidate: {len(df_candidates)}")
        
        trigger_counts = df_candidates['trigger'].value_counts()
        report.append("Số candidate theo trigger:")
        for t, c in trigger_counts.items():
            report.append(f" - {t}: {c}")
            
        samples = df_candidates.head(10).to_dict('records')
    else:
        df_candidates = pd.DataFrame(columns=["source_id", "source_so_ky_hieu", "target_so_ky_hieu", "trigger", "evidence"])
        df_candidates.to_csv(out_path, index=False, encoding='utf-8')
        report.append("Tổng số candidate: 0")
        samples = []
        
    with open(os.path.join(base_dir, "step2_report.json"), "w", encoding='utf-8') as f:
        json.dump({
            "report": report,
            "samples": samples,
            "pass_conditions": {
                "exists": bool(os.path.exists(out_path)),
                "no_dup": bool(df_candidates.duplicated(subset=["source_id", "target_so_ky_hieu", "trigger"]).sum() == 0) if not df_candidates.empty else True,
                "evidence_not_empty": bool((df_candidates['evidence'] == "").sum() == 0) if not df_candidates.empty else True,
                "count": int(len(df_candidates))
            }
        }, f, ensure_ascii=False, indent=2)

if __name__ == '__main__':
    extract_candidates()
