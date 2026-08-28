import streamlit as st
import os
os.environ["HF_HUB_DISABLE_PROGRESS_BARS"] = "1"
os.environ["TQDM_DISABLE"] = "1"
import sys
import pandas as pd
import json

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from scripts.internal_lookup import InternalLookupApp

base_dir = os.path.dirname(os.path.abspath(__file__))
data_path = os.path.join(base_dir, 'data', 'chunks_combined_secure.csv')
if not os.path.exists(data_path):
    data_path = os.path.join(base_dir, '..', 'buoi_16', 'data', 'processed', 'chunks_secure.csv')
log_path = os.path.join(base_dir, 'outputs', 'audit_log.jsonl')
gap_report_path = os.path.join(base_dir, 'outputs', 'compliance_gap_report.md')
gap_results_path = os.path.join(base_dir, 'outputs', 'compliance_gap_results.csv')

st.set_page_config(page_title="SECURE RAG & COMPLIANCE â€” BUá»”I 17", layout="wide")

st.markdown("### â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”")
st.markdown("### â”‚ SECURE RAG & COMPLIANCE â€” BUá»”I 17            â”‚")
st.markdown("### â”œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¤")

st.warning("Banner: Demo Ä‘Ã o táº¡o â€” káº¿t quáº£ AI cáº§n kiá»ƒm toÃ¡n viÃªn xÃ¡c minh.")

# --- SIDEBAR ---
with st.sidebar:
    st.header("Cáº¥u hÃ¬nh phiÃªn lÃ m viá»‡c")
    user_id = st.text_input("User ID demo", value="demo01")
    
    # Common roles from buoi_16: Admin, HR, Risk_Manager, Staff, Guest
    role_str = st.selectbox("User Role", ["Admin", "HR", "Risk_Manager", "Staff", "Guest", "UnknownRole"])
    user_role = [role_str]
    
    st.info("Neo4j Status: Offline (GRAPH USED: NO)")

st.markdown(f"**User:** {user_id} &nbsp;&nbsp;&nbsp;&nbsp; **Role:** {role_str}")
st.markdown("---")

# --- TABS ---
tab1, tab2, tab3 = st.tabs(["[TRA Cá»¨U]", "[GAP CHECKER]", "[AUDIT]"])

# --- TAB 1: TRA Cá»¨U QUY Äá»ŠNH ---
with tab1:
    st.subheader("Tra cá»©u quy Ä‘á»‹nh ná»™i bá»™ (Use Case 1)")
    
    # Initialize App
    @st.cache_resource
    def get_lookup_app():
        return InternalLookupApp(data_path, log_path)
    
    try:
        app = get_lookup_app()
    except Exception as e:
        st.error(f"Error initializing app: {e}")
        app = None

    question = st.text_input("Question / YÃªu cáº§u tra cá»©u:")
    top_k = st.slider("Top-K Chunks", min_value=1, max_value=10, value=3)
    
    if st.button("RUN (Tra cá»©u)"):
        if app and question:
            with st.spinner("Äang tÃ¬m kiáº¿m & sinh cÃ¢u tráº£ lá»i..."):
                res = app.lookup(question, user_role, top_k=top_k)
                
                st.markdown("#### Access Decision")
                if res['status'] == 'DENIED':
                    st.error(f"âŒ DENIED - Request ID: {res['request_id']}")
                    st.write(f"Access Scope: {res['access_scope']}")
                    st.warning("Báº¡n khÃ´ng cÃ³ quyá»n truy cáº­p thÃ´ng tin nÃ y. Snippet/Citation bá»‹ áº©n.")
                    st.write(f"**Answer:** {res['answer']}")
                elif res['status'] == 'ERROR':
                    st.error(f"âš ï¸ ERROR - Request ID: {res['request_id']}")
                    st.write(f"**Answer:** {res['answer']}")
                else:
                    st.success(f"âœ… SUCCESS - Request ID: {res['request_id']}")
                    st.write(f"Access Scope: {res['access_scope']}")
                    
                    st.markdown("#### Answer")
                    st.info(res['answer'])
                    
                    st.markdown("#### Evidence & Citations")
                    st.write(f"**Citations:** {res['citations']}")
                    st.write(f"**Document/Chunk IDs:** {res['document_id_chunk_id']}")

# --- TAB 2: COMPLIANCE GAP CHECKER ---
with tab2:
    st.subheader("AI Compliance Gap Checker (Use Case 2)")
    st.write("Kiá»ƒm tra má»©c Ä‘á»™ tuÃ¢n thá»§ cá»§a cÃ¡c quy Ä‘á»‹nh ná»™i bá»™ so vá»›i quy Ä‘á»‹nh NHNN.")
    
    if os.path.exists(gap_report_path):
        with open(gap_report_path, 'r', encoding='utf-8') as f:
            st.markdown(f.read())
            
    st.markdown("#### Báº£ng Káº¿t Quáº£ (Schema)")
    if os.path.exists(gap_results_path):
        gap_df = pd.read_csv(gap_results_path)
        st.dataframe(gap_df)
    else:
        st.info("ChÆ°a cÃ³ káº¿t quáº£ Gap Checker.")

# --- TAB 3: AUDIT ---
with tab3:
    st.subheader("Audit Trail")
    st.write(f"Hiá»ƒn thá»‹ nháº­t kÃ½ truy cáº­p liÃªn quan Ä‘áº¿n User/Role: **{role_str}**")
    
    if os.path.exists(log_path):
        logs = []
        with open(log_path, 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    try:
                        logs.append(json.loads(line))
                    except:
                        pass
                        
        if logs:
            # Filter logs matching role (or admin can see all? Let's just show all for admin, or filter by demo role as requested)
            filtered_logs = [l for l in logs if role_str in l.get('user_role', [])]
            
            if filtered_logs:
                audit_df = pd.DataFrame(filtered_logs)
                # Reorder columns to make it nice
                cols = ['timestamp_utc', 'request_id', 'user_id_demo', 'user_role', 'action', 'status', 'candidates_filtered_count']
                available_cols = [c for c in cols if c in audit_df.columns]
                st.dataframe(audit_df[available_cols + [c for c in audit_df.columns if c not in cols]])
            else:
                st.info(f"KhÃ´ng cÃ³ Audit Log nÃ o cho Role: {role_str}")
        else:
            st.info("Audit log trá»‘ng.")
    else:
        st.info("ChÆ°a cÃ³ file Audit log.")

