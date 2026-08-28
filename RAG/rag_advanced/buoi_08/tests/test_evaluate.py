import unittest
import sys
from pathlib import Path

BASE_DIR = Path(r"c:\RAG_THUCHANH_AGR\RAG\rag_advanced\buoi_08")
sys.path.append(str(BASE_DIR))

from evaluate import compute_recall_at_k, compute_mrr_at_k, compute_ndcg_at_k

class TestMetrics(unittest.TestCase):
    def test_recall(self):
        retrieved = ["A", "B", "C"]
        relevant = ["B", "C", "D"]
        self.assertAlmostEqual(compute_recall_at_k(retrieved, relevant, 2), 1/3) # ["A", "B"] vs ["B", "C", "D"] -> hits: B (1/3)
        self.assertAlmostEqual(compute_recall_at_k(retrieved, relevant, 3), 2/3) # ["A", "B", "C"] -> hits: B, C (2/3)

    def test_mrr(self):
        retrieved = ["A", "B", "C"]
        relevant = ["B", "C", "D"]
        self.assertAlmostEqual(compute_mrr_at_k(retrieved, relevant, 3), 1/2) # 1/2 for B at rank 2
        self.assertAlmostEqual(compute_mrr_at_k(retrieved, relevant, 1), 0.0) # Only "A" -> 0

    def test_ndcg(self):
        retrieved = ["A", "B", "C"]
        relevant = ["B", "D"]
        # DCG@3: hit at rank 2 -> 1 / log2(2+1) = 1 / log2(3) = 0.6309
        # IDCG: 2 relevant -> rank 1, rank 2 -> 1/log2(2) + 1/log2(3) = 1 + 0.6309 = 1.6309
        # nDCG = 0.6309 / 1.6309 = 0.38685
        ndcg = compute_ndcg_at_k(retrieved, relevant, 3)
        self.assertAlmostEqual(ndcg, 0.38685, places=4)
        
    def test_empty_relevant(self):
        self.assertEqual(compute_recall_at_k(["A"], [], 3), 0.0)
        self.assertEqual(compute_recall_at_k([], [], 3), 1.0)
        
if __name__ == '__main__':
    unittest.main()
