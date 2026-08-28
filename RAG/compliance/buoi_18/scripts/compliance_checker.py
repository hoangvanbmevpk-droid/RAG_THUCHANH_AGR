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

class ComplianceChecker:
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

        self.model_name = os.getenv("LLM_MODEL_NAME_UC3", os.getenv("LLM_MODEL_NAME", "gemini-3.6-flash"))
        api_key = os.getenv("GEMINI_API_KEY")
        self.llm_call_count = 0
        try:
            self.llm = ChatGoogleGenerativeAI(
                model=self.model_name, 
                max_tokens=4096,
                google_api_key=api_key
            )
        except Exception:
            self.llm = None
            
        self.batch_prompt = PromptTemplate(
            template="""Bạn là AI Compliance Officer chuyên trách đối chiếu tuân thủ quy định nội bộ ngân hàng với các văn bản quy phạm pháp luật (NHNN, Chính phủ).
Dưới đây là {num_pairs} cặp quy định nội bộ cần kiểm tra. Đối với mỗi quy định nội bộ, bạn được cung cấp các điều khoản văn bản pháp lý ứng viên (Candidate Laws) do hệ thống truy hồi tìm thấy.

[DANH SÁCH CÁC CẶP ĐỐI CHIẾU]:
{pairs_context}

NGUYÊN TẮC ĐỐI CHIẾU NGHIÊM NGẶT:
1. Kết luận 'TUAN_THU':
   - Điều khoản pháp lý điều chỉnh trực tiếp về cùng đối tượng, chỉ tiêu, hành vi.
   - Nếu quy định nội bộ tuân thủ hoặc đặt tiêu chuẩn nghiêm ngặt hơn/cao hơn mức tối thiểu luật định (ví dụ: Thông tư 41 quy định CAR tối thiểu >= 8%, nội bộ quy định duy trì tối thiểu >= 8.5%; Thông tư 01 quy định trách nhiệm bảo đảm an toàn bí mật chìa khóa, nội bộ nghiêm cấm mang chìa khóa kho tiền ra khỏi trụ sở) -> BẮT BUỘC kết luận 'TUAN_THU' và COPY NGUYÊN VĂN Citation của điều khoản pháp lý tương ứng.
2. Kết luận 'CHUA_DU_BANG_CHUNG' (Tránh Dương Tính Giả):
   - Nếu điều khoản pháp lý chỉ nói về quy trình chung, cơ cấu tổ chức, khái niệm liên quan mà không quy định trực tiếp về chỉ tiêu/hạn mức cụ thể (ví dụ: Điều 17 TT 41 về tính vốn rủi ro thị trường nhưng quy định nội bộ quy định trần trạng thái ngoại tệ +/- 15% vốn tự có) -> BẮT BUỘC kết luận 'CHUA_DU_BANG_CHUNG' và selected_legal_citation để trống "".
   - Nếu không có điều khoản pháp lý điều chỉnh trực tiếp nội dung -> kết luận 'CHUA_DU_BANG_CHUNG' và selected_legal_citation để trống "".
3. Phân loại (classification):
   - 'TUAN_THU': Có điều khoản pháp lý điều chỉnh trực tiếp và quy định nội bộ đáp ứng đúng/nghiêm ngặt hơn.
   - 'XUNG_DOT': Quy định nội bộ có điều khoản mâu thuẫn hoặc vi phạm quy định pháp lý.
   - 'CO_KHOANG_TRONG': Văn bản pháp lý có yêu cầu bắt buộc nhưng quy định nội bộ thiếu.
   - 'CHUA_DU_BANG_CHUNG': Các ứng viên chưa đủ căn cứ điều chỉnh trực tiếp nội dung.
4. Mức độ nghiêm trọng (severity):
   - Với 'TUAN_THU', 'CHUA_DU_BANG_CHUNG', 'KHONG_CO_VAN_BAN_DOI_CHIEU': Luôn ghi 'NONE'.
   - Với 'XUNG_DOT': 'HIGH' hoặc 'MEDIUM'.

Yêu cầu định dạng đầu ra (BẮT BUỘC là JSON array thuần túy, KHÔNG có ```json hay giải thích ngoài):
[
  {{
    "pair_index": 1,
    "internal_policy_skh": "100/QĐ-NHNO-AT",
    "selected_legal_citation": "COPY NGUYÊN VĂN chuỗi Citation của điều khoản pháp lý được chọn (nếu là CHUA_DU_BANG_CHUNG thì để trống '')",
    "conflict_type": "Tuân thủ / Xung đột / Khoảng trống / Chưa đủ bằng chứng",
    "classification": "TUAN_THU / XUNG_DOT / CO_KHOANG_TRONG / CHUA_DU_BANG_CHUNG",
    "severity": "NONE",
    "description": "Nêu rõ điều khoản được chọn, trích dẫn câu chữ làm căn cứ, phân tích so sánh và giải thích lý do kết luận."
  }}
]
""",
            input_variables=["num_pairs", "pairs_context"]
        )

    def extract_search_query(self, text):
        clean = re.sub(r'^(Văn bản:|Quy định|Điều \d+\.?).*?\n', '', text, flags=re.DOTALL)
        lines = [l.strip() for l in clean.split('\n') if l.strip() and not l.startswith('Số:') and not l.startswith('Căn cứ')]
        full_text = " ".join(lines)
        sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', full_text) if s.strip()]
        
        for s in sentences:
            if any(k in s.lower() for k in ['chìa khóa', 'nghiêm cấm', 'cấm']):
                return f"{s} Quản lý sử dụng chìa khóa kho tiền"[:300]
            if any(k in s.lower() for k in ['tỷ lệ an toàn vốn', 'car']):
                return f"{s}"[:300]
                
        return " ".join(sentences[:2])[:350] if sentences else full_text[:350]

    def check_compliance_batch(self, internal_policies_list, role="Admin"):
        req_id = str(uuid.uuid4())
        internal_ids = [row['chunk_id'] for _, row in self.df.iterrows() if any(k in str(row.get('loai_van_ban', '')).lower() for k in ['nội bộ', 'quy định', 'quy chế'])]

        # Step 1: Retrieve Top-5 candidates for each internal policy
        pairs_data = []
        for p in internal_policies_list:
            skh = str(p.get('so_ky_hieu', ''))
            domain = p.get('domain', 'Chung')
            suffix = p.get('suffix', '')
            
            raw_text = str(p.get('text', ''))
            query = self.extract_search_query(raw_text)
            
            doc_a_citation = p.get('citation', '')
            if not doc_a_citation or pd.isna(doc_a_citation):
                doc_a_citation = f"[{skh} | {p.get('article', '')}]"

            candidates = []
            if self.retriever:
                try:
                    candidates = self.retriever.retrieve(query, [role], method="hybrid_rerank", top_k=5, exclude_chunk_ids=internal_ids)
                except Exception:
                    pass

            max_score = -999.0
            if candidates:
                max_score = max([float(c.get('rerank_score', c.get('score', -999))) for c in candidates])

            # Check if corpus has no relevant laws (max rerank score <= 0.0)
            if not candidates or max_score <= 0.0:
                item = {
                    'conflict_id': str(uuid.uuid4()),
                    'domain': domain,
                    'internal_policy_skh': skh,
                    'internal_policy_suffix': suffix,
                    'doc_a_id': p.get('document_id', ''),
                    'doc_a_citation': doc_a_citation,
                    'doc_a_text': raw_text,
                    'candidates': candidates,
                    'doc_b_id': '',
                    'doc_b_citation': '',
                    'doc_b_text': '',
                    'conflict_type': 'Không có văn bản đối chiếu',
                    'severity': 'NONE',
                    'description': 'Không có văn bản quy phạm pháp luật liên quan trong cơ sở dữ liệu để đối chiếu (điểm rerank <= 0).',
                    'classification': 'KHONG_CO_VAN_BAN_DOI_CHIEU',
                    'review_status': 'NEEDS_HUMAN_REVIEW',
                    'timestamp': datetime.now(timezone.utc).isoformat(),
                    'request_id': req_id,
                    'needs_llm': False
                }
            else:
                item = {
                    'conflict_id': str(uuid.uuid4()),
                    'domain': domain,
                    'internal_policy_skh': skh,
                    'internal_policy_suffix': suffix,
                    'doc_a_id': p.get('document_id', ''),
                    'doc_a_citation': doc_a_citation,
                    'doc_a_text': raw_text,
                    'candidates': candidates,
                    'doc_b_id': candidates[0]['document_id'] if candidates else '',
                    'doc_b_citation': candidates[0]['citation'] if candidates else '',
                    'doc_b_text': candidates[0]['text'] if candidates else '',
                    'conflict_type': 'Chưa đủ bằng chứng',
                    'severity': 'NONE',
                    'description': 'Đang chờ đối chiếu LLM',
                    'classification': 'CHUA_DU_BANG_CHUNG',
                    'review_status': 'NEEDS_HUMAN_REVIEW',
                    'timestamp': datetime.now(timezone.utc).isoformat(),
                    'request_id': req_id,
                    'needs_llm': True
                }
            pairs_data.append(item)

            # Dump candidate details as requested
            print(f"\n=== {skh} | {domain} ===")
            print(f"TRUY VAN: {query!r}")
            print(f"SO UNG VIEN TRA VE: {len(candidates)}")
            for i, c in enumerate(candidates[:5], 1):
                print(f"  [{i}] {c.get('citation','(khong co citation)')}")
                print(f"      score={c.get('rerank_score', c.get('score'))} | {str(c.get('text',''))[:100]}")
            if not candidates:
                print("  !! TRUY HOI TRA VE RONG - loi o khau truy hoi, khong phai o LLM")
            elif max_score <= 0.0:
                print("  -> Điểm rerank cao nhất <= 0: Gán nhãn KHONG_CO_VAN_BAN_DOI_CHIEU (Skip LLM call)")

        # Step 2: Call LLM only for items that have positive candidate score
        items_for_llm = [item for item in pairs_data if item.get('needs_llm', True)]
        
        if self.llm and items_for_llm:
            pairs_context_lines = []
            for idx, item in enumerate(items_for_llm, 1):
                candidates_text = ""
                for c_idx, c in enumerate(item['candidates'], 1):
                    candidates_text += f"   - Ứng viên {c_idx}: Citation: {c['citation']}\n     Nội dung: {c['text'][:300]}\n"

                pairs_context_lines.append(
                    f"--- CẶP #{idx} (Quy định: {item['internal_policy_skh']} | Lĩnh vực: {item['domain']}) ---\n"
                    f"[Nội dung quy định nội bộ]: {item['doc_a_text'][:400]}\n"
                    f"[Các Điều khoản pháp lý ứng viên tìm thấy]:\n{candidates_text}"
                )
            
            pairs_context = "\n".join(pairs_context_lines)
            
            for attempt in range(3):
                try:
                    time.sleep(3)
                    self.llm_call_count += 1
                    chain = self.batch_prompt | self.llm
                    resp = chain.invoke({"num_pairs": len(items_for_llm), "pairs_context": pairs_context})
                    
                    content = resp.content
                    if isinstance(content, list):
                        res_str = "".join([str(c.get("text", "")) for c in content if isinstance(c, dict)]).strip()
                    else:
                        res_str = str(content).strip()
                        
                    match = re.search(r'\[.*\]', res_str, re.DOTALL)
                    json_str = match.group(0) if match else res_str
                    results_json = json.loads(json_str)
                    
                    for r_json in results_json:
                        p_idx = r_json.get('pair_index', 1) - 1
                        if 0 <= p_idx < len(items_for_llm):
                            target_item = items_for_llm[p_idx]
                            cls = r_json.get('classification', 'CHUA_DU_BANG_CHUNG').strip()
                            target_item['classification'] = cls
                            target_item['conflict_type'] = r_json.get('conflict_type', 'Chưa đủ bằng chứng')
                            target_item['severity'] = 'NONE' if cls in ['TUAN_THU', 'CHUA_DU_BANG_CHUNG', 'KHONG_CO_VAN_BAN_DOI_CHIEU'] else r_json.get('severity', 'NONE')
                            target_item['description'] = r_json.get('description', '')
                            
                            sel_cit = r_json.get('selected_legal_citation', '').strip()
                            if sel_cit and cls != 'CHUA_DU_BANG_CHUNG':
                                target_item['doc_b_citation'] = sel_cit
                                for c in target_item['candidates']:
                                    if c['citation'] == sel_cit:
                                        target_item['doc_b_id'] = c.get('document_id', '')
                                        target_item['doc_b_text'] = c.get('text', '')
                                        break
                            else:
                                target_item['doc_b_citation'] = ''
                                target_item['doc_b_id'] = ''
                                target_item['doc_b_text'] = ''
                    break
                except Exception as e:
                    if attempt == 2:
                        for target_item in items_for_llm:
                            target_item['classification'] = 'LOI_HE_THONG'
                            target_item['description'] = f"LLM Error: {str(e)}"
                    time.sleep(5)
                    continue

        for p_item in pairs_data:
            print(f"\nLLM CHON ({p_item['internal_policy_skh']}): {p_item.get('doc_b_citation') if p_item.get('doc_b_citation') else '(khong chon cai nao)'}")
            print(f"LY DO: {p_item.get('description', '')}")

        return pairs_data

    def check_pair(self, domain, policy_a_text, policy_b_text, role="Admin"):
        policy_item = [{
            'so_ky_hieu': 'TEST_PAIR',
            'domain': domain,
            'text': f"{policy_a_text}\n{policy_b_text}"
        }]
        res = self.check_compliance_batch(policy_item, role=role)
        return res[0] if res else {}

