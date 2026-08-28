from neo4j import GraphDatabase
import sys

# Cấu hình kết nối mặc định cho Neo4j Desktop cục bộ
URI = "bolt://localhost:7687"
# Yêu cầu học sinh thay đổi mật khẩu bên dưới thành mật khẩu đã thiết lập trên Neo4j Desktop
AUTH = ("neo4j", "password_cua_ban") 

def test_connection():
    print(f"Đang thử kết nối tới Neo4j tại: {URI} ...")
    try:
        # Khởi tạo Driver kết nối
        with GraphDatabase.driver(URI, auth=AUTH) as driver:
            # Xác minh khả năng kết nối
            driver.verify_connectivity()
            print("✅ KẾT NỐI THÀNH CÔNG TỚI CƠ SỞ DỮ LIỆU NEO4J!")
            
            # Lấy thông tin về server
            server_info = driver.get_server_info()
            print(f" - Phiên bản Neo4j: {server_info.agent}")
            print(f" - Giao thức: {server_info.protocol_version}")
            
    except Exception as e:
        print("❌ KẾT NỐI THẤT BẠI!")
        print("Vui lòng kiểm tra lại:")
        print(" 1. Instance trên Neo4j Desktop đã được 'Start' chưa?")
        print(" 2. Cổng (Port) có đúng là 7687 không?")
        print(" 3. Tài khoản/Mật khẩu đã chính xác chưa?")
        print(f"\nChi tiết lỗi: {e}")

if __name__ == "__main__":
    test_connection()
