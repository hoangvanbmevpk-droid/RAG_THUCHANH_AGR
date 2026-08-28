import os, sys, pandas as pd, numpy as np
base_dir = r'C:\RAG_THUCHANH_AGR\RAG\graph_rag_labs\buoi_14'
sys.path.append(base_dir)
from src.retrievers import BM25Retriever, DenseRetriever
from src.hybrid_retriever import HybridRetriever
from src.reranker import CrossEncoderReranker

c_df = pd.read_csv(os.path.join(base_dir, 'data', 'processed', 'chunks_normalized.csv'), encoding='utf-8-sig', dtype={'document_id': str})
bm25 = BM25Retriever(c_df)
dense = DenseRetriever(c_df, cache_dir=os.path.join(base_dir, 'cache'))
hybrid = HybridRetriever(bm25, dense)
reranker = CrossEncoderReranker('cross-encoder/mmarco-mMiniLMv2-L12-H384-v1')
q_df = pd.read_csv(os.path.join(base_dir, 'data', 'eval', 'questions.csv'), encoding='utf-8-sig')

metrics = { 'BM25': 0, 'Dense': 0, 'Hybrid': 0, 'Reranker': 0 }

for idx, row in q_df.iterrows():
    q_id = row['id']
    query = row['question']
    expected_ids = [s.strip() for s in str(row['gold_document_ids']).split(',')]
    
    b_res = bm25.retrieve(query, top_k=5)
    if any(str(r.get('document_id', '')) in expected_ids for r in b_res[:1]): metrics['BM25'] += 1
    
    d_res = dense.retrieve(query, top_k=5)
    if any(str(r.get('document_id', '')) in expected_ids for r in d_res[:1]): metrics['Dense'] += 1
    
    h_res = hybrid.retrieve(query, top_k=5, candidate_k=20)
    if any(str(r.get('document_id', '')) in expected_ids for r in h_res[:1]): metrics['Hybrid'] += 1
    
    h_cands = hybrid.retrieve(query, top_k=20, candidate_k=20)
    r_res = reranker.rerank(query, h_cands, top_k=5)
    if any(str(r.get('document_id', '')) in expected_ids for r in r_res[:1]): metrics['Reranker'] += 1

    if q_id in ['Q06', 'Q07', 'Q10']:
        h_hit5 = False
        r_hit5 = False
        h_idx, r_idx = -1, -1
        for i, r in enumerate(h_res[:5]):
            if str(r.get('document_id', '')) in expected_ids:
                h_hit5 = True
                h_idx = i
                break
        for i, r in enumerate(r_res[:5]):
            if str(r.get('document_id', '')) in expected_ids:
                r_hit5 = True
                r_idx = i
                break
        if h_hit5 and not r_hit5:
            print(f'FOUND: {q_id}')
            print(f'Query: {query}')
            print(f'Rank in Hybrid: {h_idx + 1}')
            
            full_r_res = reranker.rerank(query, h_cands, top_k=20)
            gold_score = 0
            gold_doc = ''
            for r in full_r_res:
                if str(r.get('document_id', '')) in expected_ids:
                    gold_score = r.get('rerank_score')
                    gold_doc = r.get('document_id')
                    break
            usurper = full_r_res[0]
            print(f"Gold Doc {gold_doc} score: {gold_score:.4f}")
            print(f"Usurper Doc {usurper.get('document_id','')} score: {usurper.get('rerank_score',0):.4f}")
            print('-'*40)

print('OVERALL:', metrics)
