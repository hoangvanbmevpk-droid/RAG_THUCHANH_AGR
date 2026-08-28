// 1. UNIQUE CONSTRAINTS
// Đảm bảo không tạo trùng Node và tối ưu tìm kiếm theo ID
CREATE CONSTRAINT unique_vanban_id IF NOT EXISTS FOR (v:VanBan) REQUIRE v.id IS UNIQUE;
CREATE CONSTRAINT unique_dieukhoan_id IF NOT EXISTS FOR (d:DieuKhoan) REQUIRE d.id IS UNIQUE;

// 2. INDEXES
// Đánh Index cho lab_session để dễ dàng filter hoặc xóa dữ liệu riêng của Buổi 14
CREATE INDEX index_vanban_lab IF NOT EXISTS FOR (v:VanBan) ON (v.lab_session);
CREATE INDEX index_dieukhoan_lab IF NOT EXISTS FOR (d:DieuKhoan) ON (d.lab_session);

// HƯỚNG DẪN DỌN DẸP AN TOÀN DỮ LIỆU BUỔI 14 (NẾU CẦN)
// Chú ý: TUYỆT ĐỐI KHÔNG CHẠY `MATCH (n) DETACH DELETE n`
// Chỉ chạy lệnh dưới đây nếu muốn xóa sạch đồ thị của riêng bài thực hành Buổi 14:
/*
MATCH (n) WHERE n.lab_session = "buoi_14"
*/
