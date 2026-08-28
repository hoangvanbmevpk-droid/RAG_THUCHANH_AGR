# Báo cáo Xây dựng Mini Knowledge Graph (Buổi 14)

Hệ thống đã kết nối thành công tới Neo4j và thực hiện nạp dữ liệu an toàn (Parameterized Cypher + MERGE).
Dữ liệu được cô lập hoàn toàn bằng nhãn `lab_session = 'buoi_14'`.

## 1. Thống kê Nodes
- **`(:VanBan)`**: 15 nodes
- **`(:DieuKhoan)`**: 15 nodes

## 2. Thống kê Relationships
- **`[:CONTAINS]`**: 15 edges
- **`[:THAY_THE]`**: 1 edges
- **`[:CAN_CU]`**: 4 edges
- **`[:SUA_DOI_BO_SUNG]`**: 1 edges
- **`[:HOP_NHAT]`**: 1 edges
- **`[:VAN_BAN_BO_SUNG]`**: 1 edges

## 3. Cảnh báo (Orphan Check)
- **Số lượng Node mồ côi (không có bất kỳ liên kết nào):** 0
> ✅ Dữ liệu liên kết tốt, không có Node mồ côi!