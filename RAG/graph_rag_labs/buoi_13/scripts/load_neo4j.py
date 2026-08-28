import os
import sys
import pandas as pd
from dotenv import load_dotenv

# Optional neo4j import (graceful fallback if not installed)
try:
    from neo4j import GraphDatabase, exceptions
    NEO4J_AVAILABLE = True
except ImportError:
    NEO4J_AVAILABLE = False

# Ensure UTF-8 output
sys.stdout.reconfigure(encoding='utf-8')

# Load environment variables
dotenv_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))), '.env')
load_dotenv(dotenv_path)

URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
USER = os.getenv("NEO4J_USER", "neo4j")
PASSWORD = os.getenv("NEO4J_PASSWORD", "password")
DATABASE = os.getenv("NEO4J_DATABASE", "neo4j")

base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
entities_path = os.path.join(base_dir, 'outputs', 'entities.csv')
relations_path = os.path.join(base_dir, 'outputs', 'relations.csv')

def load_data():
    if not os.path.exists(entities_path) or not os.path.exists(relations_path):
        print("Lỗi: Không tìm thấy file dữ liệu trong thư mục outputs/.")
        print("Vui lòng chạy scripts/build_entities.py trước.")
        sys.exit(1)
        
    df_entities = pd.read_csv(entities_path)
    df_relations = pd.read_csv(relations_path)
    # Xử lý NaN thành None (tương đương null trong Neo4j)
    df_entities = df_entities.where(pd.notnull(df_entities), None)
    df_relations = df_relations.where(pd.notnull(df_relations), None)
    return df_entities, df_relations

def create_nodes(tx, entities):
    # Chia theo loại node để xử lý
    for _, row in entities.iterrows():
        props = row.to_dict()
        node_id = props.pop('id')
        node_type = props.pop('type')
        
        # Chỉ truyền vào những props khác None
        clean_props = {k: v for k, v in props.items() if v is not None}
        
        query = f"""
        MERGE (n:{node_type} {{id: $id}})
        SET n += $props
        """
        tx.run(query, id=node_id, props=clean_props)

def create_relations(tx, relations):
    for _, row in relations.iterrows():
        props = row.to_dict()
        source_id = props.pop('source_id')
        target_id = props.pop('target_id')
        rel_type = props.pop('relationship_type')
        
        clean_props = {k: v for k, v in props.items() if v is not None}
        
        # MATCH source and target, then MERGE relationship
        query = f"""
        MATCH (source {{id: $source_id}})
        MATCH (target {{id: $target_id}})
        MERGE (source)-[r:{rel_type}]->(target)
        SET r += $props
        """
        tx.run(query, source_id=source_id, target_id=target_id, props=clean_props)

def create_constraints(tx):
    # Neo4j 4.x+ syntax
    tx.run("CREATE CONSTRAINT ruiro_id IF NOT EXISTS FOR (r:RuiRo) REQUIRE r.id IS UNIQUE")
    tx.run("CREATE CONSTRAINT kiemsoat_id IF NOT EXISTS FOR (k:KiemSoat) REQUIRE k.id IS UNIQUE")
    tx.run("CREATE CONSTRAINT sukienruiro_id IF NOT EXISTS FOR (s:SuKienRuiRo) REQUIRE s.id IS UNIQUE")

def main():
    print("Bắt đầu tiến trình nạp dữ liệu vào Neo4j...")
    
    if not NEO4J_AVAILABLE:
        print("--- LỖI THƯ VIỆN ---")
        print("Chưa cài đặt thư viện neo4j cho Python.")
        print("Vui lòng chạy: pip install neo4j python-dotenv")
        print("Việc này KHÔNG ảnh hưởng đến các bước sinh Wiki trước đó.")
        sys.exit(0)

    # Kết nối Neo4j
    try:
        driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))
        driver.verify_connectivity()
    except exceptions.ServiceUnavailable:
        print("--- LỖI KẾT NỐI NEO4J ---")
        print("Neo4j hiện chưa chạy hoặc cấu hình URI/Password trong file .env chưa đúng.")
        print("Vui lòng kiểm tra Docker hoặc Desktop App Neo4j.")
        print("Việc này KHÔNG ảnh hưởng đến các bước sinh Wiki trước đó.")
        sys.exit(0)
    except exceptions.AuthError:
        print("--- LỖI XÁC THỰC NEO4J ---")
        print("Sai User hoặc Password. Vui lòng kiểm tra lại cấu hình .env.")
        sys.exit(0)
    
    df_entities, df_relations = load_data()
    
    with driver.session(database=DATABASE) as session:
        print("1. Đang tạo Constraints...")
        session.execute_write(create_constraints)
        
        print("2. Đang nạp Nodes...")
        session.execute_write(create_nodes, df_entities)
        
        print("3. Đang nạp Relations...")
        session.execute_write(create_relations, df_relations)
        
    driver.close()
    print("Nạp dữ liệu vào Neo4j THÀNH CÔNG!")
    print(f"Đã nạp {len(df_entities)} nodes và {len(df_relations)} relations.")

if __name__ == "__main__":
    main()
