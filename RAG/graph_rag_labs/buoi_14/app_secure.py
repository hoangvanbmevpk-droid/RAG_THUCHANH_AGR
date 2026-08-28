import os
# === Tắt progress bar TRƯỚC mọi import HF/torch ===
os.environ["HF_HUB_DISABLE_PROGRESS_BARS"] = "1"
os.environ["TQDM_DISABLE"] = "1"

import streamlit as st
import json
import pandas as pd
import html
import time

st.set_page_config(page_title="Secure GraphRAG", layout="wide")

BASE_DIR = r"C:\RAG_THUCHANH_AGR\RAG\graph_rag_labs\buoi_14"
DATA_DIR = os.path.join(BASE_DIR, "data", "processed")

# Load .env một lần cho config (KHÔNG nạp model)
from dotenv import load_dotenv
load_dotenv(os.path.join(BASE_DIR, ".env"))

# ========================================================================
# PHẦN 1: LOAD NHẸ — chỉ đọc file, không import torch/sentence_transformers
# ========================================================================

@st.cache_data
def load_roles():
    roles_file = os.path.join(BASE_DIR, "roles.json")
    if os.path.exists(roles_file):
        with open(roles_file, 'r', encoding='utf-8') as f:
            return json.load(f)['roles']
    return ["Admin", "HR", "Risk_Manager", "Staff", "Guest"]

@st.cache_data
def load_corpus_df():
    return pd.read_csv(os.path.join(DATA_DIR, "chunks_secure.csv"),
                       encoding='utf-8-sig', dtype={'document_id': str})

@st.cache_data
def load_corpus_stats():
    c_df = pd.read_csv(os.path.join(DATA_DIR, "chunks_secure.csv"), encoding='utf-8-sig')
    total = len(c_df)

    role_counts = {role: 0 for role in load_roles()}
    for roles_str in c_df['allowed_roles']:
        roles = eval(roles_str)
        for r in roles:
            if r in role_counts:
                role_counts[r] += 1

    def get_sec_level(roles_list):
        if "Guest" in roles_list: return "CONG_KHAI"
        if "Staff" in roles_list: return "HAN_CHE_RUI_RO"
        return "NOI_BO_NHAN_SU"

    chunk_meta = {}
    for _, row in c_df.iterrows():
        roles = eval(row['allowed_roles'])
        chunk_meta[row['chunk_id']] = {
            'level': get_sec_level(roles),
            'roles': roles,
            'article': row.get('article', ''),
            'so_ky_hieu': row.get('so_ky_hieu', ''),
            'text': str(row['text'])
        }

    return total, role_counts, chunk_meta

roles_list = load_roles()
total_chunks, role_counts, chunk_meta = load_corpus_stats()

# ========================================================================
# PHẦN 2: LOAD LƯỜI — mỗi retriever nạp RIÊNG, chỉ khi người dùng chọn
#          import torch/sentence_transformers nằm BÊN TRONG các hàm này
# ========================================================================

@st.cache_resource(show_spinner=False)
def get_bm25():
    """BM25 — KHÔNG cần SentenceTransformer, KHÔNG nạp torch."""
    import sys
    if BASE_DIR not in sys.path:
        sys.path.insert(0, BASE_DIR)
    from src.secure_retriever import SecureBM25Retriever
    return SecureBM25Retriever(load_corpus_df())

@st.cache_resource(show_spinner=False)
def get_dense():
    """Dense — nạp SentenceTransformer."""
    import sys
    if BASE_DIR not in sys.path:
        sys.path.insert(0, BASE_DIR)
    from src.secure_retriever import SecureDenseRetriever
    return SecureDenseRetriever(load_corpus_df(), cache_dir=os.path.join(BASE_DIR, 'cache'))

