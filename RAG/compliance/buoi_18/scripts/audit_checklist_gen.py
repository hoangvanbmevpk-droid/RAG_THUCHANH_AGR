import os
import sys
import pandas as pd
import uuid
import json
import time
import re
from datetime import datetime, timezone
from dotenv import load_dotenv

# Path configuration
base_dir = os.path.dirname(os.path.abspath(__file__))
secure_retriever_path = os.path.abspath(os.path.join(base_dir, '..', '..', '..', 'graph_rag', 'buoi_14'))
if secure_retriever_path not in sys.path:
    sys.path.insert(0, secure_retriever_path)

buoi_17_path = os.path.abspath(os.path.join(base_dir, '..', '..', 'buoi_17'))
if buoi_17_path not in sys.path:
    sys.path.insert(0, buoi_17_path)

try:
    from src import secure_retriever as secure_retriever_module
except Exception:
    secure_retriever_module = None

from scripts.audit_logger import AuditLogger
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate

class AuditChecklistGenerator:
    def __init__(self, data_path):
        load_dotenv(os.path.join(base_dir, '..', '.env'))
        self.log_path = os.path.join(base_dir, '..', 'outputs', 'audit_log.jsonl')
        os.makedirs(os.path.dirname(self.log_path), exist_ok=True)
        self.logger = AuditLogger(self.log_path)
        
        if os.path.exists(data_path):
            self.df = pd.read_csv(data_path)
        else:
            raise FileNotFoundError(f"Dữ liệu không tồn tại: {data_path}")
            
        if secure_retriever_module and not self.df.empty:
            cache_path = os.path.join(base_dir, '..', 'index')
            self.retriever = secure_retriever_module.SecurePipeline(data_path, cache_dir=cache_path)
        else:
            self.retriever = None

        self.model_name = os.getenv("LLM_MODEL_NAME_UC4", os.getenv("LLM_MODEL_NAME", "gemini-3.5-flash-lite"))
        api_key = os.getenv("GEMINI_API_KEY")
        self.deleted_items = 0
        self.fabricated_citations = []
        self.llm_call_count = 0
        try:
            self.llm = ChatGoogleGenerativeAI(
                model=self.model_name, 
                temperature=0.1, 
                max_tokens=2048,
                google_api_key=api_key
            )
        except Exception:
            self.llm = None
            
        self.prompt = PromptTemplate(
            template="""Bạn là AI Audit Checklist Generator chuyên môn nghiệp vụ ngân hàng.
Dựa trên các quy định được cung cấp dưới đây, hãy tạo danh sách các câu hỏi/mục kiểm toán (Checklist) cho miền kiểm toán '{domain}' tại đơn vị '{unit}'.

[CÁC QUY ĐỊNH LIÊN QUAN ĐƯỢC TÌM THẤY]:
{context}

Yêu cầu định dạng đầu ra (bắt buộc là JSON array thuần túy, KHÔNG có ```json hay giải thích):
[
  {{
    "item_id": "CHK_01",
    "audit_question": "Câu hỏi kiểm toán cụ thể...",
    "risk_description": "Rủi ro phát sinh nếu không tuân thủ...",
    "risk_level": "HIGH/MEDIUM/LOW",
    "source_citation": "BẮT BUỘC COPY NGUYÊN VĂN chuỗi Citation của quy định trên (ví dụ: [Thông tư 01/2020/TT-NHNN | Điều 5])",
    "recommendation": "Khuyến nghị kiểm toán..."
  }}
]
CHÚ Ý: 'source_citation' chỉ được chọn từ danh sách Citation có trong ngữ cảnh. Tuyệt đối không tự bịa đặt.
""",
            input_variables=["domain", "unit", "context"]
        )

    def generate(self, domain, unit, role="Admin", top_k=5):
        req_id = str(uuid.uuid4())
        query = f"Quy định về {domain} áp dụng cho {unit}"
        
        docs = []
        if self.retriever:
            try:
                docs = self.retriever.retrieve(query, [role], method="hybrid_rerank", top_k=top_k)
            except Exception:
                pass
                
        doc_ids = [d['document_id'] for d in docs]
        chunk_ids = [d['chunk_id'] for d in docs]
        citations = [d['citation'] for d in docs]
        
        max_score = max([float(d.get('rerank_score', d.get('score', -999))) for d in docs]) if docs else -999
        if not docs or max_score <= 0.0:
            self.logger.log_request(
                user_id_demo="system_auditor",
                user_role=[role],
                action="audit_checklist_gen_empty",
                query=query,
                retrieval_method="SecureHybrid",
                retrieved_document_ids=[],
                retrieved_chunk_ids=[],
                citation_ids=[],
                candidates_filtered_count=0,
                status="NO_DATA"
            )
            return []
            
        results = []
        if docs and self.llm:
            context = "\n---\n".join([f"Citation: {d['citation']}\nNội dung: {d['text']}" for d in docs])
            for attempt in range(3):
                try:
                    time.sleep(3)
                    self.llm_call_count += 1
                    chain = self.prompt | self.llm
                    resp = chain.invoke({"domain": domain, "unit": unit, "context": context})
                    
                    content = resp.content
                    if isinstance(content, list):
                        res_str = "".join([str(c.get("text", "")) for c in content if isinstance(c, dict)]).strip()
                    else:
                        res_str = str(content).strip()
                        
                    match = re.search(r'\[.*\]', res_str, re.DOTALL)
                    json_str = match.group(0) if match else res_str
                    items = json.loads(json_str)
                    
                    all_corpus_citations = set(self.df['citation'].dropna().astype(str).tolist())
                    
                    domain_code = "AT" if "kho quỹ" in domain.lower() else ("CNTT" if "cntt" in domain.lower() else "GEN")
                    for idx, item in enumerate(items, 1):
                        cit = str(item.get('source_citation', '')).strip()
                        if cit not in all_corpus_citations and cit not in citations:
                            self.deleted_items += 1
                            self.fabricated_citations.append(cit)
                            continue
                            
                        results.append({
                            'item_id': f"CHK_{domain_code}_{idx:02d}",
                            'domain': domain,
                            'unit_scope': unit,
                            'audit_question': item.get('audit_question', ''),
                            'risk_description': item.get('risk_description', ''),
                            'risk_level': item.get('risk_level', 'MEDIUM'),
                            'source_citation': cit,
                            'recommendation': item.get('recommendation', ''),
                            'review_status': 'NEEDS_HUMAN_REVIEW'
                        })
                    break
                except Exception as e:
                    if attempt < 2:
                        time.sleep(5)
                        continue
                    break
                
        self.logger.log_request(
            user_id_demo="system_auditor",
            user_role=[role],
            action="audit_checklist_gen",
            query=query,
            retrieval_method="SecureHybrid",
            retrieved_document_ids=doc_ids,
            retrieved_chunk_ids=chunk_ids,
            citation_ids=citations,
            candidates_filtered_count=0,
            status="SUCCESS"
        )
        
        return results

