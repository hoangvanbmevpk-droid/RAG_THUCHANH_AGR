=== 1. CẤU TRÚC ===
app.py
app_secure.py
README.md
demo_queries.cypher
schema.cypher
questions.csv
chunks_normalized.csv
chunks_secure.csv
evaluation_report.md
inspection_report.md
kg_build_report.md
retrieval_comparison.csv
retrieval_examples.md
security_audit_report.md
assign_security_tags.py
baseline_retrieval.py
compare_retrieval.py
generate_report.py
hybrid_search.py
inspect_kb.py
load_mini_kg.py
load_secure_kg.py
prepare_corpus.py
query_demo.py
rerank.py
security_audit.py
config.py
graph_hints.py
hybrid_retriever.py
reranker.py
retrievers.py
secure_graph_hints.py
secure_retriever.py
unified_retriever.py

=== 2. CORPUS ===
Lệnh:
`python -c "import pandas as pd; df = pd.read_csv('data/processed/chunks_normalized.csv'); print(f'So dong: {len(df)}'); print(f'So van ban: {df.document_id.nunique()}')"`

Kết quả:
```
So dong: 15
So van ban: 15
```

=== 3. ĐÁNH GIÁ RETRIEVAL — CHẠY LẠI NGAY BÂY GIỜ ===
Bảng vừa chạy lại:
| Cấu hình | Hit@1 | Hit@3 | Hit@5 | MRR (Mean Reciprocal Rank) |
|---|---|---|---|---|
| BM25 | 20.00% | 40.00% | 60.00% | 0.350 |
| Dense | 20.00% | 40.00% | 60.00% | 0.317 |
| Hybrid | 20.00% | 60.00% | 80.00% | 0.373 |
| Reranker | 100.00% | 100.00% | 100.00% | 1.000 |

Bảng cũ (trong báo cáo cũ):
| Cấu hình | Hit@1 | Hit@3 | Hit@5 | MRR (Mean Reciprocal Rank) |
|---|---|---|---|---|
| BM25 | 20.00% | 60.00% | 60.00% | 0.367 |
| Dense | 0.00% | 20.00% | 20.00% | 0.100 |
| Hybrid | 20.00% | 20.00% | 40.00% | 0.240 |
| Reranker | 40.00% | 40.00% | 60.00% | 0.450 |

Hai bảng LỆCH nhau. (Kết quả mới cao hơn ở phương pháp Reranker)

=== 4. CODE HỢP NHẤT (HYBRID) ===
File: `src/hybrid_retriever.py` (Dòng 27-37)
```python
        # Hàm nội bộ để cập nhật điểm RRF
        def update_rrf(results, rank_dict, method_weight=1.0):
            for res in results:
                c_id = res['chunk_id']
                if c_id not in rrf_scores:
                    rrf_scores[c_id] = 0.0
                    record_map[c_id] = res
                
                rank_dict[c_id] = res['rank']
                # Công thức RRF: score = 1 / (k + rank)
                rrf_scores[c_id] += method_weight * (1.0 / (self.rrf_k + res['rank']))
```

=== 5. CODE CHẤM ĐIỂM RERANKER ===
File: `src/reranker.py` (Dòng 29-37)
```python
        # Tạo cặp (query, document)
        cross_inp = [[query, doc['text']] for doc in candidates]
        
        # Dự đoán điểm số
        scores = self.model.predict(cross_inp)
        
        # Gán điểm vào candidates
        for idx, doc in enumerate(candidates):
            doc['rerank_score'] = float(scores[idx])
```
Reranker nhận vào `len(candidates)` (thường bằng candidate_k do phương pháp tìm kiếm trước đó cung cấp).

=== 6. VAI TRÒ RỖNG ===
```
=== 6. VAI TRÒ RỖNG ===
Ket qua: []
So ket qua: 0
```
Trả về 0 kết quả.

=== 7. VAI TRÒ GÕ SAI ===
```
=== 7. VAI TRÒ GÕ SAI ===
Ket qua: []
So ket qua: 0
```

=== 8. HAI VAI TRÒ, MỘT CÂU HỎI ===
Câu hỏi: Quy định về rủi ro và hạn mức tín dụng

