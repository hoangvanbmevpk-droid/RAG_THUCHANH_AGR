# Demo Internal Lookup (Use Case 1)

## Request 1
**Question:** Quy định về rủi ro tín dụng là gì?
**Role:** ['Admin']

- **Request ID:** b57c81d4-88f4-485e-8227-5092a9fb8d64
- **Status:** SUCCESS
- **Access Scope:** ['Admin']
- **Citations:** ['[41/2016/TT-NHNN | Điều 2 | 117310_93]', '[41/2016/TT-NHNN | Điều 9 | 117310_241]', '[41/2016/TT-NHNN | Điều 9 | 117310_244]']
- **Chunk IDs:** ['117310_93', '117310_241', '117310_244']
- **Answer:**
> Dựa trên các tài liệu nội bộ, tôi xin trả lời câu hỏi 'Quy định về rủi ro tín dụng là gì?'.

Các thông tin liên quan đã được tìm thấy:
- (Trích đoạn 1): 24. Rủi ro tín dụng bao gồm:...
- (Trích đoạn 2): (i) Hệ số rủi ro tín dụng áp dụng theo chỉ tiêu doanh thu, tỷ lệ đòn bẩy, vốn chủ sở hữu của doanh n...
- (Trích đoạn 3): c) Đối với khoản cấp tín dụng chuyên biệt là khoản cấp tín dụng tài trợ dự án, tài trợ máy móc thiết...

Nguồn: [41/2016/TT-NHNN | Điều 2 | 117310_93], [41/2016/TT-NHNN | Điều 9 | 117310_241], [41/2016/TT-NHNN | Điều 9 | 117310_244]

---
## Request 2
**Question:** Quy định về chính sách nghỉ phép và lương
**Role:** ['Staff']

- **Request ID:** 6a37632b-0b83-41c4-bcdf-e7c03e881541
- **Status:** SUCCESS
- **Access Scope:** ['Staff']
- **Citations:** ['[17/2023/QH15 | Điều 103 | 166269_1001]', '[46/2023/NĐ-CP | Điều 55 | 163441_700]', '[17/2023/QH15 | Điều 63 | 166269_624]']
- **Chunk IDs:** ['166269_1001', '163441_700', '166269_624']
- **Answer:**
> Dựa trên các tài liệu nội bộ, tôi xin trả lời câu hỏi 'Quy định về chính sách nghỉ phép và lương'.

Các thông tin liên quan đã được tìm thấy:
- (Trích đoạn 1): b) Ngừng hoạt động trên 12 tháng mà không thông báo cho cơ quan đăng ký kinh doanh và cơ quan thuế;...
- (Trích đoạn 2): 7. Trường hợp hồ sơ giải thể, chấm dứt hoạt động không chính xác, giả mạo, những người quy định tại ...
- (Trích đoạn 3): b) Có đơn từ chức và được chấp thuận;...

Nguồn: [17/2023/QH15 | Điều 103 | 166269_1001], [46/2023/NĐ-CP | Điều 55 | 163441_700], [17/2023/QH15 | Điều 63 | 166269_624]

---
## Request 3
**Question:** Bảo mật hệ thống máy chủ ngân hàng
**Role:** ['Guest']

- **Request ID:** 911a911f-e320-4573-9ee3-0edbe682aa93
- **Status:** SUCCESS
- **Access Scope:** ['Guest']
- **Citations:** ['[46/2010/QH12 | Điều 38 | 25692_208]', '[62/2024/TT-NHNN | Điều 15 | 174218_196]', '[46/2010/QH12 | Điều 38 | 25692_206]']
- **Chunk IDs:** ['25692_208', '174218_196', '25692_206']
- **Answer:**
> Dựa trên các tài liệu nội bộ, tôi xin trả lời câu hỏi 'Bảo mật hệ thống máy chủ ngân hàng'.

Các thông tin liên quan đã được tìm thấy:
- (Trích đoạn 1): 3. Cán bộ, công chức Ngân hàng Nhà nước phải giữ bí mật thông tin hoạt động nghiệp vụ của Ngân hàng ...
- (Trích đoạn 2): 3. Bảo mật thông tin nhằm đảm bảo hoạt động ổn định của tổ chức tín dụng trước khi Phương án chuyển ...
- (Trích đoạn 3): 1. Ngân hàng Nhà nước có trách nhiệm lập danh mục, thay đổi độ mật, giải mật bí mật nhà nước về lĩnh...

Nguồn: [46/2010/QH12 | Điều 38 | 25692_208], [62/2024/TT-NHNN | Điều 15 | 174218_196], [46/2010/QH12 | Điều 38 | 25692_206]

---
## Request 4
**Question:** Cách thức xử lý tài khoản VIP
**Role:** ['UnknownRole']

- **Request ID:** a38c06b6-9aab-4029-be5b-b0bf61cb8065
- **Status:** DENIED
- **Access Scope:** ['UnknownRole']
- **Citations:** []
- **Chunk IDs:** []
- **Answer:**
> Error during retrieval or LLM inference: Lỗi bảo mật (Fail-closed): Phát hiện vai trò không hợp lệ trong hệ thống: ['UnknownRole']. Danh sách hợp lệ: ['Admin', 'Guest', 'HR', 'Risk_Manager', 'Staff']

---

CITATION: PASS
RBAC: PASS
AUDIT: PASS
