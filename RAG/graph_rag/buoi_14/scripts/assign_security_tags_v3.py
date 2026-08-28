import os
import sys
import pandas as pd
import json

sys.stdout.reconfigure(encoding='utf-8')

def main():
    base_dir = r"C:\RAG_THUCHANH_AGR\RAG\graph_rag_labs"
    in_file = os.path.join(base_dir, "buoi_14", "data", "processed", "chunks_normalized.csv")
    out_file = os.path.join(base_dir, "buoi_14", "data", "processed", "chunks_secure.csv")
    
    df = pd.read_csv(in_file, encoding='utf-8-sig')
    
    role_hr = ["Admin", "HR"]
    role_risk = ["Admin", "Risk_Manager", "Staff"]
    role_public = ["Admin", "HR", "Risk_Manager", "Staff", "Guest"]
    
    hr_keywords_doc = ["nhân sự", "tiền lương", "lao động", "cán bộ"]
    risk_keywords_doc = ["an toàn vốn", "rủi ro", "phân loại nợ", "dự phòng rủi ro"]
    
    hr_keywords_chunk = ["tiền lương", "thù lao", "bổ nhiệm", "miễn nhiệm", "hợp đồng lao động", "tuyển dụng"]
    risk_keywords_chunk = ["rủi ro tín dụng", "tỷ lệ an toàn vốn", "nợ xấu", "hạn mức", "trích lập dự phòng"]
    
    allowed_roles = []
    tag_reasons = []
    
    for idx, row in df.iterrows():
        text = str(row.get('text', '')).lower()
        title = str(row.get('title', '')).lower()
        so_ky_hieu = str(row.get('so_ky_hieu', '')).lower()
        
        doc_header = title + " " + so_ky_hieu
        
        # Tầng văn bản
        doc_has_hr = any(kw in doc_header for kw in hr_keywords_doc)
        doc_has_risk = any(kw in doc_header for kw in risk_keywords_doc)
        
        # Tầng chunk
        chunk_has_hr = any(kw in text for kw in hr_keywords_chunk)
        chunk_has_risk = any(kw in text for kw in risk_keywords_chunk)
        
        # Determine strictness: HR > RISK > PUBLIC
        is_hr = doc_has_hr or chunk_has_hr
        is_risk = doc_has_risk or chunk_has_risk
        
        if is_hr:
            allowed_roles.append(json.dumps(role_hr))
            reasons = []
            if doc_has_hr:
                matched_doc = [kw for kw in hr_keywords_doc if kw in doc_header]
                reasons.append(f"Tầng VB có khóa NS ({','.join(matched_doc)})")
            if chunk_has_hr:
                matched_chunk = [kw for kw in hr_keywords_chunk if kw in text]
                reasons.append(f"Tầng Chunk có khóa NS ({','.join(matched_chunk)})")
            tag_reasons.append(" | ".join(reasons))
            
        elif is_risk:
            allowed_roles.append(json.dumps(role_risk))
            reasons = []
            if doc_has_risk:
                matched_doc = [kw for kw in risk_keywords_doc if kw in doc_header]
                reasons.append(f"Tầng VB có khóa RR ({','.join(matched_doc)})")
            if chunk_has_risk:
                matched_chunk = [kw for kw in risk_keywords_chunk if kw in text]
                reasons.append(f"Tầng Chunk có khóa RR ({','.join(matched_chunk)})")
            tag_reasons.append(" | ".join(reasons))
            
        else:
            allowed_roles.append(json.dumps(role_public))
            tag_reasons.append("Không chứa từ khóa nhạy cảm -> CÔNG KHAI")
            
    df['allowed_roles'] = allowed_roles
    df['tag_reason'] = tag_reasons
    
    empty_roles = df['allowed_roles'].isna().sum() + (df['allowed_roles'] == '[]').sum()
    
    df.to_csv(out_file, index=False, encoding='utf-8-sig')
    
    print("\n=== SECURITY TAGS V3 ===")
    print(f"Số dòng allowed_roles rỗng: {empty_roles}")
    
    stats = df['allowed_roles'].value_counts()
    for role_str, count in stats.items():
        if role_str == json.dumps(role_public):
            label = "CONG_KHAI"
        elif role_str == json.dumps(role_hr):
            label = "NOI_BO_NHAN_SU"
        else:
            label = "HAN_CHE_RUI_RO"
        print(f"- {label}: {count} chunks ({count/len(df)*100:.2f}%)")
        
    print("\n=== QUYỀN TRUY CẬP THEO VAI TRÒ ===")
    total_chunks = len(df)
    admin_can_read = total_chunks
    hr_can_read = (df['allowed_roles'] == json.dumps(role_public)).sum() + (df['allowed_roles'] == json.dumps(role_hr)).sum()
    risk_can_read = (df['allowed_roles'] == json.dumps(role_public)).sum() + (df['allowed_roles'] == json.dumps(role_risk)).sum()
    guest_can_read = (df['allowed_roles'] == json.dumps(role_public)).sum()
    
    print(f"- Admin: {admin_can_read/total_chunks*100:.2f}% corpus")
    print(f"- HR: {hr_can_read/total_chunks*100:.2f}% corpus")
    print(f"- Risk_Manager & Staff: {risk_can_read/total_chunks*100:.2f}% corpus")
    print(f"- Guest: {guest_can_read/total_chunks*100:.2f}% corpus")
    
    # Bảng chéo văn bản x mức
    print("\n=== CROSS TAB (VĂN BẢN x MỨC) ===")
    def map_level(r):
        if r == json.dumps(role_hr): return 'NOI_BO_NHAN_SU'
        if r == json.dumps(role_risk): return 'HAN_CHE_RUI_RO'
        return 'CONG_KHAI'
    df['level_name'] = df['allowed_roles'].apply(map_level)
    cross = pd.crosstab(df['document_id'], df['level_name'])
    print(cross.to_string())

if __name__ == "__main__":
    main()
