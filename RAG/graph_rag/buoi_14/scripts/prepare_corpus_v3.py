import os
import sys
import pandas as pd
import re
from bs4 import BeautifulSoup

sys.stdout.reconfigure(encoding='utf-8')

def is_formatting_table(table):
    all_cells = table.find_all(['td', 'th'])
    
    # c) bên trong có chứa một thẻ <table> khác
    if table.find('table'):
        return True
        
    # a) tổng số ô <= 1
    if len(all_cells) <= 1:
        return True
        
    # b) chỉ có 1 hàng VÀ số ô <= 2
    rows = table.find_all('tr', recursive=False) 
    # recursive=False for rows is tricky if there's tbody. Let's just find all tr and assume no nested tables (already handled by c)
    rows = table.find_all('tr')
    if len(rows) == 1 and len(all_cells) <= 2:
        return True
        
    # d) toàn bộ text dài hơn 5000 ký tự
    text_length = len(table.get_text(strip=True))
    if text_length > 5000:
        return True
        
    return False

def parse_html_to_blocks(html_str):
    soup = BeautifulSoup(html_str, 'html.parser')
    
    unwrapped_count = 0
    kept_count = 0
    
    # Unwrap formatting tables
    while True:
        found_formatting = False
        for table in soup.find_all('table'):
            if is_formatting_table(table):
                # Unwrap inner structure
                for tag in table.find_all(['td', 'th', 'tr', 'tbody', 'thead', 'tfoot']):
                    tag.unwrap()
                table.unwrap()
                unwrapped_count += 1
                found_formatting = True
                break
        if not found_formatting:
            break
            
    # Thu thập block
    blocks = []
    for tag in soup.find_all(['p', 'table', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6']):
        if tag.name != 'table' and tag.find_parent('table'):
            continue
            
        if tag.name == 'table':
            kept_count += 1
            rows = []
            for tr in tag.find_all('tr'):
                cells = [td.get_text(separator=' ', strip=True) for td in tr.find_all(['td', 'th'])]
                rows.append(" | ".join(cells))
            text = "[Bảng biểu]\n" + "\n".join(rows)
            blocks.append(text)
        else:
            text = tag.get_text(separator=' ', strip=True)
            text = re.sub(r'[ \t]+', ' ', text)
            if text:
                blocks.append(text)
                
    return blocks, unwrapped_count, kept_count

def main():
    base_dir = r"C:\RAG_THUCHANH_AGR\RAG\graph_rag_labs"
    kb_dir = os.path.join(base_dir, "kb+hops")
    out_dir = os.path.join(base_dir, "buoi_14", "data", "processed")
    out_file = os.path.join(out_dir, "chunks_normalized.csv")
    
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
    re_muc = re.compile(r'^Mục\s+\d+\b', re.IGNORECASE)
    re_dieu = re.compile(r'^Điều\s+\d+([a-zA-Z]*)\.', re.IGNORECASE)
    re_khoan = re.compile(r'^\d+\.\s')
    re_diem = re.compile(r'^[a-zđ]\)\s', re.IGNORECASE)
    
    records = []
    
    total_unwrapped = 0
    total_kept = 0
    
    chunk_44209_1 = ""
    
    for _, row in merged_df.iterrows():
        doc_id = str(row['id'])
        html = row.get('content_html', '')
        if pd.isna(html): html = ''
        
        blocks, unwrapped, kept = parse_html_to_blocks(html)
        total_unwrapped += unwrapped
        total_kept += kept
        
        current_chuong = ""
        current_muc = ""
        current_dieu = ""
        current_khoan = ""
        current_diem = ""
        
        for order, text in enumerate(blocks, 1):
            is_chuong = re_chuong.match(text)
            is_muc = re_muc.match(text)
            is_dieu = re_dieu.match(text)
            is_khoan = re_khoan.match(text)
            is_diem = re_diem.match(text)
            
            if text.startswith("[Bảng biểu]"):
                chunk_level = "Bảng biểu"
            elif is_chuong:
                current_chuong = text
                current_muc = ""
                current_dieu = ""
                current_khoan = ""
                current_diem = ""
                chunk_level = "Chương"
            elif is_muc:
                current_muc = text
                current_dieu = ""
                current_khoan = ""
                current_diem = ""
                chunk_level = "Mục"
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
                
            article_val = ""
            if current_dieu:
                m = re.match(r'^(Điều\s+\d+[a-zA-Z]*\.)', current_dieu, re.IGNORECASE)
                if m:
                    article_val = m.group(1).strip()
            
            chunk_id = f"{doc_id}_{order}"
            if chunk_id == "44209_1":
                chunk_44209_1 = text
                
            records.append({
                'chunk_id': chunk_id,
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
    level_dist = out_df['chunk_level'].value_counts().to_dict()
    
    os.makedirs(out_dir, exist_ok=True)
    out_df.to_csv(out_file, index=False, encoding='utf-8-sig')
    
    print("=== CORPUS PREP V3 ===")
    print(f"Tổng chunk: {total_chunks}, Tổng VB: {total_docs}, Trùng lặp: {dup_chunks}")
    print(f"Bảng unwrap: {total_unwrapped}, Bảng giữ nguyên: {total_kept}")
    print("Phân bố cấp độ:")
    for k, v in level_dist.items():
        print(f"  + {k}: {v}")
    print(f"\nNội dung mới của chunk 44209_1:\n{chunk_44209_1}")

if __name__ == "__main__":
    main()
