# Wiki Risk Graph Project

Dự án này là minh chứng về cách xây dựng Knowledge Graph từ dữ liệu bảng (CSV) thành hệ thống Wiki trực quan (Obsidian) và Graph Database (Neo4j).

## Yêu cầu nộp bài (Deliverables)

Dự án bao gồm các thành phần sau:
- `scripts/inspect_data.py`
- `scripts/build_entities.py`
- `scripts/build_wiki.py`
- `scripts/validate_wiki.py`
- `outputs/entities.csv`
- `outputs/relations.csv`
- `outputs/wiki_validation_report.md`
- `wiki/` (thư mục chứa Obsidian Vault)
- `cypher/schema.cypher`
- `cypher/demo_queries.cypher`
- `scripts/load_neo4j.py` (Script đẩy dữ liệu lên Neo4j)

## Thứ tự chạy các lệnh dự án

Để dự án hoạt động chính xác từ đầu đến cuối, hãy chạy các script theo đúng thứ tự sau từ thư mục gốc của project:

### 1. Phân tích Dữ liệu Gốc
Script này sẽ đọc 4 file CSV gốc, kiểm tra số dòng, cột, khóa chính, khóa ngoại.
```bash
python scripts/inspect_data.py
```

### 2. Xây dựng Dữ liệu Chuẩn hóa (Entities & Relations)
Chuyển đổi 4 file CSV thành 2 file chuẩn hóa `outputs/entities.csv` và `outputs/relations.csv`.
```bash
python scripts/build_entities.py
```

### 3. Sinh Wiki Markdown
Sinh ra cấu trúc thư mục `wiki/` cùng các file markdown chứa các liên kết Obsidian Wikilink.
```bash
python scripts/build_wiki.py
```

### 4. Kiểm thử Cấu trúc Wiki (Validation)
Kiểm tra cấu trúc wiki vừa sinh ra xem có broken links, orphan pages hoặc lỗi dữ liệu (ví dụ: Rủi ro không có kiểm soát). Báo cáo được xuất ra tại `outputs/wiki_validation_report.md`.
```bash
python scripts/validate_wiki.py
```

*(Tại bước này, bạn có thể mở thư mục `wiki/` bằng Obsidian và xem Graph View)*

### 5. Nạp dữ liệu vào Neo4j (Tùy chọn)
Đảm bảo đã cài đặt package: `pip install neo4j python-dotenv`.
Cấu hình thông tin kết nối (`NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD`, `NEO4J_DATABASE`) trong file `.env` ở thư mục gốc workspace, sau đó chạy:
```bash
python scripts/load_neo4j.py
```

## Khai thác & Mở rộng
- **Truy vấn Cypher:** Xem các câu lệnh mẫu tại `cypher/demo_queries.cypher` để phân tích liên kết.
- **Mở rộng Ontology:** Khi đã quen thuộc với MVP (KiemSoat -> RuiRo -> SuKienRuiRo), bạn có thể bổ sung master data (Quy trình, Phòng ban, Văn bản) để tiến tới Graph RAG phức tạp hơn.
