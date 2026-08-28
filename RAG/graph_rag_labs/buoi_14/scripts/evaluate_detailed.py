import os
import sys
import pandas as pd
import numpy as np

base_dir = r"C:\RAG_THUCHANH_AGR\RAG\graph_rag_labs\buoi_14"
sys.path.append(base_dir)

from src.retrievers import BM25Retriever, DenseRetriever
from src.hybrid_retriever import HybridRetriever
from src.reranker import CrossEncoderReranker

sys.stdout.reconfigure(encoding='utf-8')

def calc_metrics(results, expected_ids):
    hit_1, hit_3, hit_5, mrr = 0, 0, 0, 0.0
    for i, res in enumerate(results[:5]):
        if str(res.get('document_id', '')) in expected_ids:
            if i == 0: hit_1 = 1
            if i < 3: hit_3 = 1
            hit_5 = 1
            mrr = 1.0 / (i + 1)
            break
    return hit_1, hit_3, hit_5, mrr

def evaluate_model(bm25, dense, hybrid, reranker_model_name):
    print(f"\n--- Đang đánh giá với Reranker: {reranker_model_name} ---")
    reranker = CrossEncoderReranker(model_name=reranker_model_name)
    
    q_df = pd.read_csv(os.path.join(base_dir, "data", "eval", "questions.csv"), encoding='utf-8-sig')
    
    metrics = {
        'ma_so_hieu': {'BM25': [0,0,0,0], 'Dense': [0,0,0,0], 'Hybrid': [0,0,0,0], 'Reranker': [0,0,0,0], 'count': 0},
        'ngu_nghia': {'BM25': [0,0,0,0], 'Dense': [0,0,0,0], 'Hybrid': [0,0,0,0], 'Reranker': [0,0,0,0], 'count': 0},
        'ket_hop': {'BM25': [0,0,0,0], 'Dense': [0,0,0,0], 'Hybrid': [0,0,0,0], 'Reranker': [0,0,0,0], 'count': 0}
    }
    
    failures = {'BM25': [], 'Dense': [], 'Hybrid': [], 'Reranker': []}
    
    rerank_scores = []
    cases_reranker_failed_hybrid_passed = []
    
    for idx, row in q_df.iterrows():
        q_id = row['id']
        query = row['question']
        expected_ids = [s.strip() for s in str(row['gold_document_ids']).split(',')]
        q_type = row['loai']
        
        metrics[q_type]['count'] += 1
        
        bm25_res = bm25.retrieve(query, top_k=5)
        h1, h3, h5, mrr = calc_metrics(bm25_res, expected_ids)
        metrics[q_type]['BM25'] = [x + y for x, y in zip(metrics[q_type]['BM25'], [h1, h3, h5, mrr])]
        if h1 == 0: failures['BM25'].append(q_id)
        
        dense_res = dense.retrieve(query, top_k=5)
        h1_d, h3_d, h5_d, mrr_d = calc_metrics(dense_res, expected_ids)
        metrics[q_type]['Dense'] = [x + y for x, y in zip(metrics[q_type]['Dense'], [h1_d, h3_d, h5_d, mrr_d])]
        if h1_d == 0: failures['Dense'].append(q_id)
        
        hybrid_res = hybrid.retrieve(query, top_k=5, candidate_k=20)
        h1_h, h3_h, h5_h, mrr_h = calc_metrics(hybrid_res, expected_ids)
        metrics[q_type]['Hybrid'] = [x + y for x, y in zip(metrics[q_type]['Hybrid'], [h1_h, h3_h, h5_h, mrr_h])]
        if h1_h == 0: failures['Hybrid'].append(q_id)
        
        hybrid_cands = hybrid.retrieve(query, top_k=20, candidate_k=20)
        rerank_res = reranker.rerank(query, hybrid_cands, top_k=5)
        h1_r, h3_r, h5_r, mrr_r = calc_metrics(rerank_res, expected_ids)
        metrics[q_type]['Reranker'] = [x + y for x, y in zip(metrics[q_type]['Reranker'], [h1_r, h3_r, h5_r, mrr_r])]
        if h1_r == 0: failures['Reranker'].append(q_id)
        
        # Collect reranker scores
        for r in rerank_res:
            rerank_scores.append(r['rerank_score'])
            
        # Case where Reranker failed but Hybrid was right
        if h1_r == 0 and h1_h == 1:
            cases_reranker_failed_hybrid_passed.append({
                "q_id": q_id,
                "query": query,
                "expected": expected_ids,
                "hybrid_top1_score": hybrid_res[0].get('rrf_score', 0),
                "hybrid_top1_doc": hybrid_res[0].get('document_id', ''),
                "reranker_top1_score": rerank_res[0].get('rerank_score', 0) if rerank_res else 0,
                "reranker_top1_doc": rerank_res[0].get('document_id', '') if rerank_res else '',
                # find the correct doc in reranker's list and its score
                "expected_doc_rerank_score": next((r['rerank_score'] for r in rerank_res if str(r['document_id']) in expected_ids), "NOT IN TOP 5")
            })
            
    print(f"Reranker scores - Min: {min(rerank_scores):.4f}, Max: {max(rerank_scores):.4f}, Avg: {np.mean(rerank_scores):.4f}")
    
    # Print metrics by type
    print("\n--- BẢNG KẾT QUẢ THEO LOẠI CÂU HỎI ---")
    for q_type, count in [('ma_so_hieu', 5), ('ngu_nghia', 5), ('ket_hop', 5)]:
        print(f"\nLoại: {q_type.upper()} ({count} câu)")
        print("| Phương pháp | Hit@1 | Hit@3 | Hit@5 | MRR |")
        print("|---|---|---|---|---|")
        for method in ['BM25', 'Dense', 'Hybrid', 'Reranker']:
            m = metrics[q_type][method]
            print(f"| {method} | {m[0]/count:.2%} | {m[1]/count:.2%} | {m[2]/count:.2%} | {m[3]/count:.3f} |")
            
    # Print Failures
    print("\n--- DANH SÁCH CÂU TRƯỢT (Hit@1 = 0) ---")
    for method in ['BM25', 'Dense', 'Hybrid', 'Reranker']:
        print(f"{method}: {', '.join(failures[method]) if failures[method] else 'Không có'}")
        
    print("\n--- CÁC CA RERANKER XẾP SAI TRONG KHI HYBRID XẾP ĐÚNG ---")
    for c in cases_reranker_failed_hybrid_passed:
        print(f"\nCâu hỏi ({c['q_id']}): {c['query']}")
        print(f"Tài liệu đúng: {c['expected']}")
        print(f"Hybrid Top 1: Doc {c['hybrid_top1_doc']} (RRF score: {c['hybrid_top1_score']:.4f}) -> ĐÚNG")
        print(f"Reranker Top 1: Doc {c['reranker_top1_doc']} (Rerank score: {c['reranker_top1_score']:.4f}) -> SAI")
        print(f"Điểm rerank của tài liệu ĐÚNG: {c['expected_doc_rerank_score']}")

    return metrics, rerank_scores

def main():
    corpus_path = os.path.join(base_dir, "data", "processed", "chunks_normalized.csv")
    cache_dir = os.path.join(base_dir, "cache")
    
    c_df = pd.read_csv(corpus_path, encoding='utf-8-sig', dtype={'document_id': str})
    
    print("Khởi tạo hệ thống...")
    bm25 = BM25Retriever(c_df)
    dense = DenseRetriever(c_df, cache_dir=cache_dir)
    hybrid = HybridRetriever(bm25, dense)
    
    evaluate_model(bm25, dense, hybrid, "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1")
    evaluate_model(bm25, dense, hybrid, "BAAI/bge-reranker-base")

if __name__ == "__main__":
    main()
