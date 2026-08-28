import math
import json
import time
import argparse
from pathlib import Path
from datetime import datetime

import sys
BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.append(str(BASE_DIR))

from advanced_rag import unified_retrieve, init_advanced_config

def compute_recall_at_k(retrieved: list[str], relevant: list[str], k: int) -> float:
    if not relevant: return 1.0 if not retrieved else 0.0
    ret_k = retrieved[:k]
    hits = set(ret_k).intersection(set(relevant))
    return len(hits) / len(relevant)

def compute_mrr_at_k(retrieved: list[str], relevant: list[str], k: int) -> float:
    if not relevant: return 1.0 if not retrieved else 0.0
    for i, doc in enumerate(retrieved[:k]):
        if doc in relevant:
            return 1.0 / (i + 1)
    return 0.0

def compute_ndcg_at_k(retrieved: list[str], relevant: list[str], k: int) -> float:
    if not relevant: return 1.0 if not retrieved else 0.0
    dcg = 0.0
    for i, doc in enumerate(retrieved[:k]):
        if doc in relevant:
            dcg += 1.0 / math.log2(i + 2)
            
    idcg = 0.0
    ideal_hits = min(k, len(relevant))
    for i in range(ideal_hits):
        idcg += 1.0 / math.log2(i + 2)
        
    return dcg / idcg if idcg > 0 else 0.0

def run_evaluation(strategy: str, k: int):
    config = init_advanced_config()
    q_file = BASE_DIR / "eval" / "questions.json"
    
    with open(q_file, "r", encoding="utf-8") as f:
        questions = json.load(f)
        
    needs_review = any(q.get("needs_human_review", False) for q in questions)
    
    modes = ["bm25", "semantic", "hybrid", "hybrid_rerank"]
    results = {m: {"recall": [], "mrr": [], "ndcg": [], "latencies": []} for m in modes}
    
    for q in questions:
        query_id = q["query_id"]
        question = q["question"]
        relevant = q["relevant_chunk_ids"]
        in_scope = q.get("scope", "in_scope") == "in_scope"
        
        for mode in modes:
            trace = {"latency_ms": {}}
            try:
                t0 = time.perf_counter()
                cands = unified_retrieve(question, mode, strategy, config, trace)
                retrieved_ids = [c["chunk_id"] for c in cands]
                lat = (time.perf_counter() - t0) * 1000
                
                if in_scope:
                    results[mode]["recall"].append(compute_recall_at_k(retrieved_ids, relevant, k))
                    results[mode]["mrr"].append(compute_mrr_at_k(retrieved_ids, relevant, k))
                    results[mode]["ndcg"].append(compute_ndcg_at_k(retrieved_ids, relevant, k))
                results[mode]["latencies"].append(lat)
            except Exception as e:
                if "reranker_unavailable" in str(e):
                    print(f"[{query_id}] {mode} NOT RUN (reranker_unavailable)")
                    results[mode]["latencies"].append(0)
                else:
                    print(f"[{query_id}] Lỗi query trên {mode}: {e}")
                
    report = {
        "timestamp": datetime.now().isoformat(),
        "strategy": strategy,
        "k": k,
        "config": config,
        "needs_human_review": needs_review,
        "metrics": {},
        "latency": {}
    }
    
    for mode in modes:
        recs = results[mode]["recall"]
        mrrs = results[mode]["mrr"]
        ndcgs = results[mode]["ndcg"]
        lats = sorted(results[mode]["latencies"])
        
        report["metrics"][mode] = {
            "Recall@K": round(sum(recs) / len(recs), 4) if recs else 0.0,
            "MRR@K": round(sum(mrrs) / len(mrrs), 4) if mrrs else 0.0,
            "nDCG@K": round(sum(ndcgs) / len(ndcgs), 4) if ndcgs else 0.0
        }
        report["latency"][mode] = {
            "mean_ms": round(sum(lats) / len(lats), 2) if lats else 0.0,
            "p50_ms": round(lats[len(lats)//2], 2) if lats else 0.0
        }
        
    out_dir = BASE_DIR / "reports"
    out_dir.mkdir(exist_ok=True)
    with open(out_dir / "eval_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
        
    print("\n--- EVALUATION METRICS ---")
    print(json.dumps(report["metrics"], indent=2))
    
    if needs_review:
        print("\nWARNING: needs_human_review=true. Gold labels exist but require human validation. No official winner declared.")
        
    return report

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--strategy", required=True)
    parser.add_argument("--k", type=int, default=5)
    args = parser.parse_args()
    
    run_evaluation(args.strategy, args.k)
