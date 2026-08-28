import os
import sys
import argparse
import pandas as pd

# Add src to sys path
base_dir = r"C:\RAG_THUCHANH_AGR\RAG\graph_rag_labs\buoi_14"
sys.path.append(base_dir)

from src.retrievers import BM25Retriever, DenseRetriever

sys.stdout.reconfigure(encoding='utf-8')

def main():
    parser = argparse.ArgumentParser(description="Baseline Retrieval (BM25 vs Dense)")
    parser.add_argument("--query", type=str, required=True, help="Câu hỏi để search")
    parser.add_argument("--top-k", type=int, default=5, help="Số lượng kết quả trả về")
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
        
    # Init retrievers
    bm25 = BM25Retriever(df)
    dense = DenseRetriever(df, cache_dir=cache_dir)
    
    print("\n" + "="*50)
    print(f"QUERY: '{args.query}'")
    print("="*50 + "\n")
    
    # Run BM25
    bm25_results = bm25.retrieve(args.query, top_k=args.top_k)
    print("----------------")
    print("BM25 RESULTS")
    print("----------------")
    for r in bm25_results:
        text_preview = r['text'][:150].replace('\n', ' ') + "..." if len(r['text']) > 150 else r['text']
        print(f"Rank {r['rank']} | Score: {r['retrieval_score']:.4f}")
        print(f"Citation: {r['citation']}")
        print(f"Snippet: {text_preview}\n")

    # Run Dense
    dense_results = dense.retrieve(args.query, top_k=args.top_k)
    print("----------------")
    print("DENSE RESULTS")
    print("----------------")
    for r in dense_results:
        text_preview = r['text'][:150].replace('\n', ' ') + "..." if len(r['text']) > 150 else r['text']
        print(f"Rank {r['rank']} | Score: {r['retrieval_score']:.4f}")
        print(f"Citation: {r['citation']}")
        print(f"Snippet: {text_preview}\n")
        
if __name__ == "__main__":
    main()
