import os
from dotenv import load_dotenv

# Đọc cấu hình từ file .env cục bộ trong thư mục hiện tại (buoi_14/.env)
load_dotenv()

# Cấu hình kết nối Neo4j
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")

# Các vai trò hợp lệ trong hệ thống RBAC
VALID_ROLES = ["Admin", "HR", "Risk_Manager", "Staff", "Guest"]

def is_valid_role(role: str) -> bool:
    """Kiểm tra xem vai trò có hợp lệ không."""
    return role in VALID_ROLES
