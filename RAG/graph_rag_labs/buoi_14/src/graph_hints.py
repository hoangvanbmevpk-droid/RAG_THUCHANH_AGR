import os
from neo4j import GraphDatabase
from dotenv import load_dotenv

base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
env_path = os.path.join(base_dir, "..", "..", "..", ".env")
load_dotenv(env_path)

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE", "neo4j")

def get_graph_hints(chunk_id, document_id):
    """
    Trả về thông tin liên quan từ Neo4j cho một document_id và chunk_id cụ thể.
    Nếu mất kết nối Neo4j, trả về thông báo an toàn.
    """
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
            # 1. Tìm các văn bản liên quan trực tiếp
            query_doc = """
            MATCH (v1:VanBan {id: $doc_id, lab_session: 'buoi_14'})-[r]-(v2:VanBan {lab_session: 'buoi_14'})
            RETURN type(r) as rel_type, v2.id as other_doc, v2.title as other_title
            LIMIT 5
            """
            res_doc = session.run(query_doc, doc_id=document_id)
            for rec in res_doc:
                hints["related_documents"].append({
                    "relation": rec["rel_type"],
                    "document_id": rec["other_doc"],
                    "title": rec["other_title"]
                })
                
            # 2. Tìm chunk kế tiếp
            query_chunk = """
            MATCH (d1:DieuKhoan {id: $chunk_id, lab_session: 'buoi_14'})-[:NEXT]->(d2:DieuKhoan {lab_session: 'buoi_14'})
            RETURN d2.id as next_chunk
            LIMIT 1
            """
            res_chunk = session.run(query_chunk, chunk_id=chunk_id)
            for rec in res_chunk:
                hints["related_chunks"].append({
                    "relation": "NEXT",
                    "chunk_id": rec["next_chunk"]
                })
                
        driver.close()
    except Exception as e:
        hints["status"] = f"Neo4j chưa sẵn sàng (Lỗi: {e})"
        
    return hints
