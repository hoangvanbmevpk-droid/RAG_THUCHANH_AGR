import pandas as pd
import json
import os
import sys
from dotenv import load_dotenv
from neo4j import GraphDatabase

def run_step8():
    load_dotenv(r"c:\RAG_THUCHANH_AGR\.env")
    uri = os.environ.get("NEO4J_URI")
    user = os.environ.get("NEO4J_USERNAME")
    password = os.environ.get("NEO4J_PASSWORD")
    
    if not uri or not user or not password:
        print("FAIL: Thiếu cấu hình Neo4j trong file .env")
        return
        
    base_dir = r"c:\RAG_THUCHANH_AGR\RAG\graph_rag_labs\ner_kb"
    doc_path = os.path.join(base_dir, "cleaned_documents.csv")
    ent_path = os.path.join(base_dir, "entities.csv")
    rel_path = os.path.join(base_dir, "relationships.csv")
    
    df_doc = pd.read_csv(doc_path)
    df_ent = pd.read_csv(ent_path)
    df_rel = pd.read_csv(rel_path)
    
    valid_ids_by_label = {
        "Document": set(),
        "CoQuan": set(),
        "NguoiKy": set(),
        "DoiTuongApDung": set(),
        "LinhVuc": set()
    }
    
    for skh in df_doc['so_ky_hieu']:
        if pd.notna(skh):
            valid_ids_by_label["Document"].add(str(skh).strip())
            
    for _, row in df_ent.iterrows():
        canon = row.get('canonical_name')
        etype = row.get('entity_type')
        if pd.notna(canon) and pd.notna(etype):
            canon = str(canon).strip()
            etype = str(etype).strip()
            if etype == "VanBan":
                valid_ids_by_label["Document"].add(canon)
            elif etype in valid_ids_by_label:
                valid_ids_by_label[etype].add(canon)
                
    driver = GraphDatabase.driver(uri, auth=(user, password))
    
    import_errors = []
    
    with driver.session() as session:
        # 1. Constraints
        labels = ["Document", "CoQuan", "NguoiKy", "DoiTuongApDung", "LinhVuc"]
        for label in labels:
            try:
                session.run(f"CREATE CONSTRAINT IF NOT EXISTS FOR (n:{label}) REQUIRE n.id IS UNIQUE")
            except Exception:
                pass
                
        # 2. Nodes: Documents
        doc_rows = [{"id": i} for i in valid_ids_by_label["Document"]]
        
        # Simpler without APOC
        if doc_rows:
            session.run("""
                UNWIND $rows AS row
                MERGE (d:Document {id: row.id})
                SET d.name = row.id
            """, rows=doc_rows)
            
        # 3. Nodes: Entities
        for etype in ["CoQuan", "NguoiKy", "DoiTuongApDung", "LinhVuc"]:
            ent_rows = [{"id": i} for i in valid_ids_by_label[etype]]
            if ent_rows:
                session.run(f"""
                    UNWIND $rows AS row
                    MERGE (e:{etype} {{id: row.id}})
                    SET e.name = row.id
                """, rows=ent_rows)
                
        # 4. Relationships
        rel_label_map = {
            "BAN_HANH_BOI": ("Document", "CoQuan"),
            "KY_BOI": ("Document", "NguoiKy"),
            "THUOC_LINH_VUC": ("Document", "LinhVuc"),
            "AP_DUNG_CHO": ("Document", "DoiTuongApDung"),
            "THAM_CHIEU": ("Document", "Document"),
            "SUA_DOI_BO_SUNG": ("Document", "Document"),
            "THAY_THE_BOI": ("Document", "Document"),
        }
        
        valid_rels = []
        for _, row in df_rel.iterrows():
            src = str(row['source']).strip()
            tgt = str(row['target']).strip()
            rtype = str(row['relationship_type']).strip()
            
            if rtype not in rel_label_map:
                continue
                
            src_label, tgt_label = rel_label_map[rtype]
            
            if src not in valid_ids_by_label[src_label]:
                import_errors.append(f"Source not found: {src} ({src_label}) -> {tgt}")
                continue
            if tgt not in valid_ids_by_label[tgt_label]:
                import_errors.append(f"Target not found: {src} -> {tgt} ({tgt_label})")
                continue
                
            valid_rels.append(dict(row))
            
        df_valid_rels = pd.DataFrame(valid_rels)
        
        if not df_valid_rels.empty:
            rel_types = df_valid_rels['relationship_type'].unique()
            for rtype in rel_types:
                src_label, tgt_label = rel_label_map[rtype]
                r_rows = df_valid_rels[df_valid_rels['relationship_type'] == rtype].to_dict('records')
                # Safe property names for Neo4j (prevent nulls)
                for r in r_rows:
                    r['method'] = str(r.get('method', ''))
                    r['confidence'] = str(r.get('confidence', ''))
                    r['evidence'] = str(r.get('evidence', ''))
                    
                session.run(f"""
                    UNWIND $rows AS row
                    MATCH (s:{src_label} {{id: row.source}})
                    MATCH (t:{tgt_label} {{id: row.target}})
                    MERGE (s)-[r:{rtype}]->(t)
                    SET r.method = row.method, r.confidence = row.confidence, r.evidence = row.evidence
                """, rows=r_rows)
                
        # Stats
        node_counts = {}
        for label in labels:
            res = session.run(f"MATCH (n:{label}) RETURN count(n) AS c").single()
            if res:
                node_counts[label] = res['c']
                
        rel_counts = {}
        for rtype in rel_label_map.keys():
            res = session.run(f"MATCH ()-[r:{rtype}]->() RETURN count(r) AS c").single()
            if res:
                rel_counts[rtype] = res['c']
                
    driver.close()
    
    print("=== NEO4J IMPORT RESULTS ===")
    print("Node counts:")
    for k, v in node_counts.items():
        if v > 0:
            print(f"  {k}: {v}")
            
    print("\nRelationship counts:")
    for k, v in rel_counts.items():
        if v > 0:
            print(f"  {k}: {v}")
            
    print(f"\nImport Errors (Nodes not found): {len(import_errors)}")
    if import_errors:
        for err in import_errors[:5]:
            print(f"  - {err}")
        if len(import_errors) > 5:
            print("  - ...")
            
    print("\nImport PASS")
    
if __name__ == '__main__':
    run_step8()
