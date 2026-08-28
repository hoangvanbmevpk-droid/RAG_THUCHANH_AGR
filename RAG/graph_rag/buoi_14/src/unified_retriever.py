import os
import pandas as pd
from .retrievers import BM25Retriever, DenseRetriever
from .hybrid_retriever import HybridRetriever
from .reranker import CrossEncoderReranker

class UnifiedRetriever:
    def __init__(self, data_path, cache_dir):
        try:
            df = pd.read_csv(data_path, encoding='utf-8-sig')
        except:
            df = pd.read_csv(data_path, encoding='utf-8')
            
        print("Loading models...")
        self.bm25 = BM25Retriever(df)
        self.dense = DenseRetriever(df, cache_dir=cache_dir)
        self.hybrid = HybridRetriever(self.bm25, self.dense)
        self.reranker = CrossEncoderReranker()
        
    def retrieve(self, question, method="hybrid_rerank", top_k=5):
        if method == "bm25":
            results = self.bm25.retrieve(question, top_k=top_k)
            # Chuẩn hóa
            return [self._format_output(r, idx+1, method, "score", r["retrieval_score"]) for idx, r in enumerate(results)]
            
        elif method == "dense":
            results = self.dense.retrieve(question, top_k=top_k)
            return [self._format_output(r, idx+1, method, "score", r["retrieval_score"]) for idx, r in enumerate(results)]
            
        elif method == "hybrid":
            results = self.hybrid.retrieve(question, top_k=top_k, candidate_k=20)
            return [self._format_output(r, r["final_rank"], method, "rrf_score", r["rrf_score"]) for r in results]
            
        elif method == "hybrid_rerank":
            candidates = self.hybrid.retrieve(question, top_k=20, candidate_k=20)
            results = self.reranker.rerank(question, candidates, top_k=top_k)
            return [self._format_output_rerank(r, method) for r in results]
            
        else:
            raise ValueError(f"Unknown method: {method}")

    def _format_output(self, doc, rank, method, score_key, score_val):
        return {
            "rank": rank,
            "chunk_id": doc["chunk_id"],
            "document_id": doc["document_id"],
            "text": doc["text"],
            "score": score_val,
            "retrieval_method": method,
            "citation": doc["citation"]
        }
        
    def _format_output_rerank(self, doc, method):
        return {
            "rank": doc["final_rank"],
            "chunk_id": doc["chunk_id"],
            "document_id": doc["document_id"],
            "text": doc["text"],
            "score": doc["rerank_score"],
            "hybrid_score": doc["hybrid_score"],
            "hybrid_rank": doc["hybrid_rank"],
            "retrieval_method": method,
            "citation": doc.get("citation", "")
        }
