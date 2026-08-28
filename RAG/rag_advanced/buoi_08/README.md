# Buổi 08: Advanced RAG - Hybrid Search & Reranking

## 1. Mục tiêu và Sự khác biệt so với Buổi 07
Buổi 07 sử dụng **Semantic Retrieval** (tìm kiếm ngữ nghĩa) để tìm các đoạn văn bản gần với câu hỏi trong không gian vector. Phương pháp này tốt khi người dùng paraphrase, nhưng dễ bỏ sót các từ khóa pháp lý chính xác (như "Điều 7", "Khoản 2").

Buổi 08 giải quyết vấn đề này bằng cách nâng cấp thành **Advanced RAG**:
- Bổ sung **BM25 (Lexical Search)** để bắt từ khóa chính xác.
- Hợp nhất hai danh sách bằng **Reciprocal Rank Fusion (RRF)**.
- Xếp hạng lại kết quả bằng **Cross-Encoder Reranker** (như `BAAI/bge-reranker-v2-m3`), mô hình này "đọc" đồng thời câu hỏi và văn bản để chấm điểm mức độ liên quan.

## 2. Kiến trúc (Architecture)
```text
Question 
  ├──> BM25 Tokenizer --------> Lexical Search (Rank)
  └──> Embedding Model -------> Semantic Search (Rank)
             │                          │
             └───> RRF (Fusion Rank) <──┘
                        │
                        v
                 Top-K Union
                        │
                        v
              Cross-Encoder Reranker
                        │
                        v
               Final Top-K Cands
                        │
                        v
                  LLM Generator
```

## 3. Cấu trúc Project
```text
rag_advanced/buoi_08/
├── advanced_rag.py   # Code core: Tokenizer, BM25, Fusion, Rerank, Gating
├── app.py            # Giao diện Streamlit đa tầng (Diagnostics)
├── evaluate.py       # Công cụ chạy Benchmark và báo cáo Metrics tự động
├── rag.py            # (Từ Buổi 07) Load data và Vector DB
├── eval/             # Chứa bộ Gold Dataset (questions.json)
├── reports/          # Nơi lưu JSON báo cáo Evaluation
├── storage/          # Chứa cache HuggingFace Reranker offline
└── tests/            # Toàn bộ Unit Test (Offline Mock 100%)
```

## 4. Cài đặt & Chạy (Setup)
1. Kích hoạt môi trường (Dùng chung `.venv` Buổi 05).
2. Tạo file `.env` theo mẫu `.env.example`. Điền `GEMINI_API_KEY`.
3. Khởi tạo dữ liệu (Chỉ cần chạy 1 lần):
```powershell
python advanced_rag.py prepare-semantic --strategy hierarchical
```

## 5. Các câu lệnh CLI
- **status:** Kiểm tra trạng thái Database và config.
- **prepare-semantic:** Nhúng vector cho corpus.
- **bm25 / semantic / hybrid / rerank:** Chạy truy vấn từng mode đơn lẻ (không sinh LLM).
- **compare:** Chạy 1 câu hỏi qua 4 mode để xuất bảng so sánh Rank Movement (Không sinh LLM).
- **query:** Chạy luồng Q&A đầy đủ (mặc định mode `hybrid_rerank`). LLM sinh câu trả lời có Trích dẫn [E1].

**Khởi động UI:**
```powershell
python -m streamlit run app.py
```

## 6. Cảnh báo Kích thước Reranker
Mô hình `BAAI/bge-reranker-v2-m3` có kích thước **>2.2 GB**. Lần đầu tiên gọi `advanced_rag.py rerank`, hệ thống sẽ tải mô hình về `storage/huggingface`. 
- Cần có Internet ổn định, 3GB trống RAM và 3GB trống ổ đĩa. 
- Hệ thống hỗ trợ device: `cuda`, `cpu`, hoặc `auto`.
- Nếu không tải được model, chế độ Gating sẽ **từ chối sinh câu trả lời** để đảm bảo không output thông tin rác.

## 7. Giải thích thuật ngữ & Điểm số
- **BM25 Score:** Điểm Lexical Okapi. Càng cao càng tốt. (Corpus nhỏ quá có thể ra số âm).
- **Cosine Distance:** Khoảng cách góc trong không gian Vector. Càng thấp càng tốt (Từ 0 đến 2).
- **RRF Score:** Điểm dung hợp tỷ lệ nghịch với Rank. Công thức: `weight / (K + Rank)`. Càng cao càng tốt.
- **Rerank Score:** Điểm phân loại Cross-Encoder đã qua hàm Sigmoid (0-1). Càng cao càng tốt. **Lưu ý: Đây không phải xác suất (probability) khẳng định 100% tài liệu đúng.**
- **Candidate K:** Số lượng chunk mỗi nhánh (Lexical/Semantic) lấy ra để hợp nhất.
- **Final K:** Số lượng chunk cuối cùng sau Rerank được đưa vào Context cho LLM.

## 8. Đánh giá tự động (Evaluation Metrics)
Chúng tôi sử dụng file `eval/questions.json` làm tập **Gold Labels**.
- **Recall@K:** Tỉ lệ bao phủ (Tỉ lệ tài liệu đúng được tìm thấy / Tổng tài liệu đúng).
- **MRR@K:** (Mean Reciprocal Rank) Khả năng đưa tài liệu đúng đầu tiên lên cao nhất.
- **nDCG@K:** Khả năng xếp hạng tối ưu theo độ liên quan (Binary relevance).
- Giới hạn: Nếu bộ Gold có cờ `needs_human_review=true`, kết quả chạy sẽ có cảnh báo và không tuyên bố hệ thống nào là "Winner" chính thức.

## 9. Troubleshooting (Sửa lỗi)
- **Thiếu tài nguyên / CPU chậm:** Đổi `RERANKER_MODEL` sang model nhỏ hơn trong `.env` (Ví dụ `cross-encoder/ms-marco-MiniLM-L-6-v2`) hoặc tắt mode `hybrid_rerank`.
- **Thiếu RAM:** Giảm `RERANK_BATCH_SIZE`.
- **Collection chưa tạo:** Chạy lệnh `advanced_rag.py prepare-semantic` để index.

## 10. Miễn trừ Trách nhiệm
Mã nguồn này được sử dụng cho mục đích **học thuật & thực hành Advanced RAG**. Các câu trả lời được LLM tạo ra **KHÔNG ĐƯỢC COI LÀ TƯ VẤN PHÁP LÝ CHÍNH THỨC**. Luôn đối chiếu với văn bản quy phạm pháp luật bản gốc.
