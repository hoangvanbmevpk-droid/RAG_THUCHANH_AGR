import os
import sys
import pandas as pd
import json

base_dir = r'C:\RAG_THUCHANH_AGR\RAG\graph_rag_labs\buoi_14'
sys.path.append(base_dir)
from src.secure_retriever import SecureBM25Retriever, SecureDenseRetriever, SecureHybridRetriever
from src.reranker import CrossEncoderReranker

c_df = pd.read_csv(os.path.join(base_dir, 'data', 'processed', 'chunks_secure.csv'), encoding='utf-8-sig', dtype={'document_id': str})
q_df = pd.read_csv(os.path.join(base_dir, 'data', 'eval', 'questions.csv'), encoding='utf-8-sig')

bm25 = SecureBM25Retriever(c_df)
dense = SecureDenseRetriever(c_df, cache_dir=os.path.join(base_dir, 'cache'))
hybrid = SecureHybridRetriever(bm25, dense)
reranker = CrossEncoderReranker('cross-encoder/mmarco-mMiniLMv2-L12-H384-v1')

def get_sec_level(chunk_id):
    row = c_df[c_df['chunk_id'] == chunk_id].iloc[0]
    roles = row['allowed_roles']
    if 'Guest' in roles:
        return 'CONG_KHAI'
    elif 'Staff' in roles:
        return 'HAN_CHE_RUI_RO'
    else:
        return 'NOI_BO_NHAN_SU'

roles_to_check = ["Admin", "Risk_Manager", "Staff", "HR", "Guest"]

# 1. Thu thập Top-5 của Admin cho cả 15 câu hỏi (Ground truth 75 slots)
admin_top5_per_q = []
for idx, row in q_df.iterrows():
    q = row['question']
    cands = hybrid.retrieve(q, user_roles=["Admin"], top_k=20, candidate_k=20)
    top5 = reranker.rerank(q, cands, top_k=5)
    admin_top5_per_q.append(top5)

print("="*70)
print("CHI TIẾT MỨC BẢO MẬT CỦA 75 SLOTS TRONG TOP-5 CỦA ADMIN")
print("="*70)
total_slots = len(q_df) * 5
level_counts = {'CONG_KHAI': 0, 'HAN_CHE_RUI_RO': 0, 'NOI_BO_NHAN_SU': 0}

for q_idx, top5 in enumerate(admin_top5_per_q, 1):
    q_text = q_df.iloc[q_idx-1]['question']
    print(f"\nCâu {q_idx:02d}: {q_text[:60]}...")
    for rank, r in enumerate(top5, 1):
        cid = r['chunk_id']
        sec = get_sec_level(cid)
        level_counts[sec] += 1
        print(f"  Rank {rank}: {cid:15} | Mức: {sec:15} | Doc: {r['document_id']}")

print("\n" + "="*70)
print("TỔNG HỢP 75 SLOTS CỦA ADMIN:")
for sec, cnt in level_counts.items():
    print(f"- {sec:15}: {cnt:2d}/75 slots ({cnt/total_slots*100:.1f}%)")

print("\n" + "="*70)
print("SỐ SLOT MỖI VAI TRÒ BỊ CHẶN (KHÔNG ĐƯỢC XEM TRONG TOP-5 CỦA ADMIN):")
print("="*70)
for role in roles_to_check:
    blocked_slots = 0
    blocked_breakdown = {'HAN_CHE_RUI_RO': 0, 'NOI_BO_NHAN_SU': 0}
    for top5 in admin_top5_per_q:
        for r in top5:
            cid = r['chunk_id']
            row = c_df[c_df['chunk_id'] == cid].iloc[0]
            roles_str = row['allowed_roles']
            if role not in roles_str:
                blocked_slots += 1
                sec = get_sec_level(cid)
                blocked_breakdown[sec] += 1
    print(f"- Vai trò {role:12}: bị chặn {blocked_slots:2d}/75 slots ({blocked_slots/total_slots*100:.1f}%) | Chi tiết: {blocked_breakdown['HAN_CHE_RUI_RO']} Rủi ro, {blocked_breakdown['NOI_BO_NHAN_SU']} Nhân sự")
