import os
import sys
import argparse
import pandas as pd

# Thêm thư mục gốc buoi_14 vào sys.path để import từ src
base_dir = r"C:\RAG_THUCHANH_AGR\RAG\graph_rag_labs\buoi_14"
sys.path.append(base_dir)

from src.retrievers import BM25Retriever, DenseRetriever
from src.hybrid_retriever import HybridRetriever
from src.reranker import CrossEncoderReranker

sys.stdout.reconfigure(encoding='utf-8')

def main():
    parser = argparse.ArgumentParser(description="Pipeline: Hybrid Search + Reranker")
    parser.add_argument("--query", type=str, required=True, help="Câu hỏi để search")
    parser.add_argument("--top-k", type=int, default=5, help="Số lượng kết quả cuối cùng trả về")
    parser.add_argument("--candidate-k", type=int, default=20, help="Số lượng candidates từ Hybrid")
    args = parser.parse_args()
    
    data_path = os.path.join(base_dir, "data", "processed", "chunks_normalized.csv")
    cache_dir = os.path.join(base_dir, "cache")
    
    if not os.path.exists(data_path):
        print(f"Không tìm thấy {data_path}.")
        sys.exit(1)
        
    try:
        df = pd.read_csv(data_path, encoding='utf-8-sig')
    except:
        df = pd.read_csv(data_path, encoding='utf-8')
        
    # 1. Khởi tạo Pipeline
    bm25 = BM25Retriever(df)
    dense = DenseRetriever(df, cache_dir=cache_dir)
    hybrid = HybridRetriever(bm25, dense)
    reranker = CrossEncoderReranker()
    
    print("\n" + "="*70)
    print(f"QUERY: '{args.query}'")
    print("="*70 + "\n")
    
    # 2. Chạy Hybrid (Lấy candidate_k)
    hybrid_candidates = hybrid.retrieve(args.query, top_k=args.candidate_k, candidate_k=args.candidate_k)
    
    print("BEFORE RERANK (Hybrid Candidates Top 5)")
    print("\nRank | Chunk | RRF Score | Citation")
    print("-" * 70)
    # Chỉ in 5 candidates đầu tiên của Hybrid để so sánh cho gọn
    for r in hybrid_candidates[:args.top_k]:
        print(f"{r['final_rank']:4d} | {r['chunk_id']:6s} | {r['rrf_score']:.4f} | {r['citation']}")
        
    print("\n" + "*"*70)
    
    # 3. Chạy Reranker
    reranked_results = reranker.rerank(args.query, hybrid_candidates, top_k=args.top_k)
    
    print("\nAFTER RERANK")
    print("\nRank | Chunk | Hybrid Rank | Hybrid Score | Rerank Score | Citation")
    print("-" * 90)
    for r in reranked_results:
        print(f"{r['final_rank']:4d} | {r['chunk_id']:6s} | {str(r['hybrid_rank']):>11s} | {str(r['hybrid_score'])[:6]:>12s} | {r['rerank_score']:12.4f} | {r['citation']}")
        
if __name__ == "__main__":
    main()
