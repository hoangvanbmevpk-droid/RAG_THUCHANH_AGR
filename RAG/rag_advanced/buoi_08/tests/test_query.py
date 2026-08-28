import unittest
from unittest.mock import patch, MagicMock
import sys
from pathlib import Path

BASE_DIR = Path(r"c:\RAG_THUCHANH_AGR\RAG\rag_advanced\buoi_08")
sys.path.append(str(BASE_DIR))

from advanced_rag import advanced_query, compare_retrieval, process_advanced_citations

class TestQuery(unittest.TestCase):
    def test_process_citations(self):
        accepted = [
            {"generation_label": "[E1]", "source": "A", "page_start": 1, "chunk_id": "c1"},
            {"generation_label": "[E2]", "source": "B", "page_start": 2, "chunk_id": "c2"}
        ]
        answer = "Day la cau tra loi [E1]. Va day nua [E2]. Fake [E3]."
        cits, warns = process_advanced_citations(answer, accepted)
        self.assertEqual(len(cits), 2)
        self.assertEqual(len(warns), 1)
        self.assertIn("[E3]", warns[0])
        
    @patch('advanced_rag.unified_retrieve')
    @patch('advanced_rag.init_advanced_config')
    def test_advanced_query_hybrid_rerank(self, mock_config, mock_ret):
        mock_config.return_value = {
            "RAG_MAX_DISTANCE": 0.45,
            "RERANK_MIN_SCORE": 0.50,
            "GEMINI_API_KEY": "fake",
            "GEMINI_GENERATION_MODEL": "fake"
        }
        mock_ret.return_value = [
            {"chunk_id": "1", "text": "A", "rerank_score": 0.9, "source": "s1", "page_start": 1},
            {"chunk_id": "2", "text": "B", "rerank_score": 0.1, "source": "s2", "page_start": 1} # fails gate
        ]
        
        def fake_llm(prompt):
            self.assertIn("[E1]\nA\n", prompt)
            self.assertNotIn("[E2]\nB\n", prompt) # rejected
            return "Answer [E1]"
            
        res = advanced_query("Q", "hybrid_rerank", "test", fake_llm=fake_llm)
        self.assertEqual(res["status"], "answered")
        self.assertEqual(res["trace"]["accepted"], 1)
        self.assertEqual(len(res["citations"]), 1)
        
    @patch('advanced_rag.unified_retrieve')
    @patch('advanced_rag.init_advanced_config')
    def test_advanced_query_bm25_no_semantic(self, mock_config, mock_ret):
        mock_config.return_value = {
            "RAG_MAX_DISTANCE": 0.45,
            "RERANK_MIN_SCORE": 0.50
        }
        mock_ret.return_value = [
            {"chunk_id": "1", "text": "A", "semantic_distance": None} # fails gate
        ]
        
        res = advanced_query("Q", "bm25", "test")
        self.assertEqual(res["status"], "insufficient_evidence")
        self.assertEqual(res["trace"]["accepted"], 0)
        self.assertFalse(res["trace"]["generation_called"])

    @patch('advanced_rag.unified_retrieve')
    @patch('advanced_rag.init_advanced_config')
    def test_advanced_query_reranker_unavailable(self, mock_config, mock_ret):
        mock_config.return_value = {}
        mock_ret.side_effect = RuntimeError("reranker_unavailable: Failed")
        
        res = advanced_query("Q", "hybrid_rerank", "test")
        self.assertEqual(res["status"], "reranker_unavailable")

    @patch('advanced_rag.unified_retrieve')
    @patch('advanced_rag.init_advanced_config')
    def test_compare_no_generation(self, mock_config, mock_ret):
        mock_config.return_value = {}
        mock_ret.return_value = []
        
        res = compare_retrieval("Q", "test")
        self.assertEqual(len(res), 4) # bm25, semantic, hybrid, hybrid_rerank
        self.assertEqual(mock_ret.call_count, 4)
        
if __name__ == '__main__':
    unittest.main()
