import os

base_dir = r"C:\RAG_THUCHANH_AGR\RAG\graph_rag_labs\buoi_14"
out_dir = os.path.join(base_dir, "outputs")
out_md = os.path.join(out_dir, "retrieval_examples.md")

q1_file = os.path.join(out_dir, "q1.txt")
q2_file = os.path.join(out_dir, "q2.txt")
q3_file = os.path.join(out_dir, "q3.txt")
hq1_file = os.path.join(out_dir, "hq1.txt")
hq2_file = os.path.join(out_dir, "hq2.txt")
hq3_file = os.path.join(out_dir, "hq3.txt")
rq1_file = os.path.join(out_dir, "rq1.txt")
rq2_file = os.path.join(out_dir, "rq2.txt")
rq3_file = os.path.join(out_dir, "rq3.txt")

def read_file(path):
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8', errors='ignore') as f:
            return f.read()
    return "Not generated yet."

q1_content = read_file(q1_file)
q2_content = read_file(q2_file)
q3_content = read_file(q3_file)
hq1_content = read_file(hq1_file)
hq2_content = read_file(hq2_file)
hq3_content = read_file(hq3_file)
rq1_content = read_file(rq1_file)
rq2_content = read_file(rq2_file)
rq3_content = read_file(rq3_file)

md_content = f"""# Báo cáo So sánh Kết quả Truy xuất (BM25 vs Dense vs Hybrid vs Reranker)

## 1. Truy vấn chứa mã / số hiệu cụ thể
**Câu hỏi:** `Điều 5`

### BM25 & Dense Baseline
```text
{q1_content}
```
### Hybrid Search
```text
{hq1_content}
```
### Cross-Encoder Reranker
```text
{rq1_content}
```

## 2. Truy vấn diễn đạt bằng ngôn ngữ tự nhiên (Ngữ nghĩa)
**Câu hỏi:** `Khi nào thì ngân hàng được cấp phép hoạt động?`

### BM25 & Dense Baseline
```text
{q2_content}
```
### Hybrid Search
```text
{hq2_content}
```
### Cross-Encoder Reranker
```text
{rq2_content}
```

## 3. Truy vấn kết hợp (Mã + Ngữ nghĩa)
**Câu hỏi:** `Quy định về cấp phép theo Thông tư 01/2025`

### BM25 & Dense Baseline
```text
{q3_content}
```
### Hybrid Search
```text
{hq3_content}
```
### Cross-Encoder Reranker
```text
{rq3_content}
```
"""

with open(out_md, "w", encoding='utf-8') as f:
    f.write(md_content)
    
print("Generated retrieval_examples.md")

