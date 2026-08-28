import streamlit as st
import os
import json
import time
from pathlib import Path
import sys
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.append(str(BASE_DIR))

# Import logic from advanced_rag.py
from advanced_rag import (
    init_advanced_config,
    advanced_query,
    compare_retrieval,
)
sys.path.append(str(BASE_DIR.parent.parent / "rag_foundation" / "buoi_07"))
from rag import get_collection_name, init_chroma

st.set_page_config(page_title="Advanced RAG Workshop", layout="wide")

@st.cache_data(show_spinner=False)
def load_config_cached():
    try:
        return init_advanced_config()
    except Exception as e:
        return None

def get_sidebar_status(config):
    st.sidebar.header("System Status")
    
    has_key = bool(config and config.get("GEMINI_API_KEY"))
    st.sidebar.markdown(f"**API Key:** {'✅' if has_key else '❌ Thiếu'}")
    
    if config:
        st.sidebar.markdown(f"**Final Top-K:** {config.get('FINAL_TOP_K')}")
        st.sidebar.markdown(f"**BM25/Semantic Cands:** {config.get('BM25_CANDIDATES')}/{config.get('SEMANTIC_CANDIDATES')}")
        st.sidebar.markdown(f"**RRF (k={config.get('RRF_K')}):** BM25 {config.get('RRF_BM25_WEIGHT')} | Sem {config.get('RRF_SEMANTIC_WEIGHT')}")
        st.sidebar.markdown(f"**Rerank Cands/Min:** {config.get('RERANK_CANDIDATES')} / {config.get('RERANK_MIN_SCORE')}")
        
        # Check cache model
        model_name = config.get("RERANKER_MODEL", "")
        model_folder = "models--" + model_name.replace("/", "--")
        hf_cache_dir = BASE_DIR / "storage" / "huggingface"
        cache_exists = (hf_cache_dir / model_folder).exists()
        
        st.sidebar.markdown(f"**Reranker:** {model_name}")
        st.sidebar.markdown(f"**Reranker Device:** {config.get('RERANK_DEVICE')}")
        st.sidebar.markdown(f"**Reranker Cache:** {'✅ Sẵn sàng' if cache_exists else '❌ Chưa tải'}")
        
        # Check semantic DB
        strategy = st.session_state.get("strategy", "hierarchical")
        col_name = get_collection_name(strategy, config.get("GEMINI_EMBEDDING_DIM", 768), config.get("GEMINI_EMBEDDING_MODEL", ""))
        try:
            client = init_chroma()
            col = client.get_collection(col_name)
            count = col.count()
            st.sidebar.markdown(f"**Semantic DB:** ✅ {count} chunks")
        except Exception:
            st.sidebar.markdown("**Semantic DB:** ❌ Chưa tạo (Cần chạy prepare-semantic qua CLI)")
        
        st.sidebar.markdown(f"**Collection:** {col_name}")
        
        if not cache_exists:
            st.sidebar.warning("⚠️ Reranker model chưa được cache. Vui lòng chạy lệnh CLI rerank lần đầu để tải model an toàn mà không chặn giao diện.")

