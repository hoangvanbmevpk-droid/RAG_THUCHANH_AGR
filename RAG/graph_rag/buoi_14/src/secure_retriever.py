import os
import json
import pandas as pd
import numpy as np
import time
from dotenv import load_dotenv
from neo4j import GraphDatabase

from src.retrievers import custom_tokenize
# DenseRetriever, BM25Retriever, CrossEncoderReranker: imported LƯỜI bên trong
# từng lớp để tránh nạp torch/sentence_transformers khi chỉ dùng BM25.

# Khởi tạo kết nối Neo4j
load_dotenv()
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE", "neo4j")

CANDIDATE_K = int(os.getenv("CANDIDATE_K", 20))
FINAL_TOP_K = int(os.getenv("FINAL_TOP_K", 5))

if FINAL_TOP_K > CANDIDATE_K:
    raise ValueError(f"LỖI: FINAL_TOP_K ({FINAL_TOP_K}) không được lớn hơn CANDIDATE_K ({CANDIDATE_K}).")

ROLES_FILE = os.path.join(os.path.dirname(__file__), "..", "roles.json")
if os.path.exists(ROLES_FILE):
    try:
        with open(ROLES_FILE, "r", encoding="utf-8") as f:
            VALID_ROLES = set(json.load(f).get("roles", []))
    except Exception:
        VALID_ROLES = {"Admin", "HR", "Risk_Manager", "Staff", "Guest"}
else:
    VALID_ROLES = {"Admin", "HR", "Risk_Manager", "Staff", "Guest"}

def validate_user_roles(user_roles):
    """
    Fail-closed: Nếu user_roles là None, rỗng, hoặc chứa vai trò không có trong roles.json,
    hệ thống BẮT BUỘC ném lỗi ValueError, tuyệt đối không âm thầm hạ cấp hoặc bỏ qua.
    """
    if user_roles is None:
        raise ValueError("Lỗi bảo mật (Fail-closed): user_roles không được là None.")
    if not isinstance(user_roles, list) or len(user_roles) == 0:
        raise ValueError("Lỗi bảo mật (Fail-closed): user_roles phải là danh sách không rỗng.")
    invalid = [r for r in user_roles if r not in VALID_ROLES]
    if invalid:
        raise ValueError(f"Lỗi bảo mật (Fail-closed): Phát hiện vai trò không hợp lệ trong hệ thống: {invalid}. Danh sách hợp lệ: {sorted(list(VALID_ROLES))}")

def check_roles(allowed_roles_json_str, user_roles):
    """Kiểm tra xem user_roles có giao với allowed_roles hay không"""
    if pd.isna(allowed_roles_json_str):
        return False
    try:
        allowed = json.loads(allowed_roles_json_str)
        return any(role in allowed for role in user_roles)
    except Exception:
        return False

class SecureBM25Retriever:
    def __init__(self, corpus_df):
        self.corpus_df = corpus_df.reset_index(drop=True)
        from rank_bm25 import BM25Okapi
        print("Building Global BM25 index for SecureRetriever...")
        texts_to_tokenize = []
        for _, row in self.corpus_df.iterrows():
            text = str(row.get('text', ''))
            so_ky_hieu = str(row.get('so_ky_hieu', ''))
            texts_to_tokenize.append(so_ky_hieu + " " + text)
            
        tokenized_corpus = [custom_tokenize(doc) for doc in texts_to_tokenize]
        self.bm25 = BM25Okapi(tokenized_corpus)

    def retrieve(self, query, user_roles, top_k=5, candidate_k=None, rrf_k=None, exclude_chunk_ids=None):
        # 1. Fail-closed: Kiểm tra tính hợp lệ của user_roles
        validate_user_roles(user_roles)
        
        # 2. Tiền lọc tập chunk_id hợp lệ theo quyền
        allowed_chunk_ids = set(
            row['chunk_id'] for _, row in self.corpus_df.iterrows()
            if check_roles(row['allowed_roles'], user_roles)
        )
        if exclude_chunk_ids:
            allowed_chunk_ids = allowed_chunk_ids - set(exclude_chunk_ids)
        
        allowed_indices = [
            idx for idx in range(len(self.corpus_df)) 
            if self.corpus_df.iloc[idx]['chunk_id'] in allowed_chunk_ids
        ]
        if not allowed_indices:
            return []
            
        tokenized_query = custom_tokenize(query)
        scores = self.bm25.get_scores(tokenized_query)
        
        # 3. Chỉ lấy tài liệu trong tập được phép VÀ có điểm BM25 > 0
        valid_indices = [idx for idx in allowed_indices if scores[idx] > 0]
                
        # 4. Lấy top_k trong số các documents hợp lệ với phá hoà xác định
        valid_indices.sort(key=lambda idx: (-scores[idx], str(self.corpus_df.iloc[idx].get('chunk_id', ''))))
        top_n_idx = valid_indices[:top_k]
        
        results = []
        for rank, idx in enumerate(top_n_idx, 1):
            row = self.corpus_df.iloc[idx]
            
            chunk_id = row.get('chunk_id', '')
            citation_col = row.get('citation', None)
            if pd.notna(citation_col) and str(citation_col).strip() != '':
                citation = str(citation_col)
            else:
                so_ky_hieu = row.get('so_ky_hieu', 'Unknown')
                article = row.get('article', '')
                if pd.isna(article) or str(article).strip() == '':
                    citation = f"[{so_ky_hieu} | {chunk_id}]"
                else:
                    art = str(article).replace('.', '').strip()
                    citation = f"[{so_ky_hieu} | {art} | {chunk_id}]"
                print(f"Warning: Missing citation column, manually built: {citation}")
                
            results.append({
                "rank": rank,
                "chunk_id": chunk_id,
                "document_id": row.get('document_id', ''),
                "text": row.get('text', ''),
                "allowed_roles": row.get('allowed_roles', '[]'),
                "retrieval_score": float(scores[idx]),
                "retrieval_method": "SecureBM25",
                "citation": citation
            })
        return results