@st.cache_resource(show_spinner=False)
def get_reranker():
    """CrossEncoder reranker."""
    import sys
    if BASE_DIR not in sys.path:
        sys.path.insert(0, BASE_DIR)
    from src.reranker import CrossEncoderReranker
    return CrossEncoderReranker('cross-encoder/mmarco-mMiniLMv2-L12-H384-v1')

def get_hybrid():
    """Hybrid = BM25 + Dense. Tạo mới mỗi lần (nhẹ, chỉ wrap 2 retriever đã cache)."""
    import sys
    if BASE_DIR not in sys.path:
        sys.path.insert(0, BASE_DIR)
    from src.secure_retriever import SecureHybridRetriever
    return SecureHybridRetriever(get_bm25(), get_dense())

# ========================================================================
# PHẦN 3: GIAO DIỆN
# ========================================================================

# --- SIDEBAR ---
with st.sidebar:
    st.header("Cài đặt phân quyền")
    user_roles = st.multiselect("Vai trò của bạn", roles_list, default=["Guest"])

    if len(user_roles) == 0:
        accessible_chunks = 0
    else:
        accessible_chunks = max(role_counts[r] for r in user_roles)

    st.metric("Kho tài liệu được phép đọc",
              f"{accessible_chunks} / {total_chunks}",
              f"{accessible_chunks / total_chunks * 100:.1f}%")

    st.header("Cấu hình truy vấn")
    method = st.selectbox("Phương pháp", ["bm25", "dense", "hybrid", "hybrid_rerank"])
    top_k = st.slider("TOP_K", 1, 20, 5)
    candidate_k = st.slider("CANDIDATE_K", 5, 50, 20)
    rrf_k = st.slider("RRF_K", 1, 100, 60)

    st.header("Thông tin hệ thống")
    _neo4j_db = os.getenv("NEO4J_DATABASE", "neo4j")
    st.text(f"Graph DB: {_neo4j_db}")
    st.text("Embedding: paraphrase-multilingual-MiniLM-L12-v2")
    st.text("Reranker: mmarco-mMiniLMv2-L12-H384-v1")

# --- TABS ---
tab1, tab2 = st.tabs(["Tìm kiếm & Đồ thị", "Báo cáo Đánh giá"])