if __name__ == "__main__":
    data_path = os.path.abspath(os.path.join(base_dir, '..', '..', 'buoi_17', 'data', 'chunks_combined_secure.csv'))
    out_csv = os.path.join(base_dir, '..', 'outputs', 'compliance_conflicts.csv')
    out_md = os.path.join(base_dir, '..', 'outputs', 'compliance_report.md')
    
    checker = ComplianceChecker(data_path)
    
    suffix_map = {
        'AT': 'An toàn kho quỹ & Bảo mật',
        'BH': 'Bảo hiểm',
        'QLRR': 'Quản lý rủi ro',
        'TD': 'Tín dụng',
        'XLN': 'Xử lý nợ',
        'TTNH': 'Thanh toán ngân hàng',
        'MANGLUOI': 'Quản lý mạng lưới',
        'CNTT': 'Công nghệ thông tin & AI',
        'TC': 'Tài chính kế toán',
        'NS': 'Nhân sự'
    }
    
    internal_docs_df = checker.df[checker.df['loai_van_ban'].astype(str).str.contains('nội bộ|Quy định|Quy chế', case=False, na=False)]
    
    unique_skh = internal_docs_df['so_ky_hieu'].dropna().unique()
    print(f"Tìm thấy {len(unique_skh)} quy định nội bộ độc lập.")
    print(f"\n--- SỬ DỤNG MODEL: {checker.model_name} (UC3) ---")
    
    # Print domain classification table
    print("\n--- BẢNG PHÂN LOẠI LĨNH VỰC ---")
    print(f"{'Mã quy định':<20} | {'Hậu tố':<10} | {'Lĩnh vực'}")
    print("-" * 60)
    
    policies_to_check = []
    for skh in sorted(unique_skh):
        suffix = skh.split('-')[-1].strip() if '-' in skh else 'CHUNG'
        domain = suffix_map.get(suffix, 'Nghiệp vụ chung')
        print(f"{skh:<20} | {suffix:<10} | {domain}")
        
        doc_rows = internal_docs_df[internal_docs_df['so_ky_hieu'] == skh]
        first_row = doc_rows.iloc[0]
        
        policies_to_check.append({
            'so_ky_hieu': skh,
            'suffix': suffix,
            'domain': domain,
            'document_id': first_row.get('document_id', ''),
            'citation': first_row.get('citation', ''),
            'text': first_row.get('text', ''),
            'article': first_row.get('article', '')
        })

    # Execute in Batches: Batch 1 (4), Batch 2 (3), Batch 3 (3)
    batch_sizes = [4, 3, 3]
    all_results = []
    
    start_idx = 0
    for b_idx, size in enumerate(batch_sizes, 1):
        batch = policies_to_check[start_idx : start_idx + size]
        start_idx += size
        print(f"\nĐang xử lý Batch {b_idx}/{len(batch_sizes)} ({len(batch)} quy định)...")
        results = checker.check_compliance_batch(batch)
        all_results.extend(results)
        time.sleep(2)
        
    df_out = pd.DataFrame(all_results)
    cols = ['conflict_id', 'domain', 'internal_policy_skh', 'internal_policy_suffix', 'doc_a_citation', 'doc_b_citation', 'classification', 'conflict_type', 'severity', 'description', 'review_status']
    for c in cols:
        if c not in df_out.columns:
            df_out[c] = ''
    df_out = df_out[cols]
    
    os.makedirs(os.path.dirname(out_csv), exist_ok=True)
    df_out.to_csv(out_csv, index=False, encoding='utf-8')
    
    print("\n--- KẾT QUẢ ĐỐI CHIẾU (10 DÒNG) ---")
    print(f"{'Quy định':<18} | {'Lĩnh vực':<18} | {'Văn bản pháp lý (Citation)':<35} | {'Kết luận':<18} | {'Mức độ'}")
    print("-" * 105)
    for _, row in df_out.iterrows():
        b_cit = str(row['doc_b_citation'])
        b_cit_disp = (b_cit[:32] + "...") if len(b_cit) > 35 else b_cit
        print(f"{row['internal_policy_skh']:<18} | {row['domain']:<18} | {b_cit_disp:<35} | {row['classification']:<18} | {row['severity']}")
        
    print("\n--- PHÂN BỐ KẾT QUẢ ---")
    print(df_out['classification'].value_counts().to_string())
    
    print("\n--- SAMPLE RAW PAIR (NGUYÊN VĂN) ---")
    sample = all_results[0]
    print(f"QUY ĐỊNH NỘI BỘ: {sample['internal_policy_skh']} ({sample['doc_a_citation']})")
    print(f"{sample['doc_a_text'][:300]}...\n")
    print(f"VĂN BẢN PHÁP LÝ: {sample['doc_b_citation']}")
    print(f"{sample['doc_b_text'][:300]}...\n")
    print(f"AI CONCLUSION: {sample['classification']} | SEVERITY: {sample['severity']}")
    print(f"DESCRIPTION: {sample['description']}")
    print(f"REVIEW STATUS: {sample['review_status']}")
    
    print("\n--- KIỂM TRA NHNO TRONG VĂN BẢN NGUỒN (CODE CHECK) ---")
    external_cits = df_out['doc_b_citation'].dropna().tolist()
    nhno_in_source = any('NHNO' in str(c) for c in external_cits if c)
    if not nhno_in_source:
        print("XÁC NHẬN: Không dòng nào trong cột 'văn bản nguồn' có chuỗi NHNO trong số ký hiệu (100% văn bản đối chiếu là External).")
    else:
        print("CẢNH BÁO: Phát hiện chuỗi NHNO trong văn bản đối chiếu!")
        
    print(f"\nTổng số lượt gọi LLM UC3 ({checker.model_name}): {checker.llm_call_count} lượt")