class SecureDenseRetriever:
    def __init__(self, corpus_df, cache_dir="cache"):
        self.corpus_df = corpus_df.reset_index(drop=True)
        from src.retrievers import DenseRetriever
        self.base_dense = DenseRetriever(self.corpus_df, cache_dir=cache_dir)
        
    def retrieve(self, query, user_roles, top_k=5, candidate_k=None, rrf_k=None, exclude_chunk_ids=None):
        # 1. Fail-closed: Kiểm tra tính hợp lệ của user_roles
        validate_user_roles(user_roles)
        
        # 2. Tiền lọc (Pre-Filtering) tập chunk_id hợp lệ theo quyền
        allowed_chunk_ids = set(
            row['chunk_id'] for _, row in self.corpus_df.iterrows()
            if check_roles(row['allowed_roles'], user_roles)
        )
        if exclude_chunk_ids:
            allowed_chunk_ids = allowed_chunk_ids - set(exclude_chunk_ids)
        
        valid_indices = [
            idx for idx in range(len(self.base_dense.corpus_df))
            if self.base_dense.corpus_df.iloc[idx]['chunk_id'] in allowed_chunk_ids
        ]
                
        if not valid_indices:
            return []
            
        # Lấy các vector hợp lệ
        filtered_embeddings = self.base_dense.corpus_embeddings[valid_indices]
        query_embedding = self.base_dense.model.encode([query])
        
        # Chỉ tính similarity trên các document được phép
        from sklearn.metrics.pairwise import cosine_similarity
        similarities = cosine_similarity(query_embedding, filtered_embeddings)[0]
                
        # Lấy top_k trong số các documents hợp lệ với phá hoà xác định
        sorted_indices = list(range(len(valid_indices)))
        sorted_indices.sort(key=lambda i: (-similarities[i], str(self.base_dense.corpus_df.iloc[valid_indices[i]].get('chunk_id', ''))))
        
        top_n_idx = [valid_indices[i] for i in sorted_indices[:top_k]]
        
        results = []
        for rank, idx in enumerate(top_n_idx, 1):
            row = self.base_dense.corpus_df.iloc[idx]
            
            chunk_id = row.get('chunk_id', '')
            citation_col = row.get('citation', None)
            if pd.notna(citation_col) and str(citation_col).strip() != '':
                citation = str(citation_col)
            else:
                so_ky_hieu = row.get('so_ky_hieu', 'Unknown')
                article = row.get('article', '')
                if pd.isna(article) or str(article).strip() == '':
                    citation = f"[{so_ky_hieu} | {chunk_id}]"
                else:
                    art = str(article).replace('.', '').strip()
                    citation = f"[{so_ky_hieu} | {art} | {chunk_id}]"
                print(f"Warning: Missing citation column, manually built: {citation}")
                
            results.append({
                "rank": rank,
                "chunk_id": chunk_id,
                "document_id": row.get('document_id', ''),
                "text": row.get('text', ''),
                "allowed_roles": row.get('allowed_roles', '[]'),
                # Chú ý: retrieval_score dùng theo i ban đầu
                "retrieval_score": float(similarities[sorted_indices[:top_k][rank-1]]),
                "retrieval_method": "SecureDense",
                "citation": citation
            })
        return results

