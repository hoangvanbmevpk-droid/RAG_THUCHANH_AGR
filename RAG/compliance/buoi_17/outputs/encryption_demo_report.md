# Báo cáo Demo Encryption (Bảo vệ dữ liệu At-Rest) - Buổi 17

## 1. Mục tiêu
Minh họa cơ chế mã hóa (Encryption) dữ liệu at-rest trên ổ cứng bằng thuật toán đối xứng (sử dụng thư viện `cryptography/Fernet`).
Bản demo này áp dụng mã hóa cho file nhật ký (`audit_log.jsonl`) nhằm bảo vệ các thông tin tra cứu chống lại truy cập trái phép.

## 2. Kết quả thực thi
- **Quản lý khóa (Key Management)**: Khóa mã hóa được khởi tạo ngẫu nhiên ở runtime (không hard-code trong mã nguồn) và lưu cục bộ tại `secret.key`.
- **Bảo mật Version Control**: File `*.key` đã được cấu hình loại trừ trong `.gitignore` để ngăn ngừa rủi ro rò rỉ khóa khi push code lên Git.
- **Tính toàn vẹn dữ liệu gốc**: Dữ liệu nguồn không bị sửa đổi. Quá trình mã hóa chỉ đọc dữ liệu và lưu ra một file khác là `audit_log.encrypted`.
- **Tiến trình giải mã và đối soát**: Sau khi giải mã thành công, dữ liệu hoàn toàn trùng khớp (byte-by-byte match) với dữ liệu gốc ban đầu.

## 3. Vì sao bản demo này KHÔNG sẵn sàng cho Production?
Để thực sự an toàn và đáp ứng được các tiêu chuẩn bảo mật trong hệ thống thật (Production), chúng ta phải xây dựng kiến trúc toàn diện hơn bao gồm:
- **TLS (Transport Layer Security)**: Cần thêm mã hóa In-Transit để bảo vệ dữ liệu trên đường truyền mạng giữa client và server.
- **Key Management System (KMS)**: Thay vì lưu khóa trực tiếp dưới dạng file trên ổ đĩa, hệ thống cần tích hợp các dịch vụ quản lý khóa chuyên nghiệp (như AWS KMS, Azure Key Vault, hoặc HashiCorp Vault) với HSM (Hardware Security Module).
- **Key Rotation**: Phải thiết lập cơ chế tự động xoay vòng khóa (đổi khóa định kỳ) để giảm thiệu phạm vi ảnh hưởng nếu khóa bị lộ.
- **Backup & Disaster Recovery**: Cần một chiến lược backup cho các encryption keys thật bài bản. Nếu mất key, toàn bộ dữ liệu encrypted xem như mất trắng.
- **IAM (Identity and Access Management)**: Cần thiết lập phân quyền chi tiết (RBAC/ABAC) để kiểm soát chặt chẽ những service, user, hay roles nào mới được phép gọi hàm giải mã và tiếp cận key.

---
ENCRYPT: PASS
DECRYPT MATCH: PASS
PRODUCTION READY: NO
