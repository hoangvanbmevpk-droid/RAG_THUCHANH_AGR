import os
import sys
import pandas as pd
import json
import re

sys.stdout.reconfigure(encoding='utf-8')

def main():
    base_dir = r"C:\RAG_THUCHANH_AGR\RAG\graph_rag_labs"
    in_file = os.path.join(base_dir, "buoi_14", "data", "processed", "chunks_normalized.csv")
    out_file = os.path.join(base_dir, "buoi_14", "data", "processed", "chunks_secure.csv")
    
    df = pd.read_csv(in_file, encoding='utf-8-sig')
    
    # Define roles
    role_hr = ["Admin", "HR"]
    role_risk = ["Admin", "Risk_Manager", "Staff"]
    role_public = ["Admin", "HR", "Risk_Manager", "Staff", "Guest"]
    
    # Define patterns
    # Using \b to match whole words/phrases where applicable, though Vietnamese words with spaces are tricky.
    # It's safer to just do simple string matching but ignoring case.
    hr_keywords = ["tiền lương", "thù lao", "bổ nhiệm", "miễn nhiệm", "hợp đồng lao động", "tuyển dụng"]
    risk_keywords = ["rủi ro tín dụng", "tỷ lệ an toàn vốn", "nợ xấu", "hạn mức", "trích lập dự phòng"]
    
    allowed_roles = []
    tag_reasons = []
    
    for idx, row in df.iterrows():
        text = str(row.get('text', '')).lower()
        title = str(row.get('title', '')).lower()
        
        content_to_check = text + " " + title
        
        has_hr = any(kw in content_to_check for kw in hr_keywords)
        has_risk = any(kw in content_to_check for kw in risk_keywords)
        
        # Mức phân quyền: NOI_BO_NHAN_SU (2 roles) là chặt nhất, HAN_CHE_RUI_RO (3 roles), CONG_KHAI (5 roles).
        if has_hr and has_risk:
            # Chọn mức chặt hơn (HR)
            allowed_roles.append(json.dumps(role_hr))
            tag_reasons.append("Chứa từ khóa nhân sự và rủi ro -> Chọn mức chặt hơn (HR)")
        elif has_hr:
            allowed_roles.append(json.dumps(role_hr))
            matched_kws = [kw for kw in hr_keywords if kw in content_to_check]
            tag_reasons.append(f"Từ khóa nhân sự: {', '.join(matched_kws)}")
        elif has_risk:
            allowed_roles.append(json.dumps(role_risk))
            matched_kws = [kw for kw in risk_keywords if kw in content_to_check]
            tag_reasons.append(f"Từ khóa rủi ro: {', '.join(matched_kws)}")
        else:
            allowed_roles.append(json.dumps(role_public))
            tag_reasons.append("Không chứa từ khóa nhạy cảm -> CÔNG KHAI")
            
    df['allowed_roles'] = allowed_roles
    df['tag_reason'] = tag_reasons
    
    # Validation
    if df['allowed_roles'].isna().sum() > 0 or (df['allowed_roles'] == '[]').sum() > 0:
        print("LỖI: Có chunk bị gán allowed_roles rỗng!")
        return
        
    public_count = (df['allowed_roles'] == json.dumps(role_public)).sum()
    public_ratio = public_count / len(df) * 100
    
    if public_ratio < 50:
        print(f"LỖI: Tỉ lệ CÔNG KHAI quá thấp ({public_ratio:.2f}% < 50%). Từ khóa vẫn còn quá rộng!")
        return
        
    df.to_csv(out_file, index=False, encoding='utf-8-sig')
    
    print("=== BÁO CÁO PHÂN LOẠI BẢO MẬT ===")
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
    
    print("\n=== SAMPLES ===")
    for target_role in [role_hr, role_risk, role_public]:
        target_str = json.dumps(target_role)
        sample = df[df['allowed_roles'] == target_str].iloc[0]
        print(f"\n[{sample['chunk_id']}] Roles: {target_str}")
        print(f"Reason: {sample['tag_reason']}")
        preview = sample['text'][:100].replace('\n', ' ')
        print(f"Text: {preview}...")

if __name__ == "__main__":
    main()
