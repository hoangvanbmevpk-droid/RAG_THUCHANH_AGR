import os
from neo4j import GraphDatabase
from dotenv import load_dotenv

# Đọc cấu hình từ .env
load_dotenv()
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE", "neo4j")

def get_secure_graph_hints(chunk_id, document_id, user_roles):
    hints = {
        "status": "OK",
        "document_id": document_id,
        "chunk_id": chunk_id,
        "related_documents": [],
        "related_chunks": []
    }
    
    try:
        driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
        driver.verify_connectivity()
        
        with driver.session(database=NEO4J_DATABASE) as session:
            # 1. Tìm các văn bản liên quan có kiểm tra quyền (v2 phải thuộc quyền)
            query_doc = """
            MATCH (v1:VanBan {id: $doc_id, rbac_session: 'buoi_15'})-[r]-(v2:VanBan {rbac_session: 'buoi_15'})
            WHERE any(role IN v2.allowed_roles WHERE role IN $user_roles)
            RETURN type(r) as rel_type, v2.id as other_doc, v2.title as other_title
            LIMIT 5
            """
            res_doc = session.run(query_doc, doc_id=document_id, user_roles=user_roles)
            for rec in res_doc:
                hints["related_documents"].append({
                    "relation": rec["rel_type"],
                    "document_id": rec["other_doc"],
                    "title": rec.get("other_title", "N/A")
                })
                
            # 2. Tìm chunk kế tiếp có kiểm tra quyền (d2 phải thuộc quyền)
            query_chunk = """
            MATCH (d1:DieuKhoan {id: $chunk_id, rbac_session: 'buoi_15'})-[:NEXT]->(d2:DieuKhoan {rbac_session: 'buoi_15'})
            WHERE any(role IN d2.allowed_roles WHERE role IN $user_roles)
            RETURN d2.id as next_chunk
            LIMIT 1
            """
            res_chunk = session.run(query_chunk, chunk_id=chunk_id, user_roles=user_roles)
            for rec in res_chunk:
                hints["related_chunks"].append({
                    "relation": "NEXT",
                    "chunk_id": rec["next_chunk"]
                })
                
        driver.close()
    except Exception as e:
        hints["status"] = f"Neo4j chưa sẵn sàng (Lỗi: {e})"
        
    return hints
