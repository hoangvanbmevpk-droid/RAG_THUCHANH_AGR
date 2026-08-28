import os
import sys
import pandas as pd
import json

base_dir = r"C:\RAG_THUCHANH_AGR\RAG\graph_rag_labs"
buoi14_dir = os.path.join(base_dir, "buoi_14")
kb_hops_dir = os.path.join(base_dir, "kb+hops")

csv_files = [
    "metadata.csv",
    "content.csv",
    "relationships.csv"
]

report_lines = ["# Báo cáo Kiểm tra Dữ liệu (Inspection Report)", ""]

def inspect_csv(file_name):
    file_path = os.path.join(kb_hops_dir, file_name)
    report_lines.append(f"## File: `{file_name}`")
    
    if not os.path.exists(file_path):
        report_lines.append(f"- **Trạng thái:** Không tìm thấy file tại {file_path}")
        return
    
    try:
        df = pd.read_csv(file_path, encoding='utf-8')
        enc = 'utf-8'
    except UnicodeDecodeError:
        try:
            df = pd.read_csv(file_path, encoding='utf-8-sig')
            enc = 'utf-8-sig'
        except:
            df = pd.read_csv(file_path, encoding='latin1')
            enc = 'latin1'
            
    report_lines.append(f"- **Số dòng:** {len(df)}")
    report_lines.append(f"- **Tên cột:** {', '.join(df.columns)}")
    report_lines.append(f"- **Encoding:** {enc}")
    
    duplicate_count = df.duplicated().sum()
    report_lines.append(f"- **Số dòng trùng lặp (duplicate):** {duplicate_count}")
    
    null_counts = df.isnull().sum()
    null_info = ", ".join([f"{col}: {count}" for col, count in null_counts.items() if count > 0])
    report_lines.append(f"- **Dữ liệu Null:** {null_info if null_info else 'Không có'}")
    
    # Candidate keys
    candidate_keys = []
    for col in df.columns:
        if df[col].nunique() == len(df) and not df[col].isnull().any():
            candidate_keys.append(col)
    report_lines.append(f"- **Khóa có thể sử dụng (Candidate keys):** {', '.join(candidate_keys) if candidate_keys else 'Không có cột nào duy nhất hoàn toàn'}")
    
    # Text fields for retrieval
    text_cols = [col for col in df.columns if df[col].dtype == 'object']
    retrieval_candidates = []
    for col in text_cols:
        if df[col].str.len().mean() > 50: # Avg length > 50 chars usually means text block
            retrieval_candidates.append(col)
    
    report_lines.append(f"- **Trường text phù hợp Retrieval:** {', '.join(retrieval_candidates) if retrieval_candidates else 'Không rõ'}")
    
    # Metadata fields for citation
    metadata_candidates = [col for col in df.columns if col not in retrieval_candidates and col not in candidate_keys]
    report_lines.append(f"- **Metadata phù hợp Citation:** {', '.join(metadata_candidates) if metadata_candidates else 'Không rõ'}")
    
    report_lines.append("")

for f in csv_files:
    inspect_csv(f)

# Environment check
report_lines.append("## Môi trường & Code hiện có")

# List files in buoi_14
existing_files = []
for root, dirs, files in os.walk(buoi14_dir):
    for file in files:
        if file.endswith((".py", ".md", ".csv", ".json", ".txt", ".env")):
            existing_files.append(os.path.relpath(os.path.join(root, file), buoi14_dir))

report_lines.append(f"- **Files trong buoi_14/:** {', '.join(existing_files) if existing_files else 'Chưa có'}")

# Check risky commands in .py files
risky_patterns = ["os.remove", "shutil.rmtree", "open(..., 'w')", "DELETE", "DROP", "DETACH DELETE"]
found_risks = []
for file in existing_files:
    if file.endswith('.py'):
        with open(os.path.join(buoi14_dir, file), 'r', encoding='utf-8') as f:
            content = f.read()
            for pattern in risky_patterns:
                if pattern in content:
                    found_risks.append(f"{pattern} trong {file}")

report_lines.append(f"- **Thao tác phá dữ liệu:** {'CÓ TÌM THẤY: ' + ', '.join(found_risks) if found_risks else 'Chưa chạy thao tác phá dữ liệu.'}")

report_lines.append(f"- **Python env:** {sys.prefix}")
report_lines.append(f"- **Pandas version:** {pd.__version__}")

out_path = os.path.join(buoi14_dir, "outputs", "inspection_report.md")
with open(out_path, "w", encoding="utf-8") as f:
    f.write("\n".join(report_lines))

print("DONE")
