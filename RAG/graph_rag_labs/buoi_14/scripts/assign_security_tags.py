import pandas as pd
import json
import os

def assign_security_tags(input_path: str, output_path: str):
    print(f"Đang đọc dữ liệu từ: {input_path}")
    df = pd.read_csv(input_path)
    
    # Đảm bảo cột text và document_id (nếu có) là chuỗi
    if 'text' not in df.columns:
        print("Lỗi: Không tìm thấy cột 'text' trong dữ liệu.")
        return
        
    text_col = df['text'].astype(str).str.lower()
    doc_id_col = df['document_id'].astype(str).str.lower() if 'document_id' in df.columns else pd.Series([""] * len(df))
    
    hr_keywords = ["nhân sự", "lương thưởng", "tuyển dụng", "bổ nhiệm"]
    risk_keywords = ["tín dụng", "rủi ro", "hạn mức", "phê duyệt", "duyệt vay", "phê duyệt duyệt vay"]
    
    allowed_roles = []
    
    for i in range(len(df)):
        text_content = text_col.iloc[i]
        doc_id = doc_id_col.iloc[i]
        
        is_hr = any(kw in text_content for kw in hr_keywords) or any(kw in doc_id for kw in hr_keywords)
        is_risk = any(kw in text_content for kw in risk_keywords) or any(kw in doc_id for kw in risk_keywords)
        
        if is_hr:
            roles = ["Admin", "HR"]
        elif is_risk:
            roles = ["Admin", "Risk_Manager", "Staff"]
        else:
            roles = ["Admin", "HR", "Risk_Manager", "Staff", "Guest"]
            
        # Lưu dưới dạng chuỗi JSON để dễ parse lại hoặc import vào Neo4j
        allowed_roles.append(json.dumps(roles))
        
    df['allowed_roles'] = allowed_roles
    
    # Tạo thư mục nếu chưa tồn tại
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df.to_csv(output_path, index=False)
    print(f"Đã lưu dữ liệu phân quyền tới: {output_path}")
    
    # Kiểm tra
    print("\n--- KIỂM TRA DỮ LIỆU ---")
    
    # 1. Mọi dòng đều có ít nhất 1 role
    null_roles = df['allowed_roles'].isna().sum()
    empty_roles = df['allowed_roles'].apply(lambda x: len(json.loads(x)) == 0).sum()
    print(f"Số dòng thiếu quyền (Null): {null_roles}")
    print(f"Số dòng không có quyền (Empty List): {empty_roles}")
    
    # 2. Thống kê số lượng
    stats = df['allowed_roles'].value_counts()
    print("\nThống kê số lượng chunk theo phân quyền:")
    for role_str, count in stats.items():
        print(f"- {role_str}: {count} chunks")
        
    # 3. Hiển thị mẫu
    print("\nMẫu dữ liệu đại diện:")
    for role_str in stats.index[:3]:
        sample = df[df['allowed_roles'] == role_str].iloc[0]
        print(f"\nPhân quyền: {role_str}")
        print(f"Text snippet: {str(sample['text'])[:150]}...")

if __name__ == "__main__":
    input_file = r"c:\RAG_THUCHANH_AGR\RAG\graph_rag_labs\buoi_14\data\processed\chunks_normalized.csv"
    output_file = r"c:\RAG_THUCHANH_AGR\RAG\graph_rag_labs\buoi_14\data\processed\chunks_secure.csv"
    assign_security_tags(input_file, output_file)