with tab1:
    st.title("Secure GraphRAG Search")
    query = st.text_input("Nhập câu hỏi:")
    search_btn = st.button("Tìm kiếm")

    if search_btn:
        if not user_roles:
            st.error("Vui lòng chọn ít nhất một vai trò để thực hiện tìm kiếm.")
        elif not query.strip():
            st.warning("Vui lòng nhập câu hỏi.")
        else:
            with st.spinner("Đang tìm kiếm..."):
                start_time = time.time()

                try:
                    # --- Nạp LƯỜI: chỉ nạp retriever cần cho method đang chọn ---
                    if method == "bm25":
                        retriever = get_bm25()
                        admin_res = retriever.retrieve(query, ["Admin"], top_k=top_k)
                        user_res = retriever.retrieve(query, user_roles, top_k=top_k)

                    elif method == "dense":
                        retriever = get_dense()
                        admin_res = retriever.retrieve(query, ["Admin"], top_k=top_k)
                        user_res = retriever.retrieve(query, user_roles, top_k=top_k)

                    elif method == "hybrid":
                        hybrid = get_hybrid()
                        admin_res = hybrid.retrieve(query, ["Admin"],
                                                    top_k=top_k, candidate_k=candidate_k, rrf_k=rrf_k)
                        user_res = hybrid.retrieve(query, user_roles,
                                                   top_k=top_k, candidate_k=candidate_k, rrf_k=rrf_k)

                    elif method == "hybrid_rerank":
                        hybrid = get_hybrid()
                        reranker = get_reranker()
                        admin_cands = hybrid.retrieve(query, ["Admin"],
                                                      top_k=candidate_k, candidate_k=candidate_k, rrf_k=rrf_k)
                        admin_res = reranker.rerank(query, admin_cands, top_k)
                        user_cands = hybrid.retrieve(query, user_roles,
                                                     top_k=candidate_k, candidate_k=candidate_k, rrf_k=rrf_k)
                        user_res = reranker.rerank(query, user_cands, top_k)

                    # --- Tính số chunk bị lọc ---
                    user_chunk_ids = set(r['chunk_id'] for r in user_res)
                    filtered_counts = {}
                    for ar in admin_res:
                        if ar['chunk_id'] not in user_chunk_ids:
                            meta = chunk_meta.get(ar['chunk_id'], {})
                            has_access = any(r in meta.get('roles', []) for r in user_roles)
                            if not has_access:
                                lvl = meta.get('level', 'UNKNOWN')
                                filtered_counts[lvl] = filtered_counts.get(lvl, 0) + 1

                    if filtered_counts:
                        details = ", ".join(f"{cnt} chunk {lvl}" for lvl, cnt in filtered_counts.items())
                        total_filtered = sum(filtered_counts.values())
                        st.warning(f"Đã lọc bỏ {total_filtered} kết quả do không đủ quyền truy cập ({details})")

                    st.success(f"Tìm thấy {len(user_res)} kết quả trong {time.time() - start_time:.2f}s")

                    # --- Hiển thị kết quả ---
                    for rank, r in enumerate(user_res, 1):
                        cid = r['chunk_id']
                        meta = chunk_meta.get(cid, {})

                        score = r.get('rerank_score', r.get('rrf_score', r.get('retrieval_score', 0)))
                        level = meta.get('level', 'UNKNOWN')
                        roles_display = meta.get('roles', [])

                        so_ky_hieu = str(meta.get('so_ky_hieu', ''))
                        article = str(meta.get('article', ''))

                        if article and article != 'nan' and article.strip():
                            art = article.replace('.', '').strip()
                            citation = f"[{so_ky_hieu} | {art} | {cid}]"
                        else:
                            citation = f"[{so_ky_hieu} | {cid}]"

                        text_snippet = html.escape(meta.get('text', '')[:300]) + "..."

                        with st.container(border=True):
                            st.markdown(f"**Hạng {rank}** | Điểm: `{score:.4f}` | Mức bảo mật: `{level}`")
                            st.markdown(f"*Quyền xem: {roles_display}*")
                            st.markdown(f"**Nguồn:** {citation}")
                            st.markdown(f"```text\n{text_snippet}\n```")

                    # --- Gợi ý từ Neo4j (lọc quyền ngay trong Cypher) ---
                    from neo4j import GraphDatabase

                    URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
                    USER = os.getenv("NEO4J_USER", "neo4j")
                    PASS = os.getenv("NEO4J_PASSWORD", "password")
                    DB = os.getenv("NEO4J_DATABASE", "neo4j")

                    driver = GraphDatabase.driver(URI, auth=(USER, PASS))
                    cypher = '''
                    MATCH (v:VanBan)-[:CONTAINS]->(d:DieuKhoan)
                    WHERE any(role IN d.allowed_roles WHERE role IN $user_roles)
                    AND d.id IN $chunk_ids
                    RETURN v.so_ky_hieu as VanBan, d.id as DieuKhoan, d.allowed_roles as Roles
                    '''
                    with driver.session(database=DB) as session:
                        res = session.run(cypher,
                                          user_roles=user_roles,
                                          chunk_ids=list(user_chunk_ids))
                        records = list(res)
                        if records:
                            st.markdown("### Gợi ý từ Graph")
                            df = pd.DataFrame([dict(rec) for rec in records])
                            df = df.astype(str)
                            st.dataframe(df, width='stretch')
                    driver.close()

                except ValueError as ve:
                    st.error(f"Lỗi phân quyền: {str(ve)}")
                except Exception as e:
                    st.error(f"Lỗi: {str(e)}")

with tab2:
    st.header("Báo cáo Đánh giá")
    st.write("Báo cáo đang được cập nhật...")
