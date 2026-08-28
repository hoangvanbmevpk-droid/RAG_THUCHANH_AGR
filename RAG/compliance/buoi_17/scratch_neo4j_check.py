import os
from dotenv import load_dotenv
from neo4j import GraphDatabase

env_path = r'c:\RAG_THUCHANH_AGR\buoi_17\.env'
load_dotenv(env_path)

uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
user = os.getenv("NEO4J_USER", "neo4j")
password = os.getenv("NEO4J_PASSWORD", "12345678")
database = os.getenv("NEO4J_DATABASE", "neo4j")

try:
    driver = GraphDatabase.driver(uri, auth=(user, password))
    with driver.session(database=database) as session:
        print("Connected to Neo4j.")
        res = session.run("CALL db.relationshipTypes()")
        rel_types = [record[0] for record in res]
        print(f"Relationship types: {rel_types}")
        
        print("\n--- Relationship Samples ---")
        for rt in rel_types:
            sample = session.run(f"MATCH (a)-[r:`{rt}`]->(b) RETURN labels(a) AS a_labels, type(r) AS rel, labels(b) AS b_labels LIMIT 1")
            for rec in sample:
                print(f"(:{rec['a_labels'][0]}) -[:{rec['rel']}]-> (:{rec['b_labels'][0]})")
    driver.close()
except Exception as e:
    print(f"Neo4j connection error: {e}")

