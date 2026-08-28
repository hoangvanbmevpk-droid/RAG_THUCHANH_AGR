import sys
import pandas as pd
import json

sys.path.append(r'c:\RAG_THUCHANH_AGR\buoi_16')
sys.path.append(r'c:\RAG_THUCHANH_AGR\buoi_17')

from importlib.machinery import SourceFileLoader
secure_retriever = SourceFileLoader("secure_retriever", r"c:\RAG_THUCHANH_AGR\buoi_16\src\secure_retriever.py").load_module()

from scripts.audit_logger import AuditLogger

data_path = r'c:\RAG_THUCHANH_AGR\buoi_16\data\processed\chunks_secure.csv'
df = pd.read_csv(data_path)
bm25 = secure_retriever.SecureBM25Retriever(df)

logger = AuditLogger(r'c:\RAG_THUCHANH_AGR\buoi_17\outputs\audit_log.jsonl')

def run_demo_request(user_id, roles, query, action="search"):
    print(f"\nRunning request for {user_id} with roles {roles}...")
    
    total_chunks = len(df)
    try:
        secure_retriever.validate_user_roles(roles)
        allowed_count = sum(1 for idx in range(total_chunks) if secure_retriever.check_roles(df.iloc[idx]['allowed_roles'], roles))
        filtered_count = total_chunks - allowed_count
        status = "SUCCESS"
    except Exception as e:
        filtered_count = total_chunks
        status = "DENIED"

    try:
        results = bm25.retrieve(query, user_roles=roles, top_k=3)
        doc_ids = [r.get('document_id', '') for r in results]
        chunk_ids = [r['chunk_id'] for r in results]
        citation_ids = [r['citation'] for r in results]
        method = "SecureBM25"
    except Exception as e:
        results = []
        doc_ids = []
        chunk_ids = []
        citation_ids = []
        method = "SecureBM25"
        if status != "DENIED":
            status = "ERROR"

    logger.log_request(
        user_id_demo=user_id,
        user_role=roles,
        action=action,
        query=query,
        retrieval_method=method,
        retrieved_document_ids=doc_ids,
        retrieved_chunk_ids=chunk_ids,
        citation_ids=citation_ids,
        candidates_filtered_count=filtered_count,
        status=status
    )
    print(f"Status: {status}, Retrieved: {len(results)} chunks")
    print(f"Filtered by RBAC: {filtered_count} chunks")

# 1. allowed
run_demo_request("user_101", ["Admin"], "Rá»§i ro tÃ­n dá»¥ng")

# 2. denied
run_demo_request("user_999", ["Hacker"], "Danh sÃ¡ch nhÃ¢n viÃªn")

# 3. bÃ¬nh thÆ°á»ng
run_demo_request("user_102", ["Staff"], "ChÃ­nh sÃ¡ch nghá»‰ phÃ©p")

