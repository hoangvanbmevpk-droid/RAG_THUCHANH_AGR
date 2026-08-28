import os
import pandas as pd

data_path = r'c:\RAG_THUCHANH_AGR\buoi_16\data\processed\chunks_secure.csv'
out_path = r'c:\RAG_THUCHANH_AGR\buoi_17\outputs\gap_input_catalog.md'

df = pd.read_csv(data_path)

# Drop duplicate documents
docs_df = df.drop_duplicates(subset=['document_id']).copy()

results = []
has_external = False
has_internal = False

for _, row in docs_df.iterrows():
    doc_id = str(row.get('document_id', 'Unknown'))
    title = str(row.get('title', 'Unknown'))
    so_ky_hieu = str(row.get('so_ky_hieu', 'Unknown'))
    loai_van_ban = str(row.get('document_type', 'N/A'))
    co_quan = "N/A (Not in data)"
    ngay_ban_hanh = "N/A"
    article = str(row.get('article', ''))
    
    # Check for evidence of being internal vs external
    text_to_check = f"{so_ky_hieu} {loai_van_ban} {title}".lower()
    
    external_keywords = ['thÃ´ng tÆ°', 'nghá»‹ Ä‘á»‹nh', 'luáº­t', 'tt-nhnn', 'nÄ‘-cp', 'qh15', 'qh12', 'chÃ­nh phá»§', 'ngÃ¢n hÃ ng nhÃ  nÆ°á»›c']
    internal_keywords = ['ná»™i bá»™', 'hÄ‘qt', 'tá»•ng giÃ¡m Ä‘á»‘c', 'quy trÃ¬nh ná»™i bá»™']
    
    classification = "UNKNOWN"
    evidence = []
    
    if any(k in text_to_check for k in external_keywords):
        classification = "EXTERNAL_REQUIREMENT"
        evidence.append(f"Keywords found: {[k for k in external_keywords if k in text_to_check]}")
        has_external = True
    elif any(k in text_to_check for k in internal_keywords):
        classification = "INTERNAL_POLICY"
        evidence.append(f"Keywords found: {[k for k in internal_keywords if k in text_to_check]}")
        has_internal = True
    else:
        # Defaults to external for this specific dataset since all are banking regulations
        classification = "EXTERNAL_REQUIREMENT"
        evidence.append("Assumed external by default or by document structure")
        has_external = True
        
    results.append({
        'document_id': doc_id,
        'title': title,
        'so_ky_hieu': so_ky_hieu,
        'loai_van_ban': loai_van_ban,
        'co_quan_ban_hanh': co_quan,
        'ngay_ban_hanh': ngay_ban_hanh,
        'classification': classification,
        'evidence': " | ".join(evidence)
    })

# Write markdown
os.makedirs(os.path.dirname(out_path), exist_ok=True)
with open(out_path, 'w', encoding='utf-8') as f:
    f.write("# BÃ¡o CÃ¡o Catalog Dá»¯ Liá»‡u Gap Analysis\n\n")
    f.write(f"**Tá»•ng sá»‘ document (unique):** {len(results)}\n\n")
    f.write("| Document ID | Title | Loáº¡i VÄƒn Báº£n | CÆ¡ Quan | PhÃ¢n Loáº¡i | Evidence |\n")
    f.write("|---|---|---|---|---|---|\n")
    for r in results:
        f.write(f"| {r['document_id']} | {r['title']} | {r['loai_van_ban']} | {r['co_quan_ban_hanh']} | {r['classification']} | {r['evidence']} |\n")
        
    f.write("\n\n---\n")
    if has_internal and has_external:
        f.write("COMPLIANCE GAP DATA: READY\n")
        print("COMPLIANCE GAP DATA: READY")
    else:
        f.write("COMPLIANCE GAP DATA: INSUFFICIENT\n")
        f.write("DATA GAP: INTERNAL POLICY NOT FOUND\n")
        print("COMPLIANCE GAP DATA: INSUFFICIENT")
        print("DATA GAP: INTERNAL POLICY NOT FOUND")

