import pandas as pd
import os
import re
import sys
import math

# Ensure UTF-8 output
sys.stdout.reconfigure(encoding='utf-8')

base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
output_dir = os.path.join(base_dir, 'outputs')
wiki_dir = os.path.join(base_dir, 'wiki')

# Create directories
for d in ['risks', 'controls', 'events']:
    os.makedirs(os.path.join(wiki_dir, d), exist_ok=True)

# 1. Read files
try:
    df_entities = pd.read_csv(os.path.join(output_dir, 'entities.csv'))
    df_relations = pd.read_csv(os.path.join(output_dir, 'relations.csv'))
except Exception as e:
    print(f"Error reading files: {e}")
    sys.exit(1)

# Helper to clean filename
def get_safe_filename(name, fallback_id):
    if pd.isna(name) or str(name).strip() == '':
        return str(fallback_id)
    # Remove invalid characters for windows filenames
    safe = re.sub(r'[<>:"/\\|?*]', '', str(name)).strip()
    return safe if safe else str(fallback_id)

# Build a dictionary to lookup entity properties by id
entities_dict = {}
for _, row in df_entities.iterrows():
    ent_id = str(row['id'])
    safe_name = get_safe_filename(row.get('name'), ent_id)
    entities_dict[ent_id] = {
        'id': ent_id,
        'type': row.get('type'),
        'name': row.get('name'),
        'safe_name': safe_name,
        'row': row
    }

def safe_val(val):
    if pd.isna(val): return ""
    return str(val).strip()

wiki_links_count = 0
pages_count = 0

def create_yaml_frontmatter(row):
    lines = ["---"]
    lines.append(f"id: {safe_val(row.get('id'))}")
    lines.append(f"type: {safe_val(row.get('type'))}")
    lines.append(f"verification_status: {safe_val(row.get('verification_status'))}")
    lines.append(f"data_origin: {safe_val(row.get('data_origin'))}")
    lines.append("---")
    return "\n".join(lines) + "\n\n"

# Prepare relationships
relations_by_source = {}
relations_by_target = {}
for _, rel in df_relations.iterrows():
    src = str(rel['source_id'])
    tgt = str(rel['target_id'])
    if src not in relations_by_source: relations_by_source[src] = []
    if tgt not in relations_by_target: relations_by_target[tgt] = []
    relations_by_source[src].append(rel)
    relations_by_target[tgt].append(rel)

def format_relation_link(rel_row, target_entity_id):
    global wiki_links_count
    if target_entity_id not in entities_dict: return ""
    target_ent = entities_dict[target_entity_id]
    wiki_links_count += 1
    link = f"[[{target_ent['safe_name']}]]"
    
    rel_type = safe_val(rel_row.get('relationship_type'))
    ev_quote = safe_val(rel_row.get('evidence_quote'))
    ver_stat = safe_val(rel_row.get('verification_status'))
    
    details = f"- Type: `{rel_type}`"
    if ev_quote: details += f", Evidence: *\"{ev_quote}\"*"
    if ver_stat: details += f", Status: `{ver_stat}`"
    
    return f"- {link} ({details})"

