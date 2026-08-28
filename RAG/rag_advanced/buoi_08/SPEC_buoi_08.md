# Yêu cầu Kiến trúc - Advanced RAG (Buổi 08)

## 1. Workspace và Security
- **Workspace**: Chỉ thao tác trong thư mục `rag_advanced/buoi_08/`.
- **Security**: Tuyệt đối không commit các khóa bí mật như `.env` hoặc file dữ liệu lớn `storage/` lên hệ thống quản lý mã nguồn. `.gitignore` đã được cấu hình chặt chẽ.
- **Independence**: Không dùng chung `.env`, không đọc chéo `storage` của Buổi 07 để đảm bảo kiểm thử (test isolation).

## 2. Quan hệ với Buổi 05 và Buổi 07
- **Buổi 05**: Tái sử dụng thư mục dữ liệu JSON (`output/chunks/`) và môi trường Python (`.venv`).
- **Buổi 07**: File `rag.py` của Buổi 07 được sao chép sang làm baseline ngữ nghĩa (Semantic Baseline). Code base mới `advanced_rag.py` sẽ kế thừa hoặc đóng vai trò bọc ngoài baseline này thay vì đập bỏ và viết lại.

## 3. Data contract
- Dữ liệu sử dụng chung định dạng JSON của Buổi 05.
- Cấu trúc `chunk_id`, `strategy`, `source`, `page_start`, `page_end`, `text` bắt buộc có.

## 4. BM25 Tokenizer/Retrieval contract
- **Tokenizer**: Yêu cầu tách từ tiếng Việt chuẩn xác trước khi tính toán tần suất (Tf-Idf / BM25).
- **Retrieval**: Hàm tìm kiếm BM25 trả về danh sách các tài liệu với điểm số (score) đi kèm. Cần thiết lập giới hạn `Top-K` riêng biệt cho keyword search trước khi trộn.

## 5. Semantic Candidate contract
- **Candidate Pool**: Danh sách tài liệu lấy được từ ChromaDB (Dense Retrieval - Semantic) phải đi qua Confidence Gate ban đầu nhưng với phổ rộng hơn (ví dụ Top 20) trước khi dung hợp để không bỏ sót thông tin.

## 6. RRF Fusion contract (Reciprocal Rank Fusion)
- Thuật toán RRF dung hợp thứ hạng giữa 2 luồng Sparse Retrieval (BM25) và Dense Retrieval (Semantic).
- Cần cung cấp tham số `k` (mặc định k=60).
- Input: Hai danh sách ứng viên (candidate lists). Output: Một danh sách hợp nhất (fused list) duy nhất theo thứ tự rank tổng quát.

## 7. Cross-encoder Reranker contract
- **Reranker**: Đưa danh sách tài liệu từ RRF đi qua một mô hình Cross-encoder để đánh giá tương quan chéo (từng cặp Chunk - Query).
- Điểm số Reranker sẽ quyết định bảng xếp hạng cuối cùng (Final Rank).
- Cần tối ưu để không Rerank quá nhiều tài liệu tránh gây tốn thời gian tính toán. (Khuyên dùng Top 10 hoặc 15).

## 8. Final Evidence và Citation contract
- Bắt buộc trả về metadata đầy đủ ở dạng JSON `{"status", "answer", "evidence", "citations", "warnings"}`.
- Các Chunk lọt vào vòng Evidence cuối cùng phải được Map qua Citation đúng Format đã định nghĩa tại Buổi 07. Trích dẫn giả mạo (Fake citation) vẫn tiếp tục bị catch và warning.

## 9. Pipeline Trace contract
- Bắt buộc ghi nhận và logging lại đường đi của dữ liệu từ khi vào (User Query), qua các chốt BM25/Semantic -> RRF -> Reranker. Hệ thống cần minh bạch Chunk nào lấy từ nguồn nào lên, tại sao bị loại khỏi Top.

## 10. Evaluation Metrics contract
- Dữ liệu đánh giá: Nằm ở `eval/questions.json`.
- Các độ đo (Metrics) tối thiểu cần thực hiện:
  - **Hit Rate**: Đánh giá câu trả lời có chứa Chunk đúng (Gold Chunk) hay không.
  - **MRR (Mean Reciprocal Rank)**: Đánh giá vị trí xếp hạng của Gold Chunk nằm ở đâu.

## 11. Offline Testing contract
- Tương tự Buổi 07, cấm sử dụng API thật để chạy Unit Test.
- Mọi model BM25, Reranker hay LLM Generation đều phải có cơ chế fake deterministic inputs/outputs. Yêu cầu test chay không dùng Internet.

## 12. UI Comparison contract
- Xây dựng giao diện trên Streamlit để có thể so sánh trực tiếp kết quả (Answer, Evidence, Thời gian truy xuất) giữa luồng Standard Semantic RAG (Baseline Buổi 07) và Advanced RAG.
- Bố cục Split Column hoặc Selectbox Tab.
