import os
import json
import pandas as pd
from dotenv import load_dotenv
from neo4j import GraphDatabase

# 1. Đọc cấu hình từ .env
load_dotenv()
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE", "neo4j")

def load_secure_kg(csv_path: str, rel_path: str):
    print(f"Đang kết nối tới Neo4j tại {NEO4J_URI}...")
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    
    print(f"Đang đọc dữ liệu từ {csv_path}...")
    df = pd.read_csv(csv_path, encoding='utf-8-sig')
    rel_df = pd.read_csv(rel_path, encoding='utf-8-sig')
    
    # Chuẩn bị dữ liệu cho Neo4j
    chunks_data = []
    for _, row in df.iterrows():
        chunks_data.append({
            'chunk_id': str(row['chunk_id']),
            'document_id': str(row['document_id']),
            'allowed_roles': json.loads(row['allowed_roles']),
            'chunk_order': int(row['chunk_order']),
            'so_ky_hieu': str(row['so_ky_hieu']) if not pd.isna(row['so_ky_hieu']) else ''
        })
    
    print(f"Bắt đầu nạp {len(chunks_data)} records vào Neo4j...")
    
    with driver.session(database=NEO4J_DATABASE) as session:
        # Nạp nodes và quan hệ CONTAINS
        merge_query = """
        UNWIND $chunks AS chunk
        
        // Xử lý node VanBan
        MERGE (v:VanBan {id: chunk.document_id})
        SET v.rbac_session = 'buoi_15',
            v.so_ky_hieu = chunk.so_ky_hieu
        
        // Xử lý node DieuKhoan
        MERGE (d:DieuKhoan {id: chunk.chunk_id})
        SET d.allowed_roles = chunk.allowed_roles,
            d.rbac_session = 'buoi_15',
            d.document_id = chunk.document_id,
            d.chunk_order = chunk.chunk_order
            
        // Tạo quan hệ CONTAINS
        MERGE (v)-[:CONTAINS]->(d)
        """
        session.run(merge_query, chunks=chunks_data)
        print("Đã nạp nodes VanBan, DieuKhoan và quan hệ CONTAINS.")
        
        # Nạp quan hệ NEXT
        print("Đang tạo quan hệ NEXT giữa các DieuKhoan...")
        next_query = """
        MATCH (d1:DieuKhoan {rbac_session: 'buoi_15'})
        MATCH (d2:DieuKhoan {rbac_session: 'buoi_15', document_id: d1.document_id, chunk_order: d1.chunk_order + 1})
        MERGE (d1)-[:NEXT]->(d2)
        """
        session.run(next_query)
        
        # Nạp quan hệ giữa các văn bản từ relationships.csv
        print(f"Đang nạp dữ liệu quan hệ văn bản từ {rel_path}...")
        for _, row in rel_df.iterrows():
            rel_type = str(row['relationship_type'])
            doc1 = str(row['doc_id'])
            doc2 = str(row['other_doc_id'])
            q = f"""
            MATCH (v1:VanBan {{id: $doc1}})
            MATCH (v2:VanBan {{id: $doc2}})
            MERGE (v1)-[:{rel_type}]->(v2)
            """
            session.run(q, doc1=doc1, doc2=doc2)
        print("Đã nạp xong quan hệ giữa các Văn bản.")
            
        # Tính toán allowed_roles cho VanBan = HỢP allowed_roles của các DieuKhoan
        print("Đang gán allowed_roles cho VanBan (HỢP của các DieuKhoan)...")
        union_query = """
        MATCH (v:VanBan {rbac_session: 'buoi_15'})-[:CONTAINS]->(d:DieuKhoan {rbac_session: 'buoi_15'})
        UNWIND d.allowed_roles AS role
        WITH v, collect(DISTINCT role) AS union_roles
        SET v.allowed_roles = union_roles
        """
        session.run(union_query)
        
    driver.close()

if __name__ == "__main__":
    base_dir = r"c:\RAG_THUCHANH_AGR\RAG\graph_rag_labs"
    csv_file = os.path.join(base_dir, "buoi_14", "data", "processed", "chunks_secure.csv")
    rel_file = os.path.join(base_dir, "kb+hops", "relationships.csv")
    load_secure_kg(csv_file, rel_file)
