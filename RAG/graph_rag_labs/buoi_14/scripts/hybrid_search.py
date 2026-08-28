import os
import sys
import argparse
import pandas as pd

# Thêm thư mục gốc buoi_14 vào sys.path để import từ src
base_dir = r"C:\RAG_THUCHANH_AGR\RAG\graph_rag_labs\buoi_14"
sys.path.append(base_dir)

from src.retrievers import BM25Retriever, DenseRetriever
from src.hybrid_retriever import HybridRetriever

sys.stdout.reconfigure(encoding='utf-8')

def main():
    parser = argparse.ArgumentParser(description="Hybrid Search (BM25 + Dense RRF)")
    parser.add_argument("--query", type=str, required=True, help="Câu hỏi để search")
    parser.add_argument("--top-k", type=int, default=5, help="Số lượng kết quả trả về")
    parser.add_argument("--candidate-k", type=int, default=20, help="Số lượng candidates mỗi retriever")
    args = parser.parse_args()
    
    data_path = os.path.join(base_dir, "data", "processed", "chunks_normalized.csv")
    cache_dir = os.path.join(base_dir, "cache")
    
    if not os.path.exists(data_path):
        print(f"Không tìm thấy {data_path}. Vui lòng chạy prepare_corpus.py trước.")
        sys.exit(1)
        
    try:
        df = pd.read_csv(data_path, encoding='utf-8-sig')
    except:
        df = pd.read_csv(data_path, encoding='utf-8')
        
    # Khởi tạo 2 retriever độc lập sử dụng chung 1 corpus
    bm25 = BM25Retriever(df)
    dense = DenseRetriever(df, cache_dir=cache_dir)
    
    # Khởi tạo Hybrid Retriever
    hybrid = HybridRetriever(bm25, dense)
    
    print("\n" + "="*50)
    print(f"QUERY: '{args.query}'")
    print("="*50 + "\n")
    
    # Chạy Hybrid
    hybrid_results = hybrid.retrieve(args.query, top_k=args.top_k, candidate_k=args.candidate_k)
    print("HYBRID RESULTS")
    print("\nRank | Chunk | BM25 rank | Dense rank | RRF | Citation")
    print("-" * 80)
    for r in hybrid_results:
        print(f"{r['final_rank']:4d} | {r['chunk_id']:6s} | {str(r['bm25_rank']):>9s} | {str(r['dense_rank']):>10s} | {r['rrf_score']:.4f} | {r['citation']}")
        
if __name__ == "__main__":
    main()
