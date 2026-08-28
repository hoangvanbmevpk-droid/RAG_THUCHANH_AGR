import os
import sys
import pandas as pd
from neo4j import GraphDatabase
from dotenv import load_dotenv

# Thêm thư mục gốc buoi_14 vào sys.path
base_dir = r"C:\RAG_THUCHANH_AGR\RAG\graph_rag_labs\buoi_14"
env_path = os.path.join(base_dir, "..", "..", "..", ".env")
load_dotenv(env_path)

sys.stdout.reconfigure(encoding='utf-8')

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE", "neo4j")

# Các đường dẫn data
metadata_path = os.path.join(base_dir, "..", "kb+hops", "metadata.csv")
chunks_path = os.path.join(base_dir, "data", "processed", "chunks_normalized.csv")
rels_path = os.path.join(base_dir, "..", "kb+hops", "relationships.csv")
out_md = os.path.join(base_dir, "outputs", "kg_build_report.md")

def check_neo4j_connection(driver):
    try:
        driver.verify_connectivity()
        return True
    except Exception as e:
        print("="*60)
        print("KHÔNG THỂ KẾT NỐI TỚI NEO4J!")
        print(f"Lỗi: {e}")
        print("\nHƯỚNG DẪN:")
        print("1. Hãy mở Neo4j Desktop và Start database.")
        print("2. Đảm bảo cấu hình NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD trong file .env là chính xác.")
        print("3. Việc Knowledge Graph chưa chạy sẽ không làm hỏng các phần Retrieval trước đó.")
        print("="*60)
        return False

def init_schema(session):
    print("Khởi tạo Constraints và Indexes...")
    queries = [
        "CREATE CONSTRAINT unique_vanban_id IF NOT EXISTS FOR (v:VanBan) REQUIRE v.id IS UNIQUE",
        "CREATE CONSTRAINT unique_dieukhoan_id IF NOT EXISTS FOR (d:DieuKhoan) REQUIRE d.id IS UNIQUE",
        "CREATE INDEX index_vanban_lab IF NOT EXISTS FOR (v:VanBan) ON (v.lab_session)",
        "CREATE INDEX index_dieukhoan_lab IF NOT EXISTS FOR (d:DieuKhoan) ON (d.lab_session)"
    ]
    for q in queries:
        session.run(q)

def load_vanban(session, metadata_df):
    print(f"Nạp {len(metadata_df)} nodes VanBan...")
    query = """
    UNWIND $batch AS row
    MERGE (v:VanBan {id: row.id})
    SET v.title = row.title,
        v.document_type = row.document_type,
        v.status = row.status,
        v.lab_session = 'buoi_14'
    """
    batch = metadata_df.to_dict('records')
    session.run(query, batch=batch)

def load_dieukhoan_and_contains(session, chunks_df):
    print(f"Nạp {len(chunks_df)} nodes DieuKhoan và tạo quan hệ CONTAINS...")
    query = """
    UNWIND $batch AS row
    MERGE (d:DieuKhoan {id: row.chunk_id})
    SET d.document_id = row.document_id,
        d.text = row.text,
        d.lab_session = 'buoi_14'
        
    WITH d, row
    MERGE (v:VanBan {id: row.document_id})
    ON CREATE SET v.lab_session = 'buoi_14'
    
    MERGE (v)-[r:CONTAINS]->(d)
    SET r.lab_session = 'buoi_14'
    """
    batch = chunks_df.to_dict('records')
    session.run(query, batch=batch)

def load_next_relationships(session, chunks_df):
    print("Đang tạo quan hệ NEXT giữa các DieuKhoan (nếu có)...")
    # Tự suy luận quan hệ NEXT dựa vào thứ tự chunk_id trong cùng một document_id
    # chunks_normalized.csv đã sắp xếp theo document_id và vị trí
    
    # Gom nhóm theo document_id
    grouped = chunks_df.groupby('document_id')
    next_pairs = []
    
    for doc_id, group in grouped:
        chunk_ids = group['chunk_id'].tolist()
        for i in range(len(chunk_ids) - 1):
            next_pairs.append({
                'from_id': chunk_ids[i],
                'to_id': chunk_ids[i+1]
            })
            
    if not next_pairs:
        return 0
        
    query = """
    UNWIND $batch AS row
    MATCH (d1:DieuKhoan {id: row.from_id})
    MATCH (d2:DieuKhoan {id: row.to_id})
    MERGE (d1)-[r:NEXT]->(d2)
    SET r.lab_session = 'buoi_14'
    """
    session.run(query, batch=next_pairs)
    return len(next_pairs)

