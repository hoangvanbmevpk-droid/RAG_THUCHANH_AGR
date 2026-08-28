import os
import json
import pandas as pd
from dotenv import load_dotenv
from neo4j import GraphDatabase

def run_step9():
    load_dotenv(r"c:\RAG_THUCHANH_AGR\.env")
    uri = os.environ.get("NEO4J_URI")
    user = os.environ.get("NEO4J_USERNAME")
    password = os.environ.get("NEO4J_PASSWORD")
    
    driver = GraphDatabase.driver(uri, auth=(user, password))
    
    report = {}
    
    with driver.session() as session:
        # 1. Node count
        res = session.run("MATCH (n) RETURN labels(n) AS labels, count(n) AS c")
        node_counts = {}
        for r in res:
            for label in r['labels']:
                node_counts[label] = node_counts.get(label, 0) + r['c']
        report['node_counts'] = node_counts
        
        # 2. Relationship count
        res = session.run("MATCH ()-[r]->() RETURN type(r) AS type, count(r) AS c")
        rel_counts = {}
        for r in res:
            rel_counts[r['type']] = r['c']
        report['rel_counts'] = rel_counts
        
        # 3. Document -> NguoiKy
        res = session.run("MATCH (d:Document)-[r:KY_BOI]->(p:NguoiKy) RETURN d.id AS doc, p.name AS person LIMIT 3")
        report['doc_nguoiky'] = [{"doc": r['doc'], "person": r['person']} for r in res]
        
        # 4. Document -> DoiTuongApDung
        res = session.run("MATCH (d:Document)-[r:AP_DUNG_CHO]->(o:DoiTuongApDung) RETURN d.id AS doc, o.name AS obj LIMIT 3")
        report['doc_doituong'] = [{"doc": r['doc'], "obj": r['obj']} for r in res]
        
        # 5. Document -> Document
        res = session.run("MATCH (d1:Document)-[r]->(d2:Document) RETURN d1.id AS source, type(r) AS rel, d2.id AS target LIMIT 5")
        report['doc_doc'] = [{"source": r['source'], "rel": r['rel'], "target": r['target']} for r in res]
        
    driver.close()
    
    base_dir = r"c:\RAG_THUCHANH_AGR\RAG\graph_rag_labs\ner_kb"
    with open(os.path.join(base_dir, "step9_report.json"), "w", encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    run_step9()
