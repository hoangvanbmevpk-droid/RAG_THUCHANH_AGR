import streamlit as st
import os

# Cấu hình giao diện trang web
st.set_page_config(page_title="RAG Pipeline", layout="wide")

st.title("RAG Pipeline - Buổi 05 & 07")

# Đã bỏ qua kiểm tra biến môi trường vì API Key lưu trực tiếp trong graph_rag.py

try:
    import graph_rag
except Exception as e:
    st.error(f"Lỗi khi tải module: {e}")
    st.stop()

# 2. Cấu hình Sidebar
st.sidebar.header("Cấu hình & Trạng thái")
top_k = st.sidebar.number_input("Top K", min_value=1, max_value=10, value=3, step=1)
# Ẩn Hops đi để giống bài 5, 7
num_hops = 1 

st.sidebar.markdown("### Thông tin Hệ thống")
st.sidebar.write("**Trạng thái:** Đã kết nối Neo4j")
st.sidebar.write("**Collection:** kb-hops")

st.divider()

# 3. Khu vực tương tác (Chat/Query)
st.header("Truy vấn (Question Answering)")
query = st.text_area("Nhập câu hỏi của bạn:", height=100)

if st.button("Gửi câu hỏi"):
    if not query.strip():
        st.warning("Vui lòng nhập câu hỏi.")
    else:
        with st.spinner("Đang truy xuất và sinh câu trả lời..."):
            try:
                # Tìm ngữ cảnh
                emb = graph_rag.embed_query(query)
                records = graph_rag.vector_search(emb, k=top_k, hops=num_hops)
                context = graph_rag.format_context(records)
                
                # Sinh câu trả lời
                answer = graph_rag.generate_answer(query, context)
                
                # Hiển thị kết quả
                st.subheader("Trả lời")
                st.success(answer)
                
                # Hiển thị Nguồn tham khảo
                st.subheader("Nguồn tham khảo")
                with st.expander("Xem chi tiết ngữ cảnh đã trích xuất"):
                    st.text(context)
            except Exception as e:
                st.error(f"Lỗi truy vấn: {e}")
