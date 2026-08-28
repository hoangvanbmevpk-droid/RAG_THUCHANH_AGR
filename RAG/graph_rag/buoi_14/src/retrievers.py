import os
import re
import pickle
import numpy as np
import pandas as pd
from rank_bm25 import BM25Okapi
# SentenceTransformer và cosine_similarity được import LƯỜI bên trong DenseRetriever
# để tránh nạp torch khi chỉ cần BM25 hoặc custom_tokenize.

def custom_tokenize(text):
    """
    Tokenizer đơn giản nhưng giữ được:
    - Mã văn bản (vd: 01/2014/TT-NHNN)
    - Số điều khoản (vd: Điều 5)
    - Chữ Việt bình thường
    """
    if not isinstance(text, str):
        return []
    text = text.lower()
    # Chỉ giữ lại chữ cái (bao gồm tiếng Việt), số, gạch ngang, gạch chéo
    # Xóa các ký tự đặc biệt khác nhưng không chia tách các mã văn bản có chứa - hoặc /
    tokens = re.findall(r'[\w\-\/]+', text)
    return tokens

class BM25Retriever:
    def __init__(self, corpus_df):
        self.corpus_df = corpus_df
        # Đảm bảo index chuẩn
        self.corpus_df = self.corpus_df.reset_index(drop=True)
        
        # Tokenize toàn bộ corpus
        print("Building BM25 index...")
        texts_to_tokenize = []
        for _, row in self.corpus_df.iterrows():
            text = str(row.get('text', ''))
            so_ky_hieu = str(row.get('so_ky_hieu', ''))
            texts_to_tokenize.append(so_ky_hieu + " " + text)
            
        tokenized_corpus = [custom_tokenize(doc) for doc in texts_to_tokenize]
        self.bm25 = BM25Okapi(tokenized_corpus)
        print("BM25 index ready.")

    def retrieve(self, query, top_k=5):
        tokenized_query = custom_tokenize(query)
        scores = self.bm25.get_scores(tokenized_query)
        
        # Lấy top_k với phá hoà xác định, bỏ các document có điểm <= 0
        valid_indices = [i for i in range(len(self.corpus_df)) if scores[i] > 0]
        valid_indices.sort(key=lambda idx: (-scores[idx], str(self.corpus_df.iloc[idx].get('chunk_id', ''))))
        top_n_idx = valid_indices[:top_k]
        
        results = []
        for rank, idx in enumerate(top_n_idx, 1):
            row = self.corpus_df.iloc[idx]
            
            # Tạo citation
            chunk_id = row.get('chunk_id', 'Unknown')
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
            
            result = {
                "rank": rank,
                "chunk_id": chunk_id,
                "document_id": row.get('document_id', ''),
                "text": row.get('text', ''),
                "retrieval_score": float(scores[idx]),
                "retrieval_method": "BM25",
                "citation": citation
            }
            results.append(result)
            
        return results

class DenseRetriever:
    def __init__(self, corpus_df, cache_dir="cache", model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"):
        self.corpus_df = corpus_df.reset_index(drop=True)
        self.cache_dir = cache_dir
        self.model_name = model_name
        self.cache_path = os.path.join(cache_dir, "embeddings.pkl")
        
        print(f"Loading model {model_name}...")
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(model_name)
        
        self.corpus_embeddings = None
        self._load_or_create_embeddings()

    def _load_or_create_embeddings(self):
        import hashlib
        os.makedirs(self.cache_dir, exist_ok=True)
        
        # Tạo vân tay cho corpus để cache tự động rebuild khi corpus thay đổi
        hash_input = self.model_name
        for _, row in self.corpus_df.iterrows():
            hash_input += str(row.get('chunk_id', '')) + str(row.get('text', ''))
        fingerprint = hashlib.md5(hash_input.encode('utf-8')).hexdigest()
        
        self.cache_path = os.path.join(self.cache_dir, f"embeddings_{fingerprint}.pkl")
        
        if os.path.exists(self.cache_path):
            print(f"Loading embeddings from cache {self.cache_path}...")
            with open(self.cache_path, "rb") as f:
                self.corpus_embeddings = pickle.load(f)
            
            if len(self.corpus_embeddings) != len(self.corpus_df):
                print("Cache mismatch with current corpus. Re-embedding...")
                self._create_embeddings()
        else:
            self._create_embeddings()

    def _create_embeddings(self):
        print(f"Embedding {len(self.corpus_df)} documents. This may take a while (khoảng vài phút cho 8000+ chunks)...")
        texts = self.corpus_df['text'].tolist()
        self.corpus_embeddings = self.model.encode(texts, show_progress_bar=True)
        
        # Lưu cache
        with open(self.cache_path, "wb") as f:
            pickle.dump(self.corpus_embeddings, f)
        print("Đã lưu embeddings vào cache.")

    def retrieve(self, query, top_k=5):
        query_embedding = self.model.encode([query])
        
        # Tính cosine similarity
        from sklearn.metrics.pairwise import cosine_similarity
        similarities = cosine_similarity(query_embedding, self.corpus_embeddings)[0]
        
        # Lấy top_k với phá hoà xác định
        valid_indices = list(range(len(self.corpus_df)))
        valid_indices.sort(key=lambda idx: (-similarities[idx], str(self.corpus_df.iloc[idx].get('chunk_id', ''))))
        top_n_idx = valid_indices[:top_k]
        
        results = []
        for rank, idx in enumerate(top_n_idx, 1):
            row = self.corpus_df.iloc[idx]
            
            # Tạo citation
            chunk_id = row.get('chunk_id', 'Unknown')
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
            
            result = {
                "rank": rank,
                "chunk_id": chunk_id,
                "document_id": row.get('document_id', ''),
                "text": row.get('text', ''),
                "retrieval_score": float(similarities[idx]),
                "retrieval_method": "Dense",
                "citation": citation
            }
            results.append(result)
            
        return results
