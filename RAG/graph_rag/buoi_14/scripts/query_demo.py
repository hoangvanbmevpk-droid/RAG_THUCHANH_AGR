import os
import sys
import argparse

base_dir = r"C:\RAG_THUCHANH_AGR\RAG\graph_rag_labs\buoi_14"
sys.path.append(base_dir)

from src.unified_retriever import UnifiedRetriever
from src.graph_hints import get_graph_hints

sys.stdout.reconfigure(encoding='utf-8')

def main():
    parser = argparse.ArgumentParser(description="Query Demo (Unified Retrieval)")
    parser.add_argument("--query", type=str, required=True, help="Câu hỏi để search")
    parser.add_argument("--method", type=str, default="hybrid_rerank", choices=["bm25", "dense", "hybrid", "hybrid_rerank"])
    parser.add_argument("--top-k", type=int, default=5, help="Số lượng kết quả")
    args = parser.parse_args()
    
    data_path = os.path.join(base_dir, "data", "processed", "chunks_normalized.csv")
    cache_dir = os.path.join(base_dir, "cache")
    
    retriever = UnifiedRetriever(data_path, cache_dir)
    
    print("\n" + "="*80)
    print(f"QUERY: '{args.query}' | METHOD: {args.method.upper()}")
    print("="*80 + "\n")
    
    results = retriever.retrieve(args.query, method=args.method, top_k=args.top_k)
    
    for r in results:
        print(f"Rank {r['rank']} | Chunk: {r['chunk_id']} | Doc: {r['document_id']}")
        print(f"Citation: {r['citation']}")
        if args.method == "hybrid_rerank":
            print(f"Rerank Score: {r['score']:.4f} | Hybrid Score: {r.get('hybrid_score', 'N/A')} | Hybrid Rank: {r.get('hybrid_rank', 'N/A')}")
        else:
            print(f"Score: {r['score']:.4f}")
            
        print(f"Text Preview: {r['text'][:150]}...")
        
        # Lấy Graph Hints
        print("\n--- GRAPH HINTS ---")
        hints = get_graph_hints(r['chunk_id'], r['document_id'])
        if hints["status"] == "OK":
            if hints["related_chunks"]:
                print("  => NEXT Chunk:", hints["related_chunks"][0]["chunk_id"])
            if hints["related_documents"]:
                for d in hints["related_documents"]:
                    print(f"  => {d['relation']} -> {d['document_id']} ({d['title'][:50]}...)")
            if not hints["related_chunks"] and not hints["related_documents"]:
                print("  => (Không có node liên quan)")
        else:
            print(f"  => {hints['status']}")
        print("-" * 80 + "\n")

if __name__ == "__main__":
    main()