# Generate pages
for ent_id, ent in entities_dict.items():
    row = ent['row']
    safe_name = ent['safe_name']
    ent_type = ent['type']
    
    content = create_yaml_frontmatter(row)
    
    if ent_type == 'RuiRo':
        filepath = os.path.join(wiki_dir, 'risks', f"{safe_name}.md")
        content += f"# {safe_name}\n\n"
        
        # Display attributes
        attrs = ['name', 'description', 'category', 'cause', 'event', 'impact', 'inherent_level', 'residual_level', 'owner_unit_id']
        for attr in attrs:
            val = safe_val(row.get(attr))
            if val:
                content += f"**{attr.capitalize()}**: {val}\n\n"
        
        # Related controls (controls that MITIGATES this risk)
        content += "## Kiểm soát liên quan\n"
        has_controls = False
        if ent_id in relations_by_target:
            for rel in relations_by_target[ent_id]:
                if rel['relationship_type'] == 'MITIGATES':
                    content += format_relation_link(rel, str(rel['source_id'])) + "\n"
                    has_controls = True
        if not has_controls:
            content += "Không có kiểm soát liên quan.\n"
        content += "\n"
        
        # Related events (events that this risk is OBSERVED_AS)
        content += "## Sự kiện liên quan\n"
        has_events = False
        if ent_id in relations_by_source:
            for rel in relations_by_source[ent_id]:
                if rel['relationship_type'] == 'OBSERVED_AS':
                    content += format_relation_link(rel, str(rel['target_id'])) + "\n"
                    has_events = True
        if not has_events:
            content += "Không có sự kiện liên quan.\n"
            
    elif ent_type == 'KiemSoat':
        filepath = os.path.join(wiki_dir, 'controls', f"{safe_name}.md")
        content += f"# {safe_name}\n\n"
        
        attrs = ['name', 'description', 'control_type', 'frequency', 'effectiveness', 'owner_role_id']
        for attr in attrs:
            val = safe_val(row.get(attr))
            if val:
                content += f"**{attr.capitalize()}**: {val}\n\n"
                
        content += "## Rủi ro được giảm thiểu (MITIGATES)\n"
        has_risks = False
        if ent_id in relations_by_source:
            for rel in relations_by_source[ent_id]:
                if rel['relationship_type'] == 'MITIGATES':
                    content += format_relation_link(rel, str(rel['target_id'])) + "\n"
                    has_risks = True
        if not has_risks:
            content += "Không có rủi ro liên quan.\n"

    elif ent_type == 'SuKienRuiRo':
        filepath = os.path.join(wiki_dir, 'events', f"{safe_name}.md")
        content += f"# Event: {safe_name}\n\n"
        
        attrs = ['description', 'occurred_at', 'discovered_at', 'severity', 'loss_amount_vnd']
        for attr in attrs:
            val = safe_val(row.get(attr))
            if val:
                content += f"**{attr.capitalize()}**: {val}\n\n"
                
        content += "## Rủi ro tương ứng (OBSERVED_AS)\n"
        has_risks = False
        if ent_id in relations_by_target:
            for rel in relations_by_target[ent_id]:
                if rel['relationship_type'] == 'OBSERVED_AS':
                    content += format_relation_link(rel, str(rel['source_id'])) + "\n"
                    has_risks = True
        if not has_risks:
            content += "Không có rủi ro liên quan.\n"
            
    else:
        continue # Unknown type
        
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    pages_count += 1

# Generate Home.md
home_content = """# Trang chủ Wiki Risk Graph

Đây là thư mục gốc của cơ sở tri thức Rủi Ro.

## Danh mục

- [Danh sách Rủi ro (Risks)](risks/)
- [Danh sách Kiểm soát (Controls)](controls/)
- [Danh sách Sự kiện (Events)](events/)

## Thống kê
"""
home_content += f"- Tổng số Nodes (Entities): {len(df_entities)}\n"
home_content += f"- Tổng số Edges (Relations): {len(df_relations)}\n"
home_content += f"- Số trang Wiki đã tạo: {pages_count}\n"
home_content += f"- Số lượng wikilink nội bộ: {wiki_links_count}\n"

with open(os.path.join(wiki_dir, 'Home.md'), 'w', encoding='utf-8') as f:
    f.write(home_content)

print(f"--- KẾT QUẢ GEN WIKI ---")
print(f"Số trang Wiki đã tạo (không tính Home.md): {pages_count}")
print(f"Số lượng wikilink nội bộ: {wiki_links_count}")

# Find an example path: KiemSoat -> RuiRo -> SuKienRuiRo
print("\nVí dụ đường đi: KiemSoat -> RuiRo -> SuKienRuiRo")
path_found = False
for c_id, ent in entities_dict.items():
    if ent['type'] == 'KiemSoat' and c_id in relations_by_source:
        for c_r_rel in relations_by_source[c_id]:
            if c_r_rel['relationship_type'] == 'MITIGATES':
                r_id = str(c_r_rel['target_id'])
                if r_id in entities_dict and r_id in relations_by_source:
                    for r_e_rel in relations_by_source[r_id]:
                        if r_e_rel['relationship_type'] == 'OBSERVED_AS':
                            e_id = str(r_e_rel['target_id'])
                            c_name = entities_dict[c_id]['safe_name']
                            r_name = entities_dict[r_id]['safe_name']
                            e_name = entities_dict[e_id]['safe_name']
                            print(f"[{c_name}] --MITIGATES--> [{r_name}] --OBSERVED_AS--> [{e_name}]")
                            path_found = True
                            break
            if path_found: break
    if path_found: break

if not path_found:
    print("Không tìm thấy đường đi trọn vẹn nào.")
