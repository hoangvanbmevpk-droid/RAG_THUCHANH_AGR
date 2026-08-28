import os
import sys
import time
import streamlit as st
import pandas as pd

base_dir = r"C:\RAG_THUCHANH_AGR\RAG\graph_rag_labs\buoi_14"
sys.path.append(base_dir)

from src.unified_retriever import UnifiedRetriever
from src.graph_hints import get_graph_hints

st.set_page_config(page_title="RAG Hybrid Search — Buổi 14", layout="wide", page_icon="⚡")

@st.cache_resource
def load_retriever():
    data_path = os.path.join(base_dir, "data", "processed", "chunks_normalized.csv")
    cache_dir = os.path.join(base_dir, "cache")
    return UnifiedRetriever(data_path, cache_dir)

retriever = load_retriever()

# --- SIDEBAR ---
with st.sidebar:
    st.header("⚙️ Cấu hình Retrieval")
    method_display_map = {
        "BM25": "bm25",
        "Dense": "dense",
        "Hybrid": "hybrid",
        "Hybrid + Rerank": "hybrid_rerank"
    }
    
    selected_method_display = st.radio(
        "Chọn phương pháp Retrieval (Method):",
        options=list(method_display_map.keys()),
        index=3 # Default: Hybrid + Rerank
    )
    method = method_display_map[selected_method_display]
    
    top_k = st.slider("Số kết quả hiển thị (Top-k):", min_value=1, max_value=20, value=5)
    
    st.divider()
    st.header("💡 Câu hỏi mẫu:")
    sample_questions = [
        "-- Tự nhập câu hỏi --",
        "Quy định an toàn vốn",
        "Mức phạt khi vi phạm quy định về tín dụng",
        "Thủ tục cấp giấy phép quỹ tín dụng nhân dân",
        "Quyền và nghĩa vụ của khách hàng vay vốn"
    ]
    selected_sample = st.selectbox("Chọn mẫu câu hỏi:", sample_questions)

# --- MAIN AREA ---
st.markdown("## ⚡ RAG Hybrid Search & Reranking — Buổi 14")
st.markdown("Hệ thống Nâng cấp Retrieval kết hợp BM25 Lexical, Dense Embedding, RRF Fusion & Cross-Encoder Reranker")

# Xử lý input từ selectbox hoặc tự nhập
if selected_sample != "-- Tự nhập câu hỏi --":
    default_query = selected_sample
else:
    default_query = ""

query = st.text_input("✏️ Nhập câu hỏi tìm kiếm:", value=default_query)

if st.button("🔍 Tìm kiếm Retrieval", type="primary", use_container_width=True):
    if not query.strip():
        st.warning("Vui lòng nhập câu hỏi tìm kiếm.")
    else:
        start_time = time.time()
        
        with st.spinner(f"Đang tìm kiếm bằng phương pháp {selected_method_display}..."):
            results = retriever.retrieve(query, method=method, top_k=top_k)
            
        end_time = time.time()
        duration = end_time - start_time
        
        st.success(f"✅ Đã tìm thấy {len(results)} kết quả bằng phương pháp **{selected_method_display}** trong {duration:.2f}s!")
        
        if not results:
            st.info("Không có kết quả phù hợp.")
        else:
            tab1, tab2, tab3 = st.tabs(["📑 Kết quả Top-K Reranked", "📊 Bảng So sánh Before/After Rerank", "🕸️ Graph Hints"])
            
            with tab1:
                for i, r in enumerate(results):
                    with st.expander(f"> [{i+1}] {r['citation']} | Score: {r['score']:.4f}", expanded=(i==0)):
                        col1, col2 = st.columns([3, 1])
                        with col1:
                            st.markdown(f"**Chunk ID:** `{r['chunk_id']}`")
                            st.info(r['text'])
                        with col2:
                            if method == "hybrid_rerank":
                                st.metric(label="Rerank Score", value=f"{r['score']:.4f}")
                                st.markdown("**BEFORE RERANK**")
                                st.markdown(f"- Hybrid Rank: `{r.get('hybrid_rank', 'N/A')}`")
                                st.markdown(f"- Hybrid Score: `{str(r.get('hybrid_score', 'N/A'))[:6]}`")
                            else:
                                st.metric(label="Score", value=f"{r['score']:.4f}")
                                
            with tab2:
                if method == "hybrid_rerank":
                    df_compare = pd.DataFrame([{
                        "Chunk ID": r["chunk_id"],
                        "Final Rank": r["rank"],
                        "Rerank Score": f"{r['score']:.4f}",
                        "Hybrid Rank (Before)": r.get("hybrid_rank", "N/A"),
                        "Hybrid Score (Before)": f"{r.get('hybrid_score', 0):.4f}" if isinstance(r.get('hybrid_score'), float) else r.get('hybrid_score', 'N/A')
                    } for r in results])
                    st.dataframe(df_compare, use_container_width=True)
                else:
                    st.info("Bảng so sánh thứ hạng chỉ khả dụng khi chọn phương pháp **Hybrid + Rerank**.")
                    
            with tab3:
                st.markdown("### Khám phá Đồ thị Tri thức (Mini KG)")
                for i, r in enumerate(results):
                    st.markdown(f"**Kết quả #{i+1} (`{r['chunk_id']}`)**")
                    hints = get_graph_hints(r['chunk_id'], r['document_id'])
                    
                    if hints["status"] == "OK":
                        if hints["related_chunks"] or hints["related_documents"]:
                            if hints["related_chunks"]:
                                st.markdown(f"- ➡️ **NEXT:** `{hints['related_chunks'][0]['chunk_id']}`")
                            if hints["related_documents"]:
                                for d in hints["related_documents"]:
                                    st.markdown(f"- 🔗 `{d['relation']}` ➡️ `{d['document_id']}` ({d['title'][:50]}...)")
                        else:
                            st.markdown("- *(Không có liên kết nào)*")
                    else:
                        st.error(hints["status"])
                        break # Chỉ báo lỗi 1 lần nếu Neo4j sập
                    st.divider()
