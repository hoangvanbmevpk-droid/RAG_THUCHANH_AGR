import os
from dotenv import load_dotenv
from neo4j import GraphDatabase

def check_neo4j_connection():
    load_dotenv(r"c:\RAG_THUCHANH_AGR\.env")
    
    uri = os.environ.get("NEO4J_URI")
    user = os.environ.get("NEO4J_USERNAME")
    password = os.environ.get("NEO4J_PASSWORD")
    
    if not uri or not user or not password:
        print("FAIL: Thiếu cấu hình Neo4j (NEO4J_URI, NEO4J_USERNAME, NEO4J_PASSWORD) trong file .env")
        return
        
    try:
        driver = GraphDatabase.driver(uri, auth=(user, password))
        driver.verify_connectivity()
        
        with driver.session() as session:
            result = session.run("RETURN 'Connected successfully' AS status")
            record = result.single()
            if record:
                status = record['status']
            else:
                status = "Unknown"
                
            print("Neo4j connection: PASS")
            print(f"Trạng thái Database: {status}")
            print(f"Đang kết nối tới URI: {uri}")
            
        driver.close()
    except Exception as e:
        print("Neo4j connection: FAIL")
        print(f"Lỗi: {str(e)}")

if __name__ == "__main__":
    check_neo4j_connection()