def render_tab_answer(config):
    st.header("Hỏi đáp Advanced RAG")
    
    with st.form("query_form"):
        col1, col2 = st.columns([3, 1])
        with col1:
            question = st.text_input("Nhập câu hỏi:")
        with col2:
            mode = st.selectbox("Retrieval Mode", ["hybrid_rerank", "hybrid", "semantic", "bm25"], index=0)
        
        submitted = st.form_submit_button("Chạy Pipeline")
        
    if submitted and question:
        if not config or not config.get("GEMINI_API_KEY"):
            st.error("Thiếu cấu hình hoặc GEMINI_API_KEY. Vui lòng kiểm tra .env.")
            return
            
        with st.spinner("Đang chạy Retrieval & Generation..."):
            try:
                res = advanced_query(question, mode, st.session_state.strategy)
                st.session_state.last_result = res
            except Exception as e:
                st.error(f"Lỗi hệ thống: {e}")
                return
                
    if "last_result" in st.session_state:
        res = st.session_state.last_result
        st.markdown(f"**Status:** `{res['status']}` | **Mode:** `{res['mode']}`")
        
        if res["status"] == "reranker_unavailable":
            st.error("⚠️ Reranker model chưa được tải về máy hoặc tải lỗi. Không thể xếp hạng! Vui lòng chạy CLI `rerank` thủ công để tải model (hơn 2GB). Hệ thống tuyệt đối không dùng fallback điểm rác.")
            return
            
        if res["status"] == "insufficient_evidence":
            st.warning("⚠️ Không có chứng cứ nào vượt qua mốc Gating. Đã từ chối gọi LLM để chống Hallucination.")
            
        if res["answer"]:
            st.success(res["answer"])
            if res["warnings"]:
                for w in res["warnings"]:
                    st.warning(w)
                    
        st.subheader("Citations & Evidence Cards")
        for c in res.get("evidence", []):
            accepted = "✅ Đạt chuẩn (Accepted)" if c.get("accepted") else "❌ Bị loại (Rejected)"
            with st.expander(f"{c.get('generation_label', '[N/A]')} | {c['chunk_id']} | {accepted}"):
                st.write(c["text"])
                st.caption(f"Source: {c['source']} | Page: {c['page_start']}")
                
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("BM25 Rank/Score", f"{c.get('bm25_rank', '-')} / {c.get('bm25_score', '-')}")
                m2.metric("Sem Rank/Dist", f"{c.get('semantic_rank', '-')} / {c.get('semantic_distance', '-')}")
                m3.metric("RRF Fused Rank", f"{c.get('fused_rank', '-')} / {c.get('rrf_score', '-')}")
                
                rank_change = c.get('rank_change')
                r_chg_str = f"+{rank_change}" if type(rank_change) is int and rank_change > 0 else str(rank_change)
                m4.metric("Rerank Pos (Change)", f"{c.get('rerank_rank', '-')}", delta=r_chg_str if rank_change else None)

def render_tab_comparison(config):
    st.header("So sánh Retrieval (Compare Mode)")
    st.info("Chạy cùng 1 câu hỏi qua toàn bộ 4 chế độ để xem sự thay đổi thứ hạng (Rank Movement). Hoàn toàn không gọi Generation LLM.")
    
    question = st.text_input("Nhập câu hỏi so sánh:", key="compare_q")
    if st.button("Tiến hành so sánh"):
        if not config:
            st.error("Lỗi cấu hình.")
            return
            
        with st.spinner("Đang chạy 4 luồng Retrieval độc lập..."):
            try:
                res_list = compare_retrieval(question, st.session_state.strategy)
            except Exception as e:
                st.error(f"Lỗi: {e}")
                return
                
            st.success("So sánh hoàn tất!")
            
            all_chunks = {}
            for r in res_list:
                mode = r["mode"]
                if "error" in r:
                    continue
                for i, c in enumerate(r["candidates"], 1):
                    cid = c["chunk_id"]
                    if cid not in all_chunks:
                        all_chunks[cid] = {"Chunk ID": cid, "bm25": "-", "semantic": "-", "hybrid": "-", "hybrid_rerank": "-", "Rank Change": "-"}
                    all_chunks[cid][mode] = i
                    if mode == "hybrid_rerank" and "rank_change" in c and c["rank_change"] is not None:
                        chg = c["rank_change"]
                        all_chunks[cid]["Rank Change"] = f"+{chg}" if chg > 0 else str(chg)
                        
            df = pd.DataFrame(list(all_chunks.values()))
            if not df.empty:
                df = df[["Chunk ID", "bm25", "semantic", "hybrid", "hybrid_rerank", "Rank Change"]]
                df.columns = ["Chunk ID", "BM25 Rank", "Semantic Rank", "Fused Rank", "Rerank Rank", "Rank Change"]
                st.dataframe(df, use_container_width=True)
            else:
                st.info("Không tìm thấy kết quả nào.")
                
            st.subheader("Báo cáo Latency")
            l_df = pd.DataFrame([{"Mode": r["mode"], "Latency (ms)": r["latency_ms"], "Status": r.get("error", "OK")} for r in res_list])
            st.table(l_df)

