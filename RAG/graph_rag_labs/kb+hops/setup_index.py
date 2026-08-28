import sys
sys.stdout.reconfigure(encoding='utf-8')
from neo4j import GraphDatabase

URI = "bolt://localhost:7687"
AUTH = ("neo4j", "123456789")

def create_vector_index():
    driver = GraphDatabase.driver(URI, auth=AUTH)
    with driver.session(database="kb-hops") as session:
        # Create vector index
        print("Tạo Vector Index 'chunk_embedding_index'...")
        session.run("""
            CREATE VECTOR INDEX chunk_embedding_index IF NOT EXISTS
            FOR (c:Chunk) ON (c.embedding)
            OPTIONS {indexConfig: {
             `vector.dimensions`: 384,
             `vector.similarity_function`: 'cosine'
            }}
        """)
        print("Đã tạo Vector Index thành công.")
    driver.close()

if __name__ == "__main__":
    create_vector_index()
