import unittest
from unittest.mock import patch, MagicMock
import sys
from pathlib import Path

BASE_DIR = Path(r"c:\RAG_THUCHANH_AGR\RAG\rag_advanced\buoi_08")
sys.path.append(str(BASE_DIR))

from advanced_rag import hybrid_search

class TestHybrid(unittest.TestCase):
    @patch('advanced_rag.semantic_search')
    @patch('advanced_rag.bm25_search')
    @patch('rag.load_chunks')
    @patch('advanced_rag.init_advanced_config')
    def test_hybrid_logic(self, mock_config, mock_load, mock_bm25, mock_sem):
        mock_config.return_value = {
            "BM25_CANDIDATES": 2,
            "SEMANTIC_CANDIDATES": 2,
            "RRF_K": 60,
            "RRF_BM25_WEIGHT": 1.0,
            "RRF_SEMANTIC_WEIGHT": 1.0
        }
        mock_load.return_value = ([], {})
        
        # 1. Candidate overlap (Chunk 1)
        # 2. Candidate only BM25 (Chunk 2)
        # 3. Candidate only Semantic (Chunk 3)
        mock_bm25.return_value = [
            {"chunk_id": "1", "text": "Overlap", "source": "s1", "page_start": 1, "page_end": 1, "bm25_rank": 1, "bm25_score": 1.0},
            {"chunk_id": "2", "text": "BM25Only", "source": "s2", "page_start": 2, "page_end": 2, "bm25_rank": 2, "bm25_score": 0.5}
        ]
        
        mock_sem.return_value = [
            {"chunk_id": "3", "text": "SemOnly", "source": "s3", "page_start": 3, "page_end": 3, "semantic_rank": 1, "semantic_distance": 0.1},
            {"chunk_id": "1", "text": "Overlap", "source": "s1", "page_start": 1, "page_end": 1, "semantic_rank": 2, "semantic_distance": 0.2}
        ]
        
        res = hybrid_search("test query", "test")
        candidates = res["candidates"]
        trace = res["trace"]
        
        # 9. Hybrid gọi mỗi retriever đúng 1 lần
        mock_bm25.assert_called_once()
        mock_sem.assert_called_once()
        
        # 2. Overlap không duplicate
        self.assertEqual(len(candidates), 3) # Chunks 1, 2, 3
        
        c1 = next(c for c in candidates if c["chunk_id"] == "1")
        c2 = next(c for c in candidates if c["chunk_id"] == "2")
        c3 = next(c for c in candidates if c["chunk_id"] == "3")
        
        # 3 & 4. Candidate chỉ 1 nhánh được giữ
        self.assertEqual(c2["matched_by"], ["bm25"])
        self.assertEqual(c3["matched_by"], ["semantic"])
        self.assertEqual(c1["matched_by"], ["semantic", "bm25"])
        
        # 1. RRF formula đúng số học
        # c1: 1/(60+1) + 1/(60+2) = 1/61 + 1/62 = 0.0163934 + 0.016129 = 0.032522
        expected_c1 = (1.0 / (60 + 1)) + (1.0 / (60 + 2))
        self.assertAlmostEqual(c1["rrf_score"], expected_c1)
        
        # 8. Trace counts đúng
        self.assertEqual(trace["bm25_candidate_count"], 2)
        self.assertEqual(trace["semantic_candidate_count"], 2)
        self.assertEqual(trace["union_count"], 3)
        self.assertEqual(trace["overlap_count"], 1)

    @patch('advanced_rag.semantic_search')
    @patch('advanced_rag.bm25_search')
    @patch('rag.load_chunks')
    @patch('advanced_rag.init_advanced_config')
    def test_weight_0_and_tie_break(self, mock_config, mock_load, mock_bm25, mock_sem):
        mock_config.return_value = {
            "BM25_CANDIDATES": 2,
            "SEMANTIC_CANDIDATES": 2,
            "RRF_K": 60,
            "RRF_BM25_WEIGHT": 0.0,  # 5. Weight 0 loại đóng góp
            "RRF_SEMANTIC_WEIGHT": 1.0
        }
        mock_load.return_value = ([], {})
        
        # c1: rank sem 1
        # c2: rank sem 1 (giả lập tie-break)
        # c3: rank bm25 1 (nhưng trọng số 0)
        mock_bm25.return_value = [
            {"chunk_id": "3", "text": "C", "source": "s3", "page_start": 3, "page_end": 3, "bm25_rank": 1, "bm25_score": 1.0}
        ]
        
        mock_sem.return_value = [
            {"chunk_id": "2", "text": "B", "source": "s2", "page_start": 2, "page_end": 2, "semantic_rank": 1, "semantic_distance": 0.1},
            {"chunk_id": "1", "text": "A", "source": "s1", "page_start": 1, "page_end": 1, "semantic_rank": 1, "semantic_distance": 0.1}
        ]
        
        res = hybrid_search("test", "test")
        candidates = res["candidates"]
        
        self.assertEqual(candidates[2]["chunk_id"], "3") # weight=0 -> rrf_score = 0
        self.assertEqual(candidates[2]["rrf_score"], 0.0)
        
        # Tie break: same score, same best_rank, same sem_rank, tie-break by chunk_id!
        # chunk "1" < "2"
        self.assertEqual(candidates[0]["chunk_id"], "1")
        self.assertEqual(candidates[1]["chunk_id"], "2")
        
    @patch('advanced_rag.semantic_search')
    @patch('advanced_rag.bm25_search')
    @patch('rag.load_chunks')
    @patch('advanced_rag.init_advanced_config')
    def test_metadata_mismatch(self, mock_config, mock_load, mock_bm25, mock_sem):
        mock_config.return_value = {
            "BM25_CANDIDATES": 1,
            "SEMANTIC_CANDIDATES": 1,
            "RRF_K": 60,
            "RRF_BM25_WEIGHT": 1.0,
            "RRF_SEMANTIC_WEIGHT": 1.0
        }
        mock_load.return_value = ([], {})
        
        # 7. Metadata mismatch fail
        mock_bm25.return_value = [
            {"chunk_id": "1", "text": "A", "source": "s1", "page_start": 1, "page_end": 1, "bm25_rank": 1, "bm25_score": 1.0}
        ]
        mock_sem.return_value = [
            {"chunk_id": "1", "text": "B", "source": "s1", "page_start": 1, "page_end": 1, "semantic_rank": 1, "semantic_distance": 0.1}
        ]
        
        with self.assertRaises(ValueError) as context:
            hybrid_search("test", "test")
        self.assertIn("Metadata mismatch", str(context.exception))

if __name__ == '__main__':
    unittest.main()
