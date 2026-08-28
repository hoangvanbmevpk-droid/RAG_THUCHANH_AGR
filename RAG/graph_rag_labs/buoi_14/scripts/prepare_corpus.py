import os
import sys
import pandas as pd
import re
from bs4 import BeautifulSoup

sys.stdout.reconfigure(encoding='utf-8')

def parse_html_to_blocks(html_str):
    soup = BeautifulSoup(html_str, 'html.parser')
    
    # 1. Xử lý các bảng dàn trang (formatting tables)
    # Bảng dàn trang là bảng chỉ có 1 ô (len(cells) <= 1)
    # Ta sẽ unwrap chúng để lấy nội dung bên trong, tránh hiểu lầm là bảng dữ liệu
    for table in soup.find_all('table'):
        cells = table.find_all(['td', 'th'])
        if len(cells) <= 1:
            # Unwrap td, th, tr, tbody, thead, tfoot, table
            for tag in table.find_all(['td', 'th', 'tr', 'tbody', 'thead', 'tfoot']):
                tag.unwrap()
            table.unwrap()
            
    # 2. Thu thập các block
    blocks = []
    for tag in soup.find_all(['p', 'table', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6']):
        # Nếu tag nằm trong 1 bảng dữ liệu, bỏ qua vì ta sẽ lấy nguyên bảng cùng lúc
        if tag.name != 'table' and tag.find_parent('table'):
            continue
            
        if tag.name == 'table':
            # Bảng dữ liệu thật
            rows = []
            for tr in tag.find_all('tr'):
                cells = [td.get_text(separator=' ', strip=True) for td in tr.find_all(['td', 'th'])]
                rows.append(" | ".join(cells))
            text = "[Bảng biểu]\n" + "\n".join(rows)
            blocks.append(text)
        else:
            text = tag.get_text(separator=' ', strip=True)
            # Thay thế nhiều khoảng trắng thành 1
            text = re.sub(r'[ \t]+', ' ', text)
            if text:
                blocks.append(text)
                
    return blocks

def main():
    base_dir = r"C:\RAG_THUCHANH_AGR\RAG\graph_rag_labs"
    kb_dir = os.path.join(base_dir, "kb+hops")
    out_dir = os.path.join(base_dir, "buoi_14", "data", "processed")
    out_file = os.path.join(out_dir, "chunks_normalized.csv")
    
    # Đọc dữ liệu
    try:
        content_df = pd.read_csv(os.path.join(kb_dir, "content.csv"), encoding='utf-8-sig')
    except:
        content_df = pd.read_csv(os.path.join(kb_dir, "content.csv"), encoding='utf-8')
        
    try:
        metadata_df = pd.read_csv(os.path.join(kb_dir, "metadata.csv"), encoding='utf-8-sig')
    except:
        metadata_df = pd.read_csv(os.path.join(kb_dir, "metadata.csv"), encoding='utf-8')
    
    merged_df = pd.merge(content_df, metadata_df, on='id', how='left')
    
    re_chuong = re.compile(r'^Chương\s+[IVXLCDM]+\b', re.IGNORECASE)
    re_dieu = re.compile(r'^Điều\s+\d+([a-zA-Z]*)\.', re.IGNORECASE)
    re_khoan = re.compile(r'^\d+\.\s')
    re_diem = re.compile(r'^[a-zđ]\)\s', re.IGNORECASE)
    
    records = []
    
    print("Đang tiến hành tách chunk từ nội dung HTML...")
    for _, row in merged_df.iterrows():
        doc_id = str(row['id'])
        html = row.get('content_html', '')
        if pd.isna(html): html = ''
        
        blocks = parse_html_to_blocks(html)
        
        current_chuong = ""
        current_dieu = ""
        current_khoan = ""
        current_diem = ""
        
        for order, text in enumerate(blocks, 1):
            is_chuong = re_chuong.match(text)
            is_dieu = re_dieu.match(text)
            is_khoan = re_khoan.match(text)
            is_diem = re_diem.match(text)
            
            if is_chuong:
                current_chuong = text
                current_dieu = ""
                current_khoan = ""
                current_diem = ""
                chunk_level = "Chương"
            elif is_dieu:
                current_dieu = text
                current_khoan = ""
                current_diem = ""
                chunk_level = "Điều"
            elif is_khoan:
                current_khoan = text
                current_diem = ""
                chunk_level = "Khoản"
            elif is_diem:
                current_diem = text
                chunk_level = "Điểm"
            else:
                chunk_level = "Nội dung"
                
            # Trích xuất Điều tương ứng
            article_val = ""
            if current_dieu:
                m = re.match(r'^(Điều\s+\d+[a-zA-Z]*\.)', current_dieu, re.IGNORECASE)
                if m:
                    article_val = m.group(1).strip()
            
            records.append({
                'chunk_id': f"{doc_id}_{order}",
                'document_id': doc_id,
                'text': text,
                'so_ky_hieu': row.get('so_ky_hieu', ''),
                'article': article_val,
                'chunk_level': chunk_level,
                'chunk_order': order,
                'title': row.get('title', ''),
                'document_type': row.get('loai_van_ban', '')
            })
            
    out_df = pd.DataFrame(records)
    
    total_chunks = len(out_df)
    total_docs = out_df['document_id'].nunique()
    dup_chunks = out_df.duplicated(subset=['chunk_id']).sum()
    article_ratio = (out_df['article'] != '').mean() * 100
    level_dist = out_df['chunk_level'].value_counts().to_dict()
    chunks_per_doc = out_df.groupby('document_id').size().to_dict()
    
    print("\n=== KẾT QUẢ CHUẨN HOÁ CORPUS V2 ===")
    print(f"- Tổng số chunk: {total_chunks}")
    print(f"- Tổng số văn bản: {total_docs}")
    print(f"- Số chunk_id trùng nhau: {dup_chunks}")
    print(f"- Tỉ lệ chunk có article khác rỗng: {article_ratio:.2f}%")
    print("- Phân bố chunk theo chunk_level:")
    for k, v in level_dist.items():
        print(f"  + {k}: {v}")
    print("- Số chunk của từng văn bản:")
    for k, v in chunks_per_doc.items():
        print(f"  + Văn bản {k}: {v} chunks")
        
    os.makedirs(out_dir, exist_ok=True)
    out_df.to_csv(out_file, index=False, encoding='utf-8-sig')
    print(f"\nĐã ghi ra file: {out_file}")

if __name__ == "__main__":
    main()
