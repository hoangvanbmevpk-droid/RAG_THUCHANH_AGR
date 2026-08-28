import streamlit as st
import os
os.environ["HF_HUB_DISABLE_PROGRESS_BARS"] = "1"
os.environ["TQDM_DISABLE"] = "1"
import sys
import pandas as pd
import json

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from scripts.compliance_checker import ComplianceChecker
from scripts.audit_checklist_gen import AuditChecklistGenerator

base_dir = os.path.dirname(os.path.abspath(__file__))
data_path = os.path.join(base_dir, 'data', 'chunks_combined_secure.csv')
if not os.path.exists(data_path):
    data_path = os.path.join(base_dir, '..', 'buoi_17', 'data', 'chunks_combined_secure.csv')
log_path = os.path.join(base_dir, 'outputs', 'audit_log.jsonl')

st.set_page_config(page_title="AI Kiá»ƒm ToÃ¡n & TuÃ¢n Thá»§ - BUá»”I 18", layout="wide")

st.markdown("### â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”")
st.markdown("### â”‚ AI COMPLIANCE & AUDIT CHECKLIST â€” BUá»”I 18  â”‚")
st.markdown("### â”œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¤")

st.warning("âš ï¸ Demo sáº£n pháº©m AI Kiá»ƒm toÃ¡n - Káº¿t quáº£ gá»£i Ã½ cáº§n kiá»ƒm toÃ¡n viÃªn xÃ¡c minh trÆ°á»›c khi ban hÃ nh.")

# --- INITIALIZE ENGINES ---
@st.cache_resource
def get_engines():
    checker = ComplianceChecker(data_path)
    generator = AuditChecklistGenerator(data_path)
    return checker, generator

try:
    checker, generator = get_engines()
except Exception as e:
    st.error(f"Lá»—i khá»Ÿi táº¡o Engine: {e}")
    checker, generator = None, None

# --- SIDEBAR ---
with st.sidebar:
    st.header("Cáº¥u hÃ¬nh phiÃªn lÃ m viá»‡c")
    user_id = st.text_input("User ID demo", value="auditor_01")
    role_str = st.selectbox("User Role", ["Admin", "Risk Manager", "KiemToanVien", "Staff"])
    
    st.markdown("---")
    st.subheader("Tráº¡ng thÃ¡i Dá»¯ liá»‡u")
    if os.path.exists(data_path):
        st.success("ðŸŸ¢ Dataset (Combined): Connected")
    else:
        # Check fallback
        fallback = os.path.join(base_dir, '..', 'buoi_16', 'data', 'processed', 'chunks_secure.csv')
        if os.path.exists(fallback):
            st.warning("ðŸŸ¡ Dataset: Using Fallback (buoi_16)")
        else:
            st.error("ðŸ”´ Dataset: Missing")
            
    if st.button("ðŸ—‘ï¸ Reset Session / Clean Audit Log"):
        if os.path.exists(log_path):
            os.remove(log_path)
            st.success("ÄÃ£ xÃ³a Audit Log!")
            st.rerun()

# --- TABS ---
tab1, tab2, tab3 = st.tabs(["[UC3] AI COMPLIANCE CHECKER", "[UC4] AUDIT CHECKLIST GENERATOR", "[AUDIT LOG] SYSTEM TRAIL"])

# --- TAB 1: UC3 ---
with tab1:
    st.subheader("Kiá»ƒm tra xung Ä‘á»™t quy Ä‘á»‹nh chÃ©o (Cross-Comparison)")
    
    col1, col2 = st.columns([1, 1])
    with col1:
        domain_filter = st.selectbox("Chá»n bá»™ lá»c Domain", ["Táº¥t cáº£", "Kho quá»¹", "CAR", "TÃ­n dá»¥ng"])
    with col2:
        st.write("")
        st.write("")
        btn_scan = st.button("ðŸš€ PhÃ¡t hiá»‡n xung Ä‘á»™t & MÃ¢u thuáº«n", use_container_width=True)

    if btn_scan:
        if checker:
            with st.spinner("AI Ä‘ang quÃ©t vÃ  Ä‘á»‘i chiáº¿u cÃ¡c cáº·p quy Ä‘á»‹nh..."):
                pairs = [
                    {"domain": "Kho quá»¹", "qa": "Quy Ä‘á»‹nh an toÃ n kho quá»¹ NHNN", "qb": "Quy trÃ¬nh kho quá»¹ ná»™i bá»™ Agribank"},
                    {"domain": "CAR", "qa": "Tá»· lá»‡ an toÃ n vá»‘n tá»‘i thiá»ƒu", "qb": "ChÃ­nh sÃ¡ch CAR ná»™i bá»™"},
                    {"domain": "TÃ­n dá»¥ng", "qa": "Giá»›i háº¡n cáº¥p tÃ­n dá»¥ng", "qb": "Háº¡n má»©c tÃ­n dá»¥ng ná»™i bá»™"}
                ]
                
                if domain_filter != "Táº¥t cáº£":
                    pairs = [p for p in pairs if p['domain'] == domain_filter]
                
                results = []
                for p in pairs:
                    res = checker.check_pair(p['domain'], p['qa'], p['qb'], role=role_str)
                    results.append(res)
                    
                df_res = pd.DataFrame(results).astype(str)
                
                st.markdown("### Káº¿t quáº£ PhÃ¢n tÃ­ch Xung Ä‘á»™t")
                
                for res in results:
                    # Determine severity color
                    sev_color = "gray"
                    if res['severity'] == 'HIGH': sev_color = "red"
                    elif res['severity'] == 'MEDIUM': sev_color = "orange"
                    elif res['severity'] == 'LOW': sev_color = "green"
                    
                    st.markdown(f"**Domain:** {res['domain']} | **Loáº¡i mÃ¢u thuáº«n:** {res['conflict_type']} | **Severity:** <span style='color:{sev_color}; font-weight:bold;'>{res['severity']}</span>", unsafe_allow_html=True)
                    
                    # 2-column layout for documents
                    c1, c2 = st.columns(2)
                    with c1:
                        st.info(f"**VÄƒn báº£n A:** {res['doc_a_citation'] if res['doc_a_citation'] else 'N/A'}")
                        st.write(res['doc_a_text'] if res['doc_a_text'] else "KhÃ´ng cÃ³ trÃ­ch Ä‘oáº¡n.")
                    with c2:
                        st.warning(f"**VÄƒn báº£n B:** {res['doc_b_citation'] if res['doc_b_citation'] else 'N/A'}")
                        st.write(res['doc_b_text'] if res['doc_b_text'] else "KhÃ´ng cÃ³ trÃ­ch Ä‘oáº¡n.")
                        
                    st.markdown(f"**PhÃ¢n tÃ­ch tá»« AI:** {res['description']}")
                    
                    st.checkbox(f"âœ”ï¸ Duyá»‡t káº¿t quáº£ (Status: {res['review_status']})", key=res['conflict_id'])
                    st.markdown("---")
                    
                # Download button
                csv = df_res.to_csv(index=False).encode('utf-8')
                st.download_button("â¬‡ï¸ Táº£i vá» káº¿t quáº£ (CSV)", csv, "compliance_conflicts.csv", "text/csv")

