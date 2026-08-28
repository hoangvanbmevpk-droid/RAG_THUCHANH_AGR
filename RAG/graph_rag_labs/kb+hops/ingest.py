import pandas as pd
from bs4 import BeautifulSoup
import re
import sys
import time
from sentence_transformers import SentenceTransformer
from neo4j import GraphDatabase

sys.stdout.reconfigure(encoding='utf-8')

URI = "bolt://localhost:7687"
AUTH = ("neo4j", "123456789") 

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

def process_document(doc_id, doc_title, html_content, model):
    blocks = parse_html_to_blocks(html_content)
    
    nodes = []
    edges = []
    
    # Nút gốc Document
    doc_node = {
        'id': f'doc_{doc_id}',
        'label': 'Document',
        'title': doc_title,
        'embedding': []
    }
    nodes.append(doc_node)
    
    current_chuong = None
    current_muc = None
    current_dieu = None
    previous_chunk_id = None
    chunk_counter = 1
    
    re_chuong = re.compile(r'^Chương\s+[IVXLCDM]+\b', re.IGNORECASE)
    re_muc = re.compile(r'^Mục\s+\d+\b', re.IGNORECASE)
    re_dieu = re.compile(r'^Điều\s+\d+\.', re.IGNORECASE)
    
    # Gom tất cả text để embed 1 lần cho nhanh
    texts_to_embed = [b['text'] for b in blocks]
    print(f"  -> Đang tạo Vector Nhúng cho {len(texts_to_embed)} chunks của tài liệu {doc_id}...")
    embeddings = model.encode(texts_to_embed)
    
    for idx, block in enumerate(blocks):
        text = block['text']
        embedding_list = embeddings[idx].tolist()
        
        is_chuong = re_chuong.match(text)
        is_muc = re_muc.match(text)
        is_dieu = re_dieu.match(text)
        
        if is_chuong:
            node_id = f'chuong_{doc_id}_{chunk_counter}'
            nodes.append({'id': node_id, 'label': 'Chunk', 'title_level': 'Chương', 'text': text, 'embedding': embedding_list})
            edges.append({'source': doc_node['id'], 'target': node_id, 'rel': 'PARENT_OF'})
            edges.append({'source': node_id, 'target': doc_node['id'], 'rel': 'PART_OF'})
            current_chuong = node_id
            current_muc = None
            current_dieu = None
            
        elif is_muc:
            node_id = f'muc_{doc_id}_{chunk_counter}'
            nodes.append({'id': node_id, 'label': 'Chunk', 'title_level': 'Mục', 'text': text, 'embedding': embedding_list})
            parent_id = current_chuong if current_chuong else doc_node['id']
            edges.append({'source': parent_id, 'target': node_id, 'rel': 'PARENT_OF'})
            edges.append({'source': node_id, 'target': doc_node['id'], 'rel': 'PART_OF'})
            current_muc = node_id
            current_dieu = None
            
        elif is_dieu:
            node_id = f'dieu_{doc_id}_{chunk_counter}'
            nodes.append({'id': node_id, 'label': 'Chunk', 'title_level': 'Điều', 'text': text, 'embedding': embedding_list})
            parent_id = current_muc if current_muc else (current_chuong if current_chuong else doc_node['id'])
            edges.append({'source': parent_id, 'target': node_id, 'rel': 'PARENT_OF'})
            edges.append({'source': node_id, 'target': doc_node['id'], 'rel': 'PART_OF'})
            current_dieu = node_id
            
        else:
            node_id = f'chunk_{doc_id}_{chunk_counter}'
            nodes.append({'id': node_id, 'label': 'Chunk', 'title_level': 'Nội dung', 'text': text, 'embedding': embedding_list})
            parent_id = current_dieu if current_dieu else (current_muc if current_muc else (current_chuong if current_chuong else doc_node['id']))
            edges.append({'source': parent_id, 'target': node_id, 'rel': 'PARENT_OF'})
            edges.append({'source': node_id, 'target': doc_node['id'], 'rel': 'PART_OF'})
            
            if previous_chunk_id:
                edges.append({'source': previous_chunk_id, 'target': node_id, 'rel': 'NEXT'})
            previous_chunk_id = node_id
            
        chunk_counter += 1
        
    return nodes, edges

def ingest_to_neo4j(driver, nodes, edges):
    with driver.session(database="kb-hops") as session: # Lưu ý: Cơ sở dữ liệu kb-hops cần được tạo từ trước
        print("  -> Đang ghi Nút (Nodes) vào Neo4j...")
        for node in nodes:
            if node['label'] == 'Document':
                session.run(
                    "MERGE (d:Document {id: $id}) SET d.title = $title",
                    id=node['id'], title=node['title']
                )
            elif node['label'] == 'Chunk':
                session.run(
                    "MERGE (c:Chunk {id: $id}) "
                    "SET c.text = $text, c.title_level = $title_level, c.embedding = $embedding",
                    id=node['id'], text=node['text'], title_level=node['title_level'], embedding=node['embedding']
                )
        
        print("  -> Đang ghi Quan hệ (Relationships) vào Neo4j...")
        for edge in edges:
            rel = edge['rel']
            # Chạy dynamic query tùy theo quan hệ
            query = (
                f"MATCH (a {{id: $source}}) "
                f"MATCH (b {{id: $target}}) "
                f"MERGE (a)-[:{rel}]->(b)"
            )
            session.run(query, source=edge['source'], target=edge['target'])

def main():
    print("1. Đang khởi tạo mô hình embedding trên CPU...")
    model = SentenceTransformer('thuannc/vi-distilled-msmarco-MiniLM-L12-cos-v5', device='cpu')
    
    print("2. Đang kết nối tới Neo4j...")
    driver = GraphDatabase.driver(URI, auth=AUTH)
    
    print("3. Đọc dữ liệu từ content.csv...")
    df = pd.read_csv('content.csv')
    df_meta = pd.read_csv('metadata.csv')
    
    print("\nBẮT ĐẦU NẠP 15 VĂN BẢN...")
    for idx, row in df.iterrows():
        doc_id = row['id']
        html_content = row['content_html']
        doc_title = df_meta[df_meta['id'] == doc_id]['title'].values[0] if doc_id in df_meta['id'].values else f"Văn bản {doc_id}"
        
        print(f"\n[{idx+1}/{len(df)}] Đang nạp: {doc_title}")
        nodes, edges = process_document(doc_id, doc_title, html_content, model)
        ingest_to_neo4j(driver, nodes, edges)
    
    # Xử lý quan hệ giữa các Document (ví dụ: CAN_CU, THAY_THE) từ relationships.csv
    print("4. Nạp các quan hệ tài liệu (Document-level Relationships)...")
    df_rels = pd.read_csv('relationships.csv')
    with driver.session(database="kb-hops") as session:
        for _, row in df_rels.iterrows():
            if pd.notna(row['doc_id']) and pd.notna(row['other_doc_id']) and pd.notna(row['relationship_type']):
                rel_type = str(row['relationship_type']).upper().strip()
                query = (
                    f"MATCH (a:Document {{id: $source}}) "
                    f"MATCH (b:Document {{id: $target}}) "
                    f"MERGE (a)-[:{rel_type}]->(b)"
                )
                session.run(query, source=f"doc_{row['doc_id']}", target=f"doc_{row['other_doc_id']}")
                
    driver.close()
    print("\n✅ HOÀN THÀNH QUÁ TRÌNH NẠP DỮ LIỆU!")

if __name__ == "__main__":
    main()
