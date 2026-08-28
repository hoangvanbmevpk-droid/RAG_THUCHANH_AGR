# Hướng dẫn Chạy Streamlit Demo (Buổi 14)

Để khởi chạy giao diện Demo Web kiểm thử hệ thống RAG Hybrid Search, hãy làm theo các bước sau:

## 1. Cài đặt thư viện
Đảm bảo bạn đã cài đặt các thư viện cần thiết:
```bash
pip install -r requirements.txt
```

## 2. Khởi động Streamlit
Mở terminal, di chuyển vào thư mục `buoi_14` và chạy lệnh:
```bash
streamlit run app.py
```
Sau đó, Streamlit sẽ hiển thị một đường link (thường là `http://localhost:8501`). Hãy click vào link đó để mở trình duyệt.

## 3. Cách sử dụng Giao diện
- **Cột bên trái:** 
  - Chọn `Method`: Thay đổi giữa `bm25` (nhanh, bắt từ khóa), `dense` (ngữ nghĩa), `hybrid` (kết hợp RRF) và `hybrid_rerank` (qua Cross-Encoder).
  - Chọn `Top-k`: Số lượng văn bản muốn hiển thị.
- **Ô tìm kiếm chính:** Nhập câu hỏi và nhấn enter (hoặc nút Tìm kiếm).
- **Trường kết quả hiển thị:**
  - `Rank`: Thứ hạng cuối cùng.
  - `Citation` / `Text`: Trích dẫn đầy đủ và đoạn văn bản gốc.
  - `BEFORE RERANK`: So sánh sự biến động thứ hạng trước và sau khi qua Reranker (nếu chọn `hybrid_rerank`).
  - **Graph Hints (Expander):** Bấm vào để xem `document_id`, `chunk` tiếp theo và các Văn bản liên quan trực tiếp (nếu cơ sở dữ liệu Neo4j đang bật).

## 4. Dừng Streamlit
Để tắt ứng dụng, quay lại Terminal đang chạy lệnh và nhấn tổ hợp phím `Ctrl + C`.
