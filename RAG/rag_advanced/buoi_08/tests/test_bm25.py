import unittest
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.append(str(BASE_DIR))

from advanced_rag import tokenize_vi_legal, bm25_search

class TestBM25(unittest.TestCase):
    def test_tokenizer_vietnamese_diacritics(self):
        text = "Lãi suất tiền gửi tiết kiệm"
        tokens = tokenize_vi_legal(text)
        self.assertEqual(tokens, ["lãi", "suất", "tiền", "gửi", "tiết", "kiệm"])

    def test_tokenizer_dieu_khoan(self):
        text = "Điều 7, Khoản 2"
        tokens = tokenize_vi_legal(text)
        self.assertEqual(tokens, ["điều", "7", "khoản", "2"])

    def test_corpus_and_query_preprocessing(self):
        chunks = [{"chunk_id": "1", "text": "Cơ cấu lại thời hạn trả nợ."}]
        res = bm25_search("CƠ CẤU LẠI", chunks, 1)
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0]["chunk_id"], "1")

    def test_exact_legal_term_ranking(self):
        chunks = [
            {"chunk_id": "1", "text": "Quy định về thời hạn trả nợ gốc và lãi."},
            {"chunk_id": "2", "text": "Quy định chung về hoạt động ngân hàng, không đề cập."},
            {"chunk_id": "3", "text": "Một văn bản khác không liên quan gì cả."}
        ]
        # With N=3, "thời hạn trả nợ" only in chunk 1, so IDF is positive.
        res = bm25_search("thời hạn trả nợ", chunks, 2)
        self.assertEqual(res[0]["chunk_id"], "1")

    def test_candidate_k_larger_than_corpus(self):
        chunks = [{"chunk_id": "1", "text": "A"}, {"chunk_id": "2", "text": "B"}]
        res = bm25_search("A", chunks, 10)
        self.assertEqual(len(res), 2)

    def test_empty_question_fails(self):
        chunks = [{"chunk_id": "1", "text": "A"}]
        with self.assertRaises(ValueError):
            bm25_search("", chunks, 1)
        with self.assertRaises(ValueError):
            bm25_search("   ", chunks, 1)
        with self.assertRaises(ValueError):
            bm25_search("?", chunks, 1)

    def test_tie_break_deterministic(self):
        chunks = [
            {"chunk_id": "B", "text": "Ngân hàng"},
            {"chunk_id": "A", "text": "Ngân hàng"},
            {"chunk_id": "C", "text": "Ngân hàng"}
        ]
        res = bm25_search("Ngân hàng", chunks, 3)
        ids = [c["chunk_id"] for c in res]
        self.assertEqual(ids, ["A", "B", "C"])

if __name__ == '__main__':
    unittest.main()
