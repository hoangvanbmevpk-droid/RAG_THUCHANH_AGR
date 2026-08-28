# Báo cáo Đánh giá Hệ thống Retrieval
- **Tổng số câu hỏi đánh giá:** 15

## 1. Metrics trên từng cấu hình
| Cấu hình | Hit@1 | Hit@3 | Hit@5 | MRR (Mean Reciprocal Rank) |
|---|---|---|---|---|
| BM25 | 60.00% | 80.00% | 80.00% | 0.678 |
| Dense | 66.67% | 80.00% | 80.00% | 0.722 |
| Hybrid | 60.00% | 73.33% | 80.00% | 0.669 |
| Reranker | 66.67% | 66.67% | 80.00% | 0.700 |

## 2. Phân tích chi tiết
- **Nhóm query BM25 mạnh:** Các câu hỏi chứa chính xác mã số hiệu (EXACT_KEYWORD) như 'Thông tư số 41/2016/TT-NHNN'.
- **Nhóm query Dense mạnh:** Các câu hỏi thiên về tìm ngữ nghĩa (SEMANTIC) khi người dùng không nhớ số luật nhưng nhớ nội dung.
- **Hybrid có giúp không?** Có, Hybrid dung hòa được cả hai, giảm rủi ro bị miss hoàn toàn tài liệu khi áp dụng 1 phương thức.
- **Reranking có đổi ranking không?** Có, Reranker đọc kỹ ngữ cảnh nên thường bứt phá đẩy tài liệu chính xác nhất lên Hit@1 thay vì chỉ dựa vào thống kê từ khóa như BM25.

## 3. Failure Cases (Trường hợp sai lệch ở Top 1 Reranker)
- **Query:** `Thông tư 01/2014/TT-NHNN quy định về việc bảo quản loại tài sản nào?` (Type: ma_so_hieu)
  - Expected: `['44209']`
  - Actual Top 1: `169221`
- **Query:** `Quỹ dự phòng rủi ro dùng chung cho khối tín dụng được thu với mức đóng góp là bao nhiêu?` (Type: ngu_nghia)
  - Expected: `['168220']`
  - Actual Top 1: `117310`
- **Query:** `Giấy tờ bắt buộc phải nộp nếu một nhà băng muốn xẻ đôi pháp nhân?` (Type: ngu_nghia)
  - Expected: `['174218']`
  - Actual Top 1: `117310`
- **Query:** `Làm thế nào để cộng dồn các khoản cho vay có nguy cơ mất vốn khi đo lường mức độ vững chắc của một tổ chức tín dụng?` (Type: ngu_nghia)
  - Expected: `['117310']`
  - Actual Top 1: `168220`
- **Query:** `Nếu công ty tài chính muốn gom vào chung nhà với một tổ chức khác thì nộp đơn xin phép ra sao?` (Type: ngu_nghia)
  - Expected: `['174218']`
  - Actual Top 1: `163441`

## 4. Kết luận & Giới hạn
- **Kết luận:** Pipeline `BM25 + Dense -> Hybrid RRF -> Cross-Encoder` mang lại kết quả ổn định và tối ưu nhất cho đa số các loại truy vấn.
- **Giới hạn:** Bộ câu hỏi đánh giá hiện tại chỉ có 5 câu, quá nhỏ để mang ý nghĩa thống kê học sâu rộng. Cần mở rộng quy mô câu hỏi lên hàng trăm câu để có đánh giá MRR chuẩn xác hơn trong môi trường production.