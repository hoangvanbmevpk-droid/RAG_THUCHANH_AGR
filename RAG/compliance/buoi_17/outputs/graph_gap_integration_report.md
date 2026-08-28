# Báo Cáo Đánh Giá Tích Hợp Knowledge Graph (Gap Checker)

## 1. Kết Quả Truy Vấn Trực Tiếp Từ Neo4j
Hệ thống đã kết nối thành công tới Neo4j và phát hiện các loại quan hệ (Relationship Types) thực sự tồn tại trong database như sau:

- **Các quan hệ cấu trúc (chỉ là CONTAINS/NEXT):**
  - `CONTAINS` (VanBan -> DieuKhoan): Dùng để xác định điều khoản thuộc văn bản nào.
  - `NEXT` (DieuKhoan -> DieuKhoan): Dùng để nối tiếp thứ tự các điều khoản trong cùng một văn bản.
- **Các quan hệ nối văn bản/điều khoản với nhau:**
  - `SUA_DOI_BO_SUNG`, `CAN_CU`, `VAN_BAN_BO_SUNG`, `THAY_THE`, `HOP_NHAT` (VanBan -> VanBan): Dùng để nối các văn bản pháp luật với nhau (VD: Thông tư này sửa đổi Thông tư kia).
- **Các quan hệ không liên quan hoặc vắng mặt:**
  - Không có bất kỳ quan hệ nào nối giữa **Quy định bên ngoài (External Requirement)** và **Quy định nội bộ (Internal Policy)** (VD: `TUAN_THU`, `AP_DUNG_CHO`, `IMPLEMENTS`).

## 2. Đánh Giá Khả Năng Mở Rộng bằng Graph
Nhiệm vụ của Compliance Gap Checker là tìm xem một quy định của NHNN đã được ngân hàng áp dụng thành quy định nội bộ nào chưa (Gap Matching).

Dựa vào ý cần nhớ: *KG = mở rộng theo quan hệ đã biết*.
- Các quan hệ `CONTAINS`/`NEXT` chỉ giúp gom ngữ cảnh, không giúp đối chiếu.
- Các quan hệ như `SUA_DOI_BO_SUNG` hay `CAN_CU` chỉ nối các tài liệu của cơ quan nhà nước với nhau (External -> External), hoàn toàn không mang giá trị nối External -> Internal.
- Theo quy định **"Không tự tạo edge"**, chúng ta không được phép tự bịa ra các edge đối chiếu ngữ nghĩa.

## 3. Quyết Định Tích Hợp
Việc dùng Knowledge Graph hiện tại để tìm tài liệu ứng viên (Candidate Expansion) cho Gap Checker là **vô nghĩa**, vì Graph không có các đường link (edge) chéo giữa Quy định Pháp luật và Quy định Nội bộ. Nếu cố sử dụng, Graph sẽ chỉ lấy ra thêm các Thông tư/Nghị định khác (do các edge `SUA_DOI_BO_SUNG`), làm nhiễu kết quả đối chiếu.

**Quyết định**: Giữ nguyên cơ chế **Hybrid + Rerank** để tìm nội dung liên quan dựa trên Textual/Semantic Similarity.

**GRAPH NOT USED FOR GAP MATCHING.**

---
GRAPH USED: NO
Lý do: Đã quét Neo4j và xác nhận đồ thị chỉ chứa các quan hệ cấu trúc (`CONTAINS`, `NEXT`) và quan hệ giữa pháp luật với nhau (`CAN_CU`, `THAY_THE`). Không tồn tại quan hệ đối chiếu chéo (Cross-reference edge) nào nối giữa Văn bản nhà nước và Văn bản nội bộ, do đó Graph không thể giúp mở rộng tập ứng viên cho Gap Checker.
