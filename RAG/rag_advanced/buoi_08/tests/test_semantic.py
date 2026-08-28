import unittest
from unittest.mock import patch, MagicMock
import os
import tempfile
import shutil
import sys
from pathlib import Path

BASE_DIR = Path(r"c:\RAG_THUCHANH_AGR\RAG\rag_advanced\buoi_08")
sys.path.append(str(BASE_DIR))

from advanced_rag import get_advanced_status, prepare_semantic, semantic_search

class TestSemantic(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        os.environ["CHROMA_DB_PATH"] = self.temp_dir
        
    def tearDown(self):
        import chromadb
        chromadb.api.client.SharedSystemClient.clear_system_cache()
        shutil.rmtree(self.temp_dir, ignore_errors=True)
        if "CHROMA_DB_PATH" in os.environ:
            del os.environ["CHROMA_DB_PATH"]

    @patch('advanced_rag.init_advanced_config')
    @patch('rag.init_chroma')
    def test_status_no_collection_creation(self, mock_chroma, mock_config):
        mock_config.return_value = {
            "GEMINI_API_KEY": "fake_key",
            "GEMINI_EMBEDDING_MODEL": "test-model",
            "GEMINI_EMBEDDING_DIM": 128,
            "RERANKER_MODEL": "fake-reranker"
        }
        mock_client = MagicMock()
        mock_client.get_collection.side_effect = Exception("Not found")
        mock_chroma.return_value = mock_client
        
        get_advanced_status("test")
        mock_client.get_collection.assert_called_once()
        mock_client.create_collection.assert_not_called()

    @patch('advanced_rag.init_advanced_config')
    def test_prepare_fails_without_key(self, mock_config):
        mock_config.return_value = {"GEMINI_API_KEY": ""}
        with self.assertRaises(ValueError):
            prepare_semantic("hierarchical")

    @patch('advanced_rag.init_advanced_config')
    def test_search_fails_without_key(self, mock_config):
        mock_config.return_value = {"GEMINI_API_KEY": ""}
        with self.assertRaises(ValueError):
            semantic_search("test", 5, "hierarchical")

    @patch('advanced_rag.init_advanced_config')
    @patch('rag.get_query_embedding')
    @patch('rag.init_gemini')
    @patch('rag.init_chroma')
    def test_semantic_search_logic(self, mock_chroma, mock_gemini, mock_emb, mock_config):
        mock_config.return_value = {
            "GEMINI_API_KEY": "fake_key",
            "GEMINI_EMBEDDING_MODEL": "test-model",
            "GEMINI_EMBEDDING_DIM": 128
        }
        mock_emb.return_value = [0.1] * 128
        
        mock_col = MagicMock()
        mock_col.metadata = {"strategy": "test", "embedding_model": "test-model", "embedding_dim": 128}
        mock_col.count.return_value = 2
        mock_col.query.return_value = {
            "ids": [["1", "2"]],
            "documents": [["Doc 1", "Doc 2"]],
            "metadatas": [[{"source": "src1", "page_start": 1, "page_end": 1}, {"source": "src2", "page_start": 2, "page_end": 2}]],
            "distances": [[0.1, 0.2]]
        }
        
        mock_client = MagicMock()
        mock_client.get_collection.return_value = mock_col
        mock_chroma.return_value = mock_client
        
        res = semantic_search("query", 5, "test")
        
        self.assertEqual(len(res), 2)
        self.assertEqual(res[0]["chunk_id"], "1")
        self.assertEqual(res[0]["semantic_rank"], 1)
        self.assertEqual(res[0]["semantic_distance"], 0.1)

    @patch('advanced_rag.init_advanced_config')
    @patch('rag.get_query_embedding')
    @patch('rag.init_gemini')
    @patch('rag.init_chroma')
    def test_collection_mismatch_blocked(self, mock_chroma, mock_gemini, mock_emb, mock_config):
        mock_config.return_value = {
            "GEMINI_API_KEY": "fake_key",
            "GEMINI_EMBEDDING_MODEL": "test-model",
            "GEMINI_EMBEDDING_DIM": 128
        }
        mock_emb.return_value = [0.1] * 128
        
        mock_col = MagicMock()
        mock_col.metadata = {"strategy": "wrong-strategy", "embedding_model": "test-model", "embedding_dim": 128}
        
        mock_client = MagicMock()
        mock_client.get_collection.return_value = mock_col
        mock_chroma.return_value = mock_client
        
        with self.assertRaises(ValueError):
            semantic_search("query", 5, "test")

if __name__ == '__main__':
    unittest.main()