class SecureGraphRetriever:
    def __init__(self):
        self.driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
        
    def retrieve(self, query, user_roles, top_k=5):
        # Fail-closed
        validate_user_roles(user_roles)
        cypher = """
        MATCH (d:DieuKhoan {rbac_session: 'buoi_15'})
        WHERE any(role IN d.allowed_roles WHERE role IN $user_roles)
          AND toLower(d.text) CONTAINS toLower($keyword)
        RETURN d.id AS chunk_id, d.text AS text, d.allowed_roles AS allowed_roles
        LIMIT $top_k
        """
        # Trích xuất keyword đơn giản từ query để demo
        tokens = custom_tokenize(query)
        keyword = tokens[0] if tokens else query
        
        results = []
        with self.driver.session(database=NEO4J_DATABASE) as session:
            records = session.run(cypher, user_roles=user_roles, keyword=keyword, top_k=top_k)
            for rank, rec in enumerate(records, 1):
                results.append({
                    "rank": rank,
                    "chunk_id": rec["chunk_id"],
                    "document_id": "", 
                    "text": rec["text"],
                    "allowed_roles": json.dumps(rec["allowed_roles"]),
                    "retrieval_score": 1.0,
                    "retrieval_method": "SecureGraph",
                    "citation": f"[Graph | {rec['chunk_id']}]"
                })
        return results
        
    def close(self):
        self.driver.close()

class SecureHybridRetriever:
    def __init__(self, bm25, dense):
        self.bm25 = bm25
        self.dense = dense
        
    def retrieve(self, query, user_roles, top_k=None, candidate_k=None, rrf_k=None, exclude_chunk_ids=None):
        top_k = top_k or FINAL_TOP_K
        candidate_k = candidate_k or CANDIDATE_K
        rrf_k = rrf_k or 60
        
        bm25_res = self.bm25.retrieve(query, user_roles, top_k=candidate_k, exclude_chunk_ids=exclude_chunk_ids)
        dense_res = self.dense.retrieve(query, user_roles, top_k=candidate_k, exclude_chunk_ids=exclude_chunk_ids)
        
        # Reciprocal Rank Fusion (RRF)
        rrf_scores = {}
        docs_info = {}
        
        k = rrf_k
        for res in bm25_res:
            chunk_id = res['chunk_id']
            if chunk_id not in rrf_scores:
                rrf_scores[chunk_id] = 0
                docs_info[chunk_id] = res
            rrf_scores[chunk_id] += 1 / (k + res['rank'])
            
        for res in dense_res:
            chunk_id = res['chunk_id']
            if chunk_id not in rrf_scores:
                rrf_scores[chunk_id] = 0
                docs_info[chunk_id] = res
            rrf_scores[chunk_id] += 1 / (k + res['rank'])
            
        sorted_chunks = sorted(rrf_scores.keys(), key=lambda x: (-rrf_scores[x], x))[:top_k]
        
        results = []
        for rank, chunk_id in enumerate(sorted_chunks, 1):
            doc = docs_info[chunk_id].copy()
            doc['final_rank'] = rank
            doc['rrf_score'] = rrf_scores[chunk_id]
            doc['retrieval_method'] = "SecureHybrid"
            results.append(doc)
            
        return results

class SecurePipeline:
    def __init__(self, data_path, cache_dir="cache"):
        df = pd.read_csv(data_path, encoding='utf-8-sig')
        self.bm25 = SecureBM25Retriever(df)
        self.dense = SecureDenseRetriever(df, cache_dir)
        self.hybrid = SecureHybridRetriever(self.bm25, self.dense)
        self.graph = SecureGraphRetriever()
        from src.reranker import CrossEncoderReranker
        self.reranker = CrossEncoderReranker()
        
    def retrieve(self, question, user_roles, method="hybrid_rerank", top_k=None, exclude_chunk_ids=None):
        top_k = top_k or FINAL_TOP_K
        
        if method == "bm25":
            return self.bm25.retrieve(question, user_roles, top_k, exclude_chunk_ids=exclude_chunk_ids)
        elif method == "dense":
            return self.dense.retrieve(question, user_roles, top_k, exclude_chunk_ids=exclude_chunk_ids)
        elif method == "graph":
            return self.graph.retrieve(question, user_roles, top_k)
        elif method == "hybrid":
            return self.hybrid.retrieve(question, user_roles, top_k=top_k, candidate_k=CANDIDATE_K, exclude_chunk_ids=exclude_chunk_ids)
        elif method == "hybrid_rerank":
            # 1. Reranker CHỈ nhận đúng CANDIDATE_K ứng viên do Hybrid đưa sang
            candidates = self.hybrid.retrieve(question, user_roles, top_k=CANDIDATE_K, candidate_k=CANDIDATE_K, exclude_chunk_ids=exclude_chunk_ids)
            if not candidates:
                return []
                
            total_chunks = len(self.bm25.corpus_df)
            rerank_res = self.reranker.rerank(question, candidates, top_k=top_k, total_corpus=total_chunks)
            
            # Cập nhật kết quả với metadata bổ sung
            role_map = {c['chunk_id']: c['allowed_roles'] for c in candidates}
            
            out = []
            for r in rerank_res:
                r["allowed_roles"] = role_map.get(r["chunk_id"], "[]")
                r["retrieval_method"] = "SecureHybrid+Reranker"
                out.append(r)
            return out
        else:
            raise ValueError(f"Unknown method: {method}")

if __name__ == "__main__":
    pass