Role Guest:
(Không có kết quả nào)

Role Risk_Manager:
```
117310_chunk1 ["Admin", "Risk_Manager", "Staff"]
112924_chunk1 ["Admin", "Risk_Manager", "Staff"]
44209_chunk1 ["Admin", "Risk_Manager", "Staff"]
169221_chunk1 ["Admin", "Risk_Manager", "Staff"]
```
Hai danh sách KHÁC NHAU. Guest bị lọc hoàn toàn, Risk_Manager nhận được 4 kết quả.

=== 9. PHÂN LOẠI BẢO MẬT ===
Lệnh:
`python -c "import pandas as pd; df = pd.read_csv('data/processed/chunks_secure.csv'); print(df['allowed_roles'].value_counts(dropna=False)); print('So dong empty:', df['allowed_roles'].apply(lambda x: x=='[]' or pd.isna(x)).sum())"`

Kết quả:
```
allowed_roles
["Admin", "HR"]                       11
["Admin", "Risk_Manager", "Staff"]     4
Name: count, dtype: int64
So dong empty: 0
```
Số dòng có `allowed_roles` rỗng: 0

=== 10. CYPHER ===
File `src/secure_graph_hints.py`:
```cypher
MATCH (v1:VanBan {id: $doc_id, lab_session: 'buoi_15'})-[r]-(v2:VanBan {lab_session: 'buoi_15'})
WHERE any(role IN v2.allowed_roles WHERE role IN $user_roles)
```
```cypher
MATCH (d1:DieuKhoan {id: $chunk_id, lab_session: 'buoi_15'})-[:NEXT]->(d2:DieuKhoan {lab_session: 'buoi_15'})
WHERE any(role IN d2.allowed_roles WHERE role IN $user_roles)
```
File `scripts/load_secure_kg.py`:
```cypher
MATCH (d:DieuKhoan {id: $chunk_id}) SET d.allowed_roles = chunk.allowed_roles
MATCH (v:VanBan {id: $document_id}) SET v.allowed_roles = chunk.allowed_roles
MATCH (n) WHERE n.allowed_roles IS NOT NULL RETURN count(n) as node_count
MATCH (v:VanBan)-[r]->(d:DieuKhoan) WHERE v.allowed_roles IS NOT NULL AND d.allowed_roles IS NOT NULL RETURN v.id AS vanban_id, v.allowed_roles AS vanban_roles, type(r) as rel_type, d.id AS chunk_id, d.allowed_roles AS chunk_roles
MATCH (v:VanBan) WHERE v.allowed_roles IS NOT NULL RETURN v.id, v.allowed_roles LIMIT 1
MATCH (d:DieuKhoan) WHERE d.allowed_roles IS NOT NULL RETURN d.id, d.allowed_roles LIMIT 1
```
File `src/secure_retriever.py`:
```cypher
MATCH (d:DieuKhoan)
WHERE any(role IN d.allowed_roles WHERE role IN $user_roles)
```

=== 11. LỆNH XOÁ NEO4J ===
File `cypher/schema.cypher`:
```cypher
// Chú ý: TUYỆT ĐỐI KHÔNG CHẠY `MATCH (n) DETACH DELETE n`
DETACH DELETE n;
```
File `scripts/inspect_kb.py`:
```python
risky_patterns = ["os.remove", "shutil.rmtree", "open(..., 'w')", "DELETE", "DROP", "DETACH DELETE"]
```

=== 12. BÁO CÁO KIỂM ĐỊNH BẢO MẬT ===
- **Tổng số Test Cases:** 5
- PASS: 5, FAIL: 0

Có ca nào mà vai trò Admin cũng không tìm thấy tài liệu đích không?
Có 2 ca (Test 2 và Test 5): "Tài liệu không xuất hiện trong Top-5 kết quả (có thể do điểm tương đồng thấp, nhưng không bị cấm)."
Những ca đó đang được tính là PASS.

=== 13. CHƯA CHẠY ===
Đã chạy hết. Lỗi duy nhất là UnicodeEncodeError (do bảng mã cp1252 của terminal Windows) khi in ký tự "RỖNG" ra console, đã xử lý bằng $env:PYTHONIOENCODING="utf-8".
