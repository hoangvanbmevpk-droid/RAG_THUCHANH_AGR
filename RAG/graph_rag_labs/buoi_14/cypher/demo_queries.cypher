// Query A — Xem graph Buổi 14
MATCH (n {lab_session: "buoi_14"})-[r]->(m {lab_session: "buoi_14"})
RETURN n, r, m
LIMIT 100;

// Query B — Từ văn bản tới điều khoản
MATCH (v:VanBan {lab_session: "buoi_14"})-[r:CONTAINS]->(d:DieuKhoan)
RETURN v, r, d
LIMIT 50;

// Query C — Xem chuỗi điều khoản (NEXT)
MATCH path = (d1:DieuKhoan {lab_session: "buoi_14"})-[:NEXT*1..5]->(d2:DieuKhoan)
RETURN path
LIMIT 10;

// Query D — Quan hệ văn bản có trong dữ liệu (Ví dụ: THAY_THE, CAN_CU, SUA_DOI_BO_SUNG)
MATCH (v1:VanBan {lab_session: "buoi_14"})-[r]->(v2:VanBan {lab_session: "buoi_14"})
WHERE type(r) IN ["THAY_THE", "CAN_CU", "SUA_DOI_BO_SUNG", "VAN_BAN_BO_SUNG", "HOP_NHAT"]
RETURN v1, r, v2
LIMIT 50;

// Query E — Tìm node không có liên kết (Orphan Nodes) để kiểm tra chất lượng graph
MATCH (n {lab_session: "buoi_14"})
WHERE NOT (n)--()
RETURN n
LIMIT 50;
