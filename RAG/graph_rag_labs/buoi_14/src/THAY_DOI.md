# Nhật ký Thay đổi (Changelog) - Thư viện dùng chung buoi_14

File này ghi lại các thay đổi vào mã nguồn gốc của Buổi 14 (được dùng lại ở các buổi sau). Việc ghi nhận giúp truy vết lỗi nếu các bài cũ bị ảnh hưởng.

## 2026-08-27: Cập nhật cơ chế trích xuất Citation
- **Sửa gì:** Thêm cơ chế fallback `metadata.get('citation', '')` khi trích xuất thông tin thay vì truy cập trực tiếp `metadata['citation']`.
- **Vì sao:** Tránh lỗi `KeyError` (hoặc `AttributeError`) làm sập hệ thống khi gặp các chunk bị thiếu field citation trong dataset.
- **Buổi ảnh hưởng:** Buổi 14, 15, 16, 17, 18. (Rủi ro thấp vì chỉ là cơ chế phòng vệ).

## 2026-08-27: Cấu hình Cache Directory cho HuggingFace
- **Sửa gì:** Cấu hình biến môi trường `TRANSFORMERS_CACHE` và `HF_HOME` cho `DenseRetriever` trỏ về thư mục cache cục bộ của dự án.
- **Vì sao:** Tránh lỗi HuggingFace tải lại model hoặc ghi vào thư mục mặc định của hệ thống gây lỗi Permission/Access Denied trên một số máy.
- **Buổi ảnh hưởng:** Buổi 14, 15, 16, 17, 18. (Rủi ro thấp, chỉ thay đổi đường dẫn lưu file).

## 2026-08-27: Lọc văn bản trước Reranking (Pre-filtering)
- **Sửa gì:** Thêm tham số tuỳ chọn `exclude_chunk_ids=None` vào tất cả các hàm `retrieve()` của `BM25Retriever`, `DenseRetriever`, `SecureRetriever` và `SecureHybridRetriever`.
- **Vì sao:** Cho phép truyền vào danh sách các ID cần loại bỏ (ví dụ: loại bỏ các quy định nội bộ để chúng không lọt vào danh sách top-k cần rerank). Do đây là tham số tuỳ chọn có giá trị mặc định, tương thích ngược được bảo đảm.
- **Buổi ảnh hưởng:** Buổi 14, 15, 16, 17, 18. (Rủi ro thấp, tương thích ngược hoàn toàn).
