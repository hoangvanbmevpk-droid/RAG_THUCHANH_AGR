import os
import json
import pandas as pd
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel

class ExtractedEntity(BaseModel):
    entity: str
    entity_type: str
    evidence: str
    confidence: str

class ExtractionResult(BaseModel):
    entities: list[ExtractedEntity]

def run_step3():
    base_dir = r"c:\RAG_THUCHANH_AGR\RAG\graph_rag_labs\ner_kb"
    input_path = os.path.join(base_dir, "cleaned_documents.csv")
    entities_out_path = os.path.join(base_dir, "extracted_entities_raw.csv")
    enriched_meta_out_path = os.path.join(base_dir, "enriched_metadata.csv")
    
    # Load .env
    load_dotenv(r"c:\RAG_THUCHANH_AGR\.env")
    api_key = os.getenv("GEMINI_API_KEY")
    
    if not api_key or api_key == "your_gemini_api_key_here":
        print("GEMINI_API_KEY is missing or not configured in .env")
        return
        
    client = genai.Client(api_key=api_key)
    
    df = pd.read_csv(input_path)
    
    entities_records = []
    enriched_rows = []
    
    success = 0
    fail = 0
    errors = []
    enriched_count = 0
    
    entity_counts = {"CoQuan": 0, "NguoiKy": 0, "DoiTuongApDung": 0, "LinhVuc": 0}
    
    samples_compare = []
    
    for idx, row in df.iterrows():
        doc_id = str(row['id'])
        content = str(row['content_clean'])
        
        orig_coquan = str(row.get('co_quan_ban_hanh', ''))
        orig_nguoiky = str(row.get('nguoi_ky', ''))
        orig_linhvuc = str(row.get('linh_vuc', ''))
        orig_doituong = str(row.get('thong_tin_ap_dung', ''))
        
        # Use first 6000 chars
        text_to_process = content[:6000]
        
        prompt = f"""
Trích xuất thông tin từ đoạn văn bản pháp luật sau.
Các loại entity cần trích xuất:
- CoQuan: Cơ quan ban hành (VD: Chính phủ, Quốc hội, Bộ Tài chính...)
- NguoiKy: Người ký ban hành (VD: Nguyễn Xuân Phúc, Vương Đình Huệ...)
- DoiTuongApDung: Đối tượng áp dụng của văn bản (thường ở Điều 2).
- LinhVuc: Lĩnh vực của văn bản (VD: Tài chính, Ngân hàng, Bảo hiểm...)

Đối với mỗi entity trích xuất được, cung cấp tên entity, loại entity (CoQuan, NguoiKy, DoiTuongApDung, LinhVuc), đoạn text làm bằng chứng (evidence) và độ tin cậy (High, Medium, Low).
CHÚ Ý QUAN TRỌNG: Nếu không có bằng chứng rõ ràng trong văn bản, TUYỆT ĐỐI KHÔNG trích xuất.

Văn bản:
{text_to_process}
"""
        try:
            response = client.models.generate_content(
                model='gemini-3.5-flash',
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=ExtractionResult,
                    temperature=0.1
                ),
            )
            
            result = json.loads(response.text)
            
            new_coquan = orig_coquan
            new_nguoiky = orig_nguoiky
            new_linhvuc = orig_linhvuc
            new_doituong = orig_doituong
            
            has_enrichment = False
            
            for ent in result.get('entities', []):
                e_val = ent.get('entity', '').strip()
                e_type = ent.get('entity_type', '')
                evidence = ent.get('evidence', '').strip()
                conf = ent.get('confidence', 'Low')
                
                if not evidence or not e_val:
                    continue
                    
                entities_records.append({
                    "id": doc_id,
                    "entity": e_val,
                    "entity_type": e_type,
                    "source": "Gemini",
                    "method": "LLM_Extraction",
                    "confidence": conf,
                    "evidence": evidence
                })
                
                if e_type in entity_counts:
                    entity_counts[e_type] += 1
                else:
                    entity_counts[e_type] = 1
                
                # Check missing and update
                def is_missing(val):
                    return pd.isna(val) or str(val).strip() in ["", "Chưa phân loại", "nan", "NULL", "None"]
                    
                if e_type == "CoQuan" and is_missing(orig_coquan):
                    new_coquan = e_val
                    enriched_count += 1
                    has_enrichment = True
                if e_type == "NguoiKy" and is_missing(orig_nguoiky):
                    new_nguoiky = e_val
                    enriched_count += 1
                    has_enrichment = True
                if e_type == "LinhVuc" and is_missing(orig_linhvuc):
                    new_linhvuc = e_val
                    enriched_count += 1
                    has_enrichment = True
                if e_type == "DoiTuongApDung" and is_missing(orig_doituong):
                    new_doituong = e_val
                    enriched_count += 1
                    has_enrichment = True
                    
            enriched_row = row.copy()
            enriched_row['co_quan_ban_hanh'] = new_coquan
            enriched_row['nguoi_ky'] = new_nguoiky
            enriched_row['linh_vuc'] = new_linhvuc
            enriched_row['thong_tin_ap_dung'] = new_doituong
            enriched_rows.append(enriched_row)
            
            if has_enrichment and len(samples_compare) < 5:
                samples_compare.append({
                    "id": doc_id,
                    "original": {"CoQuan": orig_coquan, "NguoiKy": orig_nguoiky, "LinhVuc": orig_linhvuc, "DoiTuongApDung": orig_doituong},
                    "enriched": {"CoQuan": new_coquan, "NguoiKy": new_nguoiky, "LinhVuc": new_linhvuc, "DoiTuongApDung": new_doituong}
                })
                
            success += 1
        except Exception as e:
            fail += 1
            errors.append(f"Doc {doc_id}: {str(e)}")
            enriched_rows.append(row.copy())
            
        time.sleep(2.5) # Rate limit mitigation

    # Always pad samples to 5 if possible
    if len(samples_compare) < 5 and success > 0:
        for idx in range(min(5 - len(samples_compare), len(enriched_rows))):
             samples_compare.append({"id": str(enriched_rows[idx]['id']), "info": "Mẫu ngẫu nhiên do không đủ 5 mẫu enriched"})

    df_entities = pd.DataFrame(entities_records)
    if df_entities.empty:
        df_entities = pd.DataFrame(columns=["id", "entity", "entity_type", "source", "method", "confidence", "evidence"])
    df_entities.to_csv(entities_out_path, index=False, encoding='utf-8')
    
    df_enriched = pd.DataFrame(enriched_rows)
    df_enriched.to_csv(enriched_meta_out_path, index=False, encoding='utf-8')
    
    report = {
        "success": success,
        "fail": fail,
        "entity_counts": entity_counts,
        "enriched_count": enriched_count,
        "samples": samples_compare,
        "errors": errors
    }
    
    with open(os.path.join(base_dir, "step3_report.json"), "w", encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

if __name__ == '__main__':
    run_step3()