def load_vanban_relationships(session, rels_df):
    print(f"Nạp {len(rels_df)} quan hệ giữa các Văn bản...")
    total_loaded = 0
    
    # Duyệt từng dòng để lấy được relationship_type chuẩn
    for _, row in rels_df.iterrows():
        from_doc = str(row.get('doc_id', '')).strip()
        to_doc = str(row.get('other_doc_id', '')).strip()
        rel_type = str(row.get('relationship_type', '')).strip().upper()
        rel_label = str(row.get('relationship', '')).strip()
        
        if not from_doc or not to_doc or not rel_type:
            continue
            
        # Parameterized query an toàn
        query = f"""
        MATCH (v1:VanBan {{id: $from_id}})
        MATCH (v2:VanBan {{id: $to_id}})
        MERGE (v1)-[r:{rel_type}]->(v2)
        SET r.lab_session = 'buoi_14',
            r.provenance = $label
        """
        session.run(query, from_id=from_doc, to_id=to_doc, label=rel_label)
        total_loaded += 1
        
    return total_loaded

def generate_report(session, next_rels, doc_rels):
    print("Đang thống kê và tạo báo cáo...")
    
    # Đếm VanBan
    res = session.run("MATCH (v:VanBan {lab_session: 'buoi_14'}) RETURN count(v) as cnt")
    vanban_count = res.single()['cnt']
    
    # Đếm DieuKhoan
    res = session.run("MATCH (d:DieuKhoan {lab_session: 'buoi_14'}) RETURN count(d) as cnt")
    dieukhoan_count = res.single()['cnt']
    
    # Đếm quan hệ
    res = session.run("MATCH ()-[r {lab_session: 'buoi_14'}]->() RETURN type(r) as type, count(r) as cnt")
    rel_stats = {rec['type']: rec['cnt'] for rec in res}
    
    # Tìm Orphan (Node Buổi 14 nhưng không kết nối)
    res = session.run("MATCH (n {lab_session: 'buoi_14'}) WHERE NOT (n)--() RETURN count(n) as cnt")
    orphan_count = res.single()['cnt']
    
    md_lines = [
        "# Báo cáo Xây dựng Mini Knowledge Graph (Buổi 14)",
        "",
        "Hệ thống đã kết nối thành công tới Neo4j và thực hiện nạp dữ liệu an toàn (Parameterized Cypher + MERGE).",
        "Dữ liệu được cô lập hoàn toàn bằng nhãn `lab_session = 'buoi_14'`.",
        "",
        "## 1. Thống kê Nodes",
        f"- **`(:VanBan)`**: {vanban_count} nodes",
        f"- **`(:DieuKhoan)`**: {dieukhoan_count} nodes",
        "",
        "## 2. Thống kê Relationships",
    ]
    
    for r_type, cnt in rel_stats.items():
        md_lines.append(f"- **`[:{r_type}]`**: {cnt} edges")
        
    md_lines.extend([
        "",
        "## 3. Cảnh báo (Orphan Check)",
        f"- **Số lượng Node mồ côi (không có bất kỳ liên kết nào):** {orphan_count}",
    ])
    
    if orphan_count > 0:
        md_lines.append("> ⚠️ Có Node bị cô lập. Hãy chạy `Query E` trong file `demo_queries.cypher` để kiểm tra chi tiết.")
    else:
        md_lines.append("> ✅ Dữ liệu liên kết tốt, không có Node mồ côi!")
        
    with open(out_md, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))
        
    print(f"Báo cáo đã được lưu tại: {out_md}")

def main():
    print("Khởi chạy Nạp dữ liệu Neo4j cho Buổi 14...")
    
    try:
        metadata_df = pd.read_csv(metadata_path, encoding='utf-8-sig')
    except:
        metadata_df = pd.read_csv(metadata_path, encoding='utf-8')
        
    try:
        chunks_df = pd.read_csv(chunks_path, encoding='utf-8-sig')
    except:
        chunks_df = pd.read_csv(chunks_path, encoding='utf-8')
        
    try:
        rels_df = pd.read_csv(rels_path, encoding='utf-8-sig')
    except:
        rels_df = pd.read_csv(rels_path, encoding='utf-8')
        
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    
    if not check_neo4j_connection(driver):
        sys.exit(1)
        
    with driver.session(database=NEO4J_DATABASE) as session:
        init_schema(session)
        load_vanban(session, metadata_df)
        load_dieukhoan_and_contains(session, chunks_df)
        next_count = load_next_relationships(session, chunks_df)
        doc_rels_count = load_vanban_relationships(session, rels_df)
        generate_report(session, next_count, doc_rels_count)
        
    driver.close()
    print("Hoàn tất!")

if __name__ == "__main__":
    main()
