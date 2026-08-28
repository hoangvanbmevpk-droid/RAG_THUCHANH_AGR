import numpy as np

class HybridRetriever:
    def __init__(self, bm25_retriever, dense_retriever, rrf_k=60):
        """
        Khởi tạo Hybrid Retriever sử dụng cả BM25 và Dense.
        Dùng thuật toán Reciprocal Rank Fusion (RRF).
        
        :param rrf_k: Hằng số K trong công thức RRF (thường = 60)
        """
        self.bm25_retriever = bm25_retriever
        self.dense_retriever = dense_retriever
        self.rrf_k = rrf_k

    def retrieve(self, query, top_k=5, candidate_k=20):
        # Mở rộng top_k khi truy vấn con để RRF có nhiều lựa chọn hơn (candidate_k)
        
        bm25_results = self.bm25_retriever.retrieve(query, top_k=candidate_k)
        dense_results = self.dense_retriever.retrieve(query, top_k=candidate_k)
        
        # Bảng băm lưu điểm RRF và các rank con
        rrf_scores = {}
        record_map = {}
        bm25_ranks = {}
        dense_ranks = {}
        
        # Hàm nội bộ để cập nhật điểm RRF
        def update_rrf(results, rank_dict, method_weight=1.0):
            for res in results:
                c_id = res['chunk_id']
                if c_id not in rrf_scores:
                    rrf_scores[c_id] = 0.0
                    record_map[c_id] = res
                
                rank_dict[c_id] = res['rank']
                # Công thức RRF: score = 1 / (k + rank)
                rrf_scores[c_id] += method_weight * (1.0 / (self.rrf_k + res['rank']))

        update_rrf(bm25_results, bm25_ranks)
        update_rrf(dense_results, dense_ranks)
        
        # Sắp xếp lại theo điểm RRF giảm dần, nếu bằng điểm thì xếp theo chunk_id
        sorted_chunks = sorted(rrf_scores.items(), key=lambda item: (-item[1], item[0]))
        
        # Lấy top_k kết quả cuối cùng
        hybrid_results = []
        for rank, (c_id, score) in enumerate(sorted_chunks[:top_k], 1):
            original_record = record_map[c_id]
            hybrid_result = {
                "final_rank": rank,
                "chunk_id": c_id,
                "document_id": original_record['document_id'],
                "bm25_rank": bm25_ranks.get(c_id, 'N/A'),
                "dense_rank": dense_ranks.get(c_id, 'N/A'),
                "text": original_record['text'],
                "rrf_score": score,
                "retrieval_method": "Hybrid (RRF)",
                "citation": original_record['citation']
            }
            hybrid_results.append(hybrid_result)
            
        return hybrid_results
