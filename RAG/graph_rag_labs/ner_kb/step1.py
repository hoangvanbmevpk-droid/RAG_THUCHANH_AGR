import pandas as pd
from bs4 import BeautifulSoup
import os
import json
import re

def clean_html(html_str):
    if pd.isna(html_str) or not isinstance(html_str, str):
        return ""
    soup = BeautifulSoup(html_str, "html.parser")
    # Trích xuất text, dùng dấu cách để phân tách các thẻ
    text = soup.get_text(separator=" ", strip=True)
    # Chuẩn hóa khoảng trắng
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

def main():
    base_dir = r"c:\RAG_THUCHANH_AGR\RAG\graph_rag_labs\ner_kb"
    meta_path = os.path.join(base_dir, "metadata.csv")
    content_path = os.path.join(base_dir, "content.csv")
    out_path = os.path.join(base_dir, "cleaned_documents.csv")
    
    # 1. Đọc bằng pandas
    df_meta = pd.read_csv(meta_path)
    df_content = pd.read_csv(content_path)
    
    report = []
    # 2. Kiểm tra số dòng, số cột
    report.append(f"Metadata: {df_meta.shape[0]} dòng, {df_meta.shape[1]} cột")
    report.append(f"Content: {df_content.shape[0]} dòng, {df_content.shape[1]} cột")
    
    # 3. Kiểm tra duplicate id
    meta_dup = df_meta['id'].duplicated().sum()
    content_dup = df_content['id'].duplicated().sum()
    report.append(f"Duplicate IDs: Metadata ({meta_dup}), Content ({content_dup})")
    
    # 4. Kiểm tra id mismatch
    meta_ids = set(df_meta['id'])
    content_ids = set(df_content['id'])
    only_meta = meta_ids - content_ids
    only_content = content_ids - meta_ids
    id_mismatch = len(only_meta) + len(only_content)
    report.append(f"ID Mismatches: {id_mismatch} (Chỉ ở meta: {len(only_meta)}, Chỉ ở content: {len(only_content)})")
    
    # 5. Merge theo id
    df_merged = pd.merge(df_meta, df_content, on='id', how='inner')
    report.append(f"Số document sau khi merge: {df_merged.shape[0]}")
    
    # 6 & 7. Thống kê missing values (NULL, "", "Chưa phân loại")
    missing_stats = {}
    for col in df_meta.columns:
        if col == 'id': continue
        null_count = int(df_merged[col].isna().sum())
        # Chuyển về chuỗi trước khi so sánh
        col_str = df_merged[col].astype(str).str.strip()
        empty_count = int((col_str == "").sum())
        chua_phan_loai = int((col_str == "Chưa phân loại").sum())
        missing_stats[col] = f"NULL: {null_count}, Rỗng: {empty_count}, 'Chưa phân loại': {chua_phan_loai}"
    
    report.append("Thống kê missing values trên metadata:")
    for k, v in missing_stats.items():
        report.append(f" - {k}: {v}")
        
    # 8-11. Làm sạch html
    df_merged['content_clean'] = df_merged['content_html'].apply(clean_html)
    
    # 12. Lưu cleaned_documents.csv
    df_merged.to_csv(out_path, index=False, encoding='utf-8')
    
    # Check if empty content_clean
    empty_clean = int((df_merged['content_clean'] == "").sum())
    report.append(f"Số lượng document có content_clean bị rỗng: {empty_clean}")
    
    # Lấy 2 mẫu
    samples = []
    for idx, row in df_merged.head(2).iterrows():
        samples.append({
            "id": row['id'],
            "content_html_snippet": str(row['content_html'])[:150] + "...",
            "content_clean_snippet": str(row['content_clean'])[:150] + "..."
        })
        
    with open(os.path.join(base_dir, "step1_report.json"), "w", encoding='utf-8') as f:
        json.dump({
            "report": report,
            "samples": samples,
            "pass_conditions": {
                "cleaned_exists": os.path.exists(out_path),
                "doc_count": df_merged.shape[0],
                "no_lost_ids": int(id_mismatch) == 0,
                "clean_not_empty": int(empty_clean) == 0
            }
        }, f, ensure_ascii=False, indent=2)

if __name__ == '__main__':
    main()