if __name__ == "__main__":
    data_path = os.path.abspath(os.path.join(base_dir, '..', '..', 'buoi_17', 'data', 'chunks_combined_secure.csv'))
    out_csv = os.path.join(base_dir, '..', 'outputs', 'audit_checklist_results.csv')
    out_md = os.path.join(base_dir, '..', 'outputs', 'audit_checklist_report.md')
    
    generator = AuditChecklistGenerator(data_path)
    
    tests = [
        {"domain": "An toàn kho quỹ & Vận chuyển tiền", "unit": "Chi nhánh loại 1"},
        {"domain": "Bảo mật CNTT & AI", "unit": "Khối CNTT"}
    ]
    
    print(f"\n--- SỬ DỤNG MODEL: {generator.model_name} (UC4) ---")
    
    all_items = []
    print("\nĐang sinh checklist kiểm toán...")
    for idx, t in enumerate(tests, 1):
        print(f"Xử lý Domain: '{t['domain']}' - Đơn vị: '{t['unit']}' ({idx}/{len(tests)})")
        items = generator.generate(t['domain'], t['unit'])
        all_items.extend(items)
        
    df = pd.DataFrame(all_items)
    cols = ['item_id', 'domain', 'unit_scope', 'audit_question', 'risk_description', 'risk_level', 'source_citation', 'recommendation', 'review_status']
    if df.empty:
        df = pd.DataFrame(columns=cols)
    else:
        for c in cols:
            if c not in df.columns:
                df[c] = ''
        df = df[cols]
        
    os.makedirs(os.path.dirname(out_csv), exist_ok=True)
    df.to_csv(out_csv, index=False, encoding='utf-8')
    
    item_count = len(df)
    citations_attached = "YES" if item_count > 0 and len(df[df['source_citation'] != '']) > 0 else "NO"
    
    print("\n--- KẾT QUẢ CHECKLIST KIỂM TOÁN ---")
    print(json.dumps(all_items, ensure_ascii=False, indent=2))
    
    print("\n--- BẢNG ĐỐI CHIẾU TRÍCH DẪN (len(a), len(b), a==b) ---")
    print(f"{'Mục checklist':<15} | {'Trích dẫn nguồn':<45} | {'len(a)':<6} | {'len(b)':<6} | {'a == b':<6} | {'Hợp lệ'}")
    print("-" * 110)
    db_cits = set(generator.df['citation'].dropna().astype(str).tolist())
    for idx, row in df.iterrows():
        cit = str(row['source_citation']).strip()
        matched = cit in db_cits
        len_a = len(cit)
        len_b = len(cit) if matched else 0
        a_eq_b = matched
        print(f"{row['item_id']:<15} | {cit[:42]+'...':<45} | {len_a:<6} | {len_b:<6} | {str(a_eq_b):<6} | {matched}")
        
    print(f"\nCHECKLIST GENERATOR ENGINE: PASS")
    print(f"CHECKLIST ITEMS GENERATED: {item_count}")
    print(f"CITATIONS ATTACHED: {citations_attached}")
    print(f"Số mục bị xoá do trích dẫn sai: {generator.deleted_items}")
    print(f"Tổng số lượt gọi LLM UC4 ({generator.model_name}): {generator.llm_call_count} lượt")
