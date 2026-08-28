import unittest
from unittest.mock import patch, MagicMock
import sys
from pathlib import Path
import math

BASE_DIR = Path(r"c:\RAG_THUCHANH_AGR\RAG\rag_advanced\buoi_08")
sys.path.append(str(BASE_DIR))

from advanced_rag import hybrid_rerank, init_reranker

class TestRerank(unittest.TestCase):
    @patch('advanced_rag.hybrid_search')
    @patch('advanced_rag.init_advanced_config')
    def test_rerank_logic(self, mock_config, mock_hybrid):
        mock_config.return_value = {
            "RERANK_CANDIDATES": 3,
            "FINAL_TOP_K": 2,
            "RERANKER_MODEL": "test-reranker",
            "RERANK_BATCH_SIZE": 2,
            "RERANK_DEVICE": "cpu",
            "RERANKER_MAX_LENGTH": 512
        }
        
        mock_hybrid.return_value = {
            "candidates": [
                {"chunk_id": "1", "text": "A", "fused_rank": 1},
                {"chunk_id": "2", "text": "B", "fused_rank": 2},
                {"chunk_id": "3", "text": "C", "fused_rank": 3},
                {"chunk_id": "4", "text": "D", "fused_rank": 4} # will not be reranked
            ],
            "trace": {"latency_ms": {}}
        }
        
        def fake_reranker(pairs):
            self.assertEqual(len(pairs), 3) # Only top 3 are reranked
            # Return custom logits
            return [-2.0, 5.0, 0.0]
            
        res = hybrid_rerank("test", "test", fake_reranker=fake_reranker)
        candidates = res["candidates"]
        
        self.assertEqual(len(candidates), 2) # FINAL_TOP_K = 2
        
        # Logits: chunk 1: -2.0 -> sigmoid(0.119), rank 3
        # chunk 2: 5.0 -> sigmoid(0.993), rank 1
        # chunk 3: 0.0 -> sigmoid(0.5), rank 2
        
        # After sort: Chunk 2 (rank 1), Chunk 3 (rank 2) -> Top 2
        self.assertEqual(candidates[0]["chunk_id"], "2")
        self.assertEqual(candidates[1]["chunk_id"], "3")
        
        # Rank change: 
        # Chunk 2 was fused_rank 2, now rerank_rank 1 -> change: +1
        # Chunk 3 was fused_rank 3, now rerank_rank 2 -> change: +1
        self.assertEqual(candidates[0]["rank_change"], 1)
        self.assertEqual(candidates[1]["rank_change"], 1)
        
        # Sigmoid correctness
        expected_sig_2 = 1.0 / (1.0 + math.exp(-5.0))
        self.assertAlmostEqual(candidates[0]["rerank_score"], expected_sig_2)

    @patch('advanced_rag.init_reranker')
    @patch('advanced_rag.hybrid_search')
    @patch('advanced_rag.init_advanced_config')
    def test_model_error_no_fallback(self, mock_config, mock_hybrid, mock_init):
        mock_config.return_value = {
            "RERANK_CANDIDATES": 3,
            "FINAL_TOP_K": 2,
            "RERANKER_MODEL": "test-reranker",
            "RERANK_BATCH_SIZE": 2,
            "RERANK_DEVICE": "cpu",
            "RERANKER_MAX_LENGTH": 512
        }
        mock_hybrid.return_value = {
            "candidates": [{"chunk_id": "1", "text": "A", "fused_rank": 1}],
            "trace": {"latency_ms": {}}
        }
        
        # init_reranker fails
        mock_init.side_effect = RuntimeError("reranker_unavailable: Cannot download model")
        
        with self.assertRaises(RuntimeError) as ctx:
            hybrid_rerank("test", "test")
            
        self.assertIn("reranker_unavailable", str(ctx.exception))

    @patch('advanced_rag.hybrid_search')
    @patch('advanced_rag.init_advanced_config')
    def test_tie_break(self, mock_config, mock_hybrid):
        mock_config.return_value = {
            "RERANK_CANDIDATES": 3,
            "FINAL_TOP_K": 3,
            "RERANKER_MODEL": "test-reranker",
            "RERANK_BATCH_SIZE": 2,
            "RERANK_DEVICE": "cpu",
            "RERANKER_MAX_LENGTH": 512
        }
        
        mock_hybrid.return_value = {
            "candidates": [
                {"chunk_id": "3", "text": "A", "fused_rank": 2},
                {"chunk_id": "2", "text": "B", "fused_rank": 1},
                {"chunk_id": "1", "text": "C", "fused_rank": 3}
            ],
            "trace": {"latency_ms": {}}
        }
        
        # All same logit -> same score
        # Tie break by fused_rank ASC: chunk_id 2 (fused 1) > chunk_id 3 (fused 2) > chunk_id 1 (fused 3)
        def fake_reranker(pairs): return [0.0, 0.0, 0.0]
            
        res = hybrid_rerank("test", "test", fake_reranker=fake_reranker)
        candidates = res["candidates"]
        
        self.assertEqual(candidates[0]["chunk_id"], "2")
        self.assertEqual(candidates[1]["chunk_id"], "3")
        self.assertEqual(candidates[2]["chunk_id"], "1")

if __name__ == '__main__':
    unittest.main()