# --- TAB 2: UC4 ---
with tab2:
    st.subheader("Táº¡o Checklist Kiá»ƒm ToÃ¡n (Audit Checklist Generator)")
    
    col1, col2 = st.columns([1, 1])
    with col1:
        domain_uc4 = st.selectbox("Miền kiểm toán (Domain)", ["An toàn kho quỹ & Bảo mật", "Quản lý rủi ro", "Tín dụng", "Bảo hiểm", "Công nghệ thông tin & AI"])
    with col2:
        unit_uc4 = st.selectbox("Ä Æ¡n vá»‹ kiá»ƒm toÃ¡n (Unit)", ["Chi nhÃ¡nh loáº¡i 1", "PhÃ²ng giao dá»‹ch", "Khá»‘i CNTT", "PhÃ²ng Káº¿ toÃ¡n"])
        
    btn_gen = st.button("ðŸ“‹ Táº¡o báº£n nhÃ¡p Checklist kiá»ƒm toÃ¡n")
    
    if btn_gen:
        if generator:
            with st.spinner(f"Äang sinh checklist kiá»ƒm toÃ¡n cho '{domain_uc4}' táº¡i '{unit_uc4}'..."):
                items = generator.generate(domain_uc4, unit_uc4, role=role_str)
                
                if not items:
                    st.warning("KhÃ´ng táº¡o Ä‘Æ°á»£c má»¥c kiá»ƒm tra nÃ o (CÃ³ thá»ƒ do thiáº¿u quy Ä‘á»‹nh hoáº·c khÃ´ng cÃ³ quyá»n).")
                else:
                    df_items = pd.DataFrame(items).astype(str)
                    
                    st.markdown("### Danh má»¥c Checklist Äá» xuáº¥t")
                    
                    # Highlight colors in table based on risk
                    def highlight_risk(val):
                        if val == 'HIGH': return 'color: red; font-weight: bold;'
                        if val == 'MEDIUM': return 'color: orange; font-weight: bold;'
                        if val == 'LOW': return 'color: green; font-weight: bold;'
                        return ''
                    
                    try:
                        # Attempt to display colored table if columns match
                        display_cols = ['item_id', 'audit_question', 'risk_description', 'risk_level', 'source_citation', 'recommendation']
                        show_df = df_items[display_cols]
                        st.dataframe(show_df.style.map(highlight_risk, subset=['risk_level']), use_container_width=True)
                    except:
                        st.dataframe(df_items, use_container_width=True)
                        
                    csv2 = df_items.to_csv(index=False).encode('utf-8')
                    st.download_button("â¬‡ï¸ Táº£i xuá»‘ng Checklist (CSV)", csv2, "audit_checklist.csv", "text/csv")
                    
                    json_data = df_items.to_json(orient='records').encode('utf-8')
                    st.download_button("â¬‡ï¸ Táº£i xuá»‘ng Checklist (JSON)", json_data, "audit_checklist.json", "application/json")

# --- TAB 3: AUDIT LOG ---
with tab3:
    st.subheader("Nháº­t kÃ½ Há»‡ thá»‘ng (Audit Log & System Trail)")
    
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
            df_logs = pd.DataFrame(logs).astype(str)
            
            c1, c2 = st.columns(2)
            with c1:
                role_filter = st.multiselect("Lá»c theo Role", options=df_logs['user_role'].astype(str).unique())
            with c2:
                action_filter = st.multiselect("Lá»c theo Action", options=df_logs.get('action', pd.Series()).unique())
                
            filtered_df = df_logs.copy()
            if role_filter:
                filtered_df = filtered_df[filtered_df['user_role'].astype(str).isin(role_filter)]
            if action_filter:
                filtered_df = filtered_df[filtered_df['action'].isin(action_filter)]
                
            st.dataframe(filtered_df, use_container_width=True)
        else:
            st.info("Log hiá»‡n Ä‘ang trá»‘ng.")
    else:
        st.info("ChÆ°a cÃ³ file Audit log.")

