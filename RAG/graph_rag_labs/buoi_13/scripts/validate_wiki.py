import os
import re
import pandas as pd
import sys

# Ensure UTF-8 output
sys.stdout.reconfigure(encoding='utf-8')

base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
output_dir = os.path.join(base_dir, 'outputs')
wiki_dir = os.path.join(base_dir, 'wiki')
report_file = os.path.join(output_dir, 'wiki_validation_report.md')

# 1. Đọc dữ liệu CSV
try:
    df_entities = pd.read_csv(os.path.join(output_dir, 'entities.csv'))
    df_relations = pd.read_csv(os.path.join(output_dir, 'relations.csv'))
except Exception as e:
    print(f"Error reading CSV files: {e}")
    sys.exit(1)

# Kiểm tra duplicate IDs trong entities
duplicate_ids = df_entities[df_entities.duplicated(['id'])]['id'].tolist()
entity_ids = set(df_entities['id'].astype(str))

# Kiểm tra relation không hợp lệ
invalid_src = df_relations[~df_relations['source_id'].astype(str).isin(entity_ids)]['source_id'].tolist()
invalid_tgt = df_relations[~df_relations['target_id'].astype(str).isin(entity_ids)]['target_id'].tolist()

# 2. Đọc thư mục Wiki
md_files = []
for root, dirs, files in os.walk(wiki_dir):
    for f in files:
        if f.endswith('.md'):
            md_files.append(os.path.join(root, f))

page_names = set()
for f in md_files:
    basename = os.path.basename(f)
    if basename != 'Home.md':
        page_names.add(basename.replace('.md', ''))

wiki_links_total = 0
broken_links = []
pages_with_unknown_id = []
links_graph = {p: set() for p in page_names} # Outgoing links
incoming_links = {p: set() for p in page_names} # Incoming links

for fpath in md_files:
    basename = os.path.basename(fpath)
    if basename == 'Home.md':
        continue
        
    pname = basename.replace('.md', '')
    with open(fpath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Kiểm tra frontmatter ID
    match = re.search(r'^id:\s*(.+)$', content, re.MULTILINE)
    if match:
        page_id = match.group(1).strip()
        if page_id not in entity_ids:
            pages_with_unknown_id.append(f"{pname} (ID: {page_id})")
            
    # Trích xuất wikilinks
    # Wikilink pattern: [[Tên trang]] hoặc [[Tên trang|Alias]]
    links = re.findall(r'\[\[(.*?)\]\]', content)
    for link in links:
        wiki_links_total += 1
        target = link.split('|')[0]
        links_graph[pname].add(target)
        
        if target not in page_names:
            broken_links.append(f"{pname} -> {target}")
        else:
            incoming_links[target].add(pname)

orphan_pages = []
for p in page_names:
    if len(links_graph[p]) == 0 and len(incoming_links[p]) == 0:
        orphan_pages.append(p)

# Phân tích Logic Nghiệp vụ từ relations
ruiro_ids = df_entities[df_entities['type'] == 'RuiRo']['id'].astype(str).tolist()

ruiro_with_controls = set(df_relations[(df_relations['relationship_type'] == 'MITIGATES')]['target_id'].astype(str))
ruiro_with_events = set(df_relations[(df_relations['relationship_type'] == 'OBSERVED_AS')]['source_id'].astype(str))

ruiro_no_controls = [r for r in ruiro_ids if r not in ruiro_with_controls]
ruiro_no_events = [r for r in ruiro_ids if r not in ruiro_with_events]

# 3. Tạo Report
report = [
    "# BÁO CÁO KIỂM THỬ WIKI RISK GRAPH",
    "---",
    f"**1. Tổng số file Markdown (trừ Home.md):** {len(page_names)}",
    f"**2. Tổng số wikilinks:** {wiki_links_total}",
    "",
    "## PHÁT HIỆN LỖI",
    "",
    "### A. LỖI CHƯƠNG TRÌNH HOẶC CẤU TRÚC WIKI",
    f"- **Wikilink trỏ tới trang không tồn tại (Broken Links):** {len(broken_links)}",
]
for bl in broken_links[:10]: report.append(f"  - {bl}")
if len(broken_links) > 10: report.append("  - ...")

report.append(f"- **Trang có ID không tồn tại trong entities.csv:** {len(pages_with_unknown_id)}")
for p in pages_with_unknown_id: report.append(f"  - {p}")

report.append(f"- **Trang mồ côi (không có liên kết đến/đi):** {len(orphan_pages)}")
for p in orphan_pages[:10]: report.append(f"  - {p}")
if len(orphan_pages) > 10: report.append("  - ...")

report.extend([
    "",
    "### B. LỖI DỮ LIỆU (DATA ANOMALIES)",
    f"- **Entity bị trùng ID:** {len(duplicate_ids)}"
])
for d in duplicate_ids: report.append(f"  - {d}")

report.append(f"- **Relation chứa Source/Target không tồn tại:** {len(invalid_src) + len(invalid_tgt)}")
report.append(f"- **Rủi ro KHÔNG có Kiểm Soát nào (Cần bổ sung Controls):** {len(ruiro_no_controls)}")
for r in ruiro_no_controls: report.append(f"  - {r}")

report.append(f"- **Rủi ro KHÔNG có Sự Kiện nào (Rủi ro thuần túy lý thuyết):** {len(ruiro_no_events)}")
for r in ruiro_no_events: report.append(f"  - {r}")

report_str = "\n".join(report)

with open(report_file, 'w', encoding='utf-8') as f:
    f.write(report_str)

print(report_str)
