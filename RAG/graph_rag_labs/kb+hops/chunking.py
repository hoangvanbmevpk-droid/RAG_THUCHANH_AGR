import pandas as pd
from bs4 import BeautifulSoup
import re
import sys

# Đảm bảo hiển thị đúng tiếng Việt trên console
sys.stdout.reconfigure(encoding='utf-8')

def parse_html_to_blocks(html_content):
    soup = BeautifulSoup(html_content, 'html.parser')
    blocks = []
    
    for tag in soup.find_all(['p', 'table', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6']):
        if tag.name == 'table':
            text = "[Bảng biểu] " + " ".join(tag.stripped_strings)
            blocks.append({'type': 'table', 'text': text})
        else:
            text = tag.get_text(separator=" ", strip=True)
            if text:
                blocks.append({'type': 'text', 'text': text})
    return blocks

def process_document(doc_id, doc_title, html_content):
    blocks = parse_html_to_blocks(html_content)
    
    nodes = []
    edges = []
    
    # Nút gốc Document
    doc_node = {
        'id': f'doc_{doc_id}',
        'label': 'Document',
        'title': doc_title
    }
    nodes.append(doc_node)
    
    current_chuong = None
    current_muc = None
    current_dieu = None
    
    previous_chunk_id = None
    chunk_counter = 1
    
    # Biểu thức chính quy nhận diện tiêu đề
    re_chuong = re.compile(r'^Chương\s+[IVXLCDM]+\b', re.IGNORECASE)
    re_muc = re.compile(r'^Mục\s+\d+\b', re.IGNORECASE)
    re_dieu = re.compile(r'^Điều\s+\d+\.', re.IGNORECASE)
    
    for block in blocks:
        text = block['text']
        
        # Xác định cấp độ (level) của block hiện tại
        is_chuong = re_chuong.match(text)
        is_muc = re_muc.match(text)
        is_dieu = re_dieu.match(text)
        
        if is_chuong:
            node_id = f'chuong_{doc_id}_{chunk_counter}'
            nodes.append({'id': node_id, 'label': 'Chương', 'text': text})
            edges.append({'source': doc_node['id'], 'target': node_id, 'rel': 'PARENT_OF'})
            edges.append({'source': node_id, 'target': doc_node['id'], 'rel': 'PART_OF'})
            
            current_chuong = node_id
            current_muc = None
            current_dieu = None
            
        elif is_muc:
            node_id = f'muc_{doc_id}_{chunk_counter}'
            nodes.append({'id': node_id, 'label': 'Mục', 'text': text})
            parent_id = current_chuong if current_chuong else doc_node['id']
            edges.append({'source': parent_id, 'target': node_id, 'rel': 'PARENT_OF'})
            edges.append({'source': node_id, 'target': doc_node['id'], 'rel': 'PART_OF'})
            
            current_muc = node_id
            current_dieu = None
            
        elif is_dieu:
            node_id = f'dieu_{doc_id}_{chunk_counter}'
            nodes.append({'id': node_id, 'label': 'Điều', 'text': text})
            
            if current_muc:
                parent_id = current_muc
            elif current_chuong:
                parent_id = current_chuong
            else:
                parent_id = doc_node['id']
                
            edges.append({'source': parent_id, 'target': node_id, 'rel': 'PARENT_OF'})
            edges.append({'source': node_id, 'target': doc_node['id'], 'rel': 'PART_OF'})
            
            current_dieu = node_id
            
        else:
            # Block nội dung thông thường (đoạn văn, bảng biểu)
            node_id = f'chunk_{doc_id}_{chunk_counter}'
            nodes.append({'id': node_id, 'label': 'Chunk', 'text': text, 'type': block['type']})
            
            if current_dieu:
                parent_id = current_dieu
            elif current_muc:
                parent_id = current_muc
            elif current_chuong:
                parent_id = current_chuong
            else:
                parent_id = doc_node['id']
                
            edges.append({'source': parent_id, 'target': node_id, 'rel': 'PARENT_OF'})
            edges.append({'source': node_id, 'target': doc_node['id'], 'rel': 'PART_OF'})
            
            # Quan hệ NEXT giữa các Chunk
            if previous_chunk_id:
                edges.append({'source': previous_chunk_id, 'target': node_id, 'rel': 'NEXT'})
            previous_chunk_id = node_id
            
        chunk_counter += 1
        
    return nodes, edges

def print_sample_results():
    df = pd.read_csv('content.csv')
    df_meta = pd.read_csv('metadata.csv')
    
    # Lấy tài liệu đầu tiên làm mẫu
    sample_id = df.iloc[0]['id']
    sample_html = df.iloc[0]['content_html']
    
    # Lấy title từ metadata (nếu có)
    sample_title = f"Văn bản {sample_id}"
    try:
        sample_title = df_meta[df_meta['id'] == sample_id]['title'].values[0]
    except Exception:
        pass
    
    print(f"=== KẾT QUẢ PHÂN TÁCH MẪU CHO TÀI LIỆU: {sample_title} ===")
    
    nodes, edges = process_document(sample_id, sample_title, sample_html)
    
    print("\n--- 1. Cấu trúc Nút (Nodes) ---")
    for node in nodes[:20]: # In 20 nút đầu tiên để minh họa
        if node['label'] == 'Document':
            print(f"[{node['label']}] ID: {node['id']} - Title: {node['title']}")
        else:
            text_preview = node['text'][:100].replace('\n', ' ')
            if len(node['text']) > 100: text_preview += "..."
            print(f"[{node['label']}] ID: {node['id']} - Text: {text_preview}")
            
    print("\n--- 2. Cấu trúc Quan hệ (Relationships) ---")
    # In ra một số quan hệ PARENT_OF và PART_OF
    parent_of_edges = [e for e in edges if e['rel'] == 'PARENT_OF']
    part_of_edges = [e for e in edges if e['rel'] == 'PART_OF']
    next_edges = [e for e in edges if e['rel'] == 'NEXT']
    
    print(">> Mối quan hệ phân cấp (PARENT_OF):")
    for e in parent_of_edges[:10]:
        print(f"   {e['source']} -[PARENT_OF]-> {e['target']}")
        
    print("\n>> Mối quan hệ tới tài liệu gốc (PART_OF):")
    for e in part_of_edges[:5]:
        print(f"   {e['source']} -[PART_OF]-> {e['target']}")
        
    print("\n>> Mối quan hệ luồng đọc (NEXT):")
    for e in next_edges[:5]:
        print(f"   {e['source']} -[NEXT]-> {e['target']}")

if __name__ == "__main__":
    print_sample_results()
