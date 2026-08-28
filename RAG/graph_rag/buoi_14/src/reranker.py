import time

class CrossEncoderReranker:
    def __init__(self, model_name="cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"):
        """
        Khởi tạo Cross-Encoder Reranker với tính năng lazy load.
        """
        self.model_name = model_name
        self.model = None
        self.is_failed = False

    def _load_model(self):
        if self.is_failed:
            raise RuntimeError("Mô hình reranker đã tải thất bại trước đó.")
        if self.model is None:
            print(f"Loading Cross-Encoder model: {self.model_name}...")
            start_time = time.time()
            try:
                import torch
                from sentence_transformers import CrossEncoder
                self.model = CrossEncoder(self.model_name, max_length=512)
                print(f"Cross-Encoder model loaded in {time.time() - start_time:.2f}s.")
            except Exception as e:
                self.is_failed = True
                raise RuntimeError(f"Lỗi tải mô hình reranker: {e}")

    def rerank(self, query, candidates, top_k=5, total_corpus=0):
        """
        Nhận vào câu query và danh sách candidates từ Hybrid Search.
        Trả về top_k candidates đã được sắp xếp lại.
        """
        self._load_model()

        if not candidates:
            return []

        print(f"đã rerank {len(candidates)} candidate, KHÔNG rerank toàn corpus {total_corpus} chunk")
        
        start_time = time.time()
        
        # Tạo cặp (query, document)
        cross_inp = [[query, doc['text']] for doc in candidates]
        
        # Dự đoán điểm số
        scores = self.model.predict(cross_inp)
        
        # Gán điểm vào candidates
        for idx, doc in enumerate(candidates):
            doc['rerank_score'] = float(scores[idx])
            
        # Sắp xếp lại
        reranked = sorted(candidates, key=lambda x: (-x['rerank_score'], str(x.get('chunk_id', ''))))
        
        print(f"Rerank inference time: {time.time() - start_time:.2f}s")
        
        # Format lại output chuẩn
        final_results = []
        for rank, doc in enumerate(reranked[:top_k], 1):
            result = {
                "final_rank": rank,
                "chunk_id": doc['chunk_id'],
                "document_id": doc['document_id'],
                "hybrid_rank": doc.get('final_rank', 'N/A'), # Lấy rank của hybrid trước đó
                "hybrid_score": doc.get('rrf_score', 'N/A'),
                "rerank_score": doc['rerank_score'],
                "text": doc['text'],
                "citation": doc.get('citation', '')
            }
            final_results.append(result)
            
        return final_results