def render_tab_trace():
    st.header("Pipeline Trace & Metrics")
    if "last_result" not in st.session_state:
        st.info("Chưa có lượt truy vấn nào để hiển thị Trace. Hãy quay lại Tab 1.")
        return
        
    trace = st.session_state.last_result["trace"]
    
    st.subheader("Lưu lượng Candidate (Data Flow)")
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("BM25 Candidates", trace.get("bm25_candidates", 0))
    c2.metric("Semantic Candidates", trace.get("semantic_candidates", 0))
    c3.metric("Union (Overlap)", f"{trace.get('union', 0)} ({trace.get('overlap', 0)})")
    c4.metric("Reranked", trace.get("reranked", trace.get("rerank_candidate_count", 0)))
    c5.metric("Final Accepted", trace.get("accepted", 0))
    
    st.subheader("Thời gian xử lý (Latency)")
    lat = trace.get("latency_ms", {})
    lc1, lc2, lc3, lc4, lc5, lc6 = st.columns(6)
    lc1.metric("BM25 (ms)", lat.get("tokenize_bm25", lat.get("bm25", 0)))
    lc2.metric("Semantic (ms)", lat.get("semantic", 0))
    lc3.metric("RRF Fusion (ms)", lat.get("fusion", 0))
    lc4.metric("Reranking (ms)", lat.get("rerank", 0))
    lc5.metric("Generation (ms)", lat.get("generation", 0))
    lc6.metric("TOTAL (ms)", lat.get("total", 0))
    
    st.markdown("---")
    st.info("""
    **Ghi chú Diễn giải (Interpretation):**
    - **BM25 Score:** Điểm Lexical Okapi (Càng cao càng tốt, có thể ra số âm nếu hiếm).
    - **Cosine Distance:** Khoảng cách góc Semantic (Càng thấp càng tốt).
    - **RRF Score:** Điểm dung hợp tỷ lệ nghịch với Rank (Càng cao càng tốt).
    - **Rerank Score:** Điểm phân loại Cross-Encoder qua Sigmoid (Càng cao càng tốt). *Lưu ý: Đây không phải xác suất (probability) chính xác của kết quả thật.*
    """)

def render_tab_eval():
    st.header("Đánh giá tự động (Evaluation Benchmark)")
    st.markdown("Đọc báo cáo Metrics do module `evaluate.py` sinh ra tự động. Module này không tự động gọi API khi mở tab.")
    
    report_file = BASE_DIR / "reports" / "eval_report.json"
    
    if not report_file.exists():
        st.warning(f"Chưa có report hợp lệ tại `reports/eval_report.json`. Hãy chờ quá trình Benchmark hoàn tất để có số liệu khách quan. Không kết luận Winner khi chưa có Report.")
        if st.button("🔄 Tải lại báo cáo (Refresh)"):
            st.rerun()
        return
        
    try:
        with open(report_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            
        if data.get("needs_human_review"):
            st.error("🚨 CẢNH BÁO: Bộ Gold Dataset có flag `needs_human_review=true`. Kết quả chạy có thể chưa chuẩn do nhãn Gold cần kiểm duyệt tay.")
            
        st.subheader("Bảng so sánh Metrics")
        metrics = data.get("metrics", {})
        if metrics:
            m_df = pd.DataFrame(metrics).T
            st.dataframe(m_df, use_container_width=True)
            
        st.subheader("Báo cáo Latency (ms)")
        latency = data.get("latency", {})
        if latency:
            l_df = pd.DataFrame(latency).T
            st.dataframe(l_df, use_container_width=True)
            
    except Exception as e:
        st.error(f"Lỗi đọc report: {e}")

def main():
    st.title("Advanced RAG Workshop - Pipeline Analytics")
    
    config = load_config_cached()
    
    if "strategy" not in st.session_state:
        st.session_state.strategy = "hierarchical"
        
    st.sidebar.selectbox("Chunking Strategy", ["hierarchical", "page"], key="strategy")
    
    get_sidebar_status(config)
    
    tab1, tab2, tab3, tab4 = st.tabs(["Hỏi đáp Advanced RAG", "So sánh Retrieval", "Pipeline Trace", "Đánh giá Benchmark"])
    
    with tab1:
        render_tab_answer(config)
    with tab2:
        render_tab_comparison(config)
    with tab3:
        render_tab_trace()
    with tab4:
        render_tab_eval()

if __name__ == "__main__":
    main()
