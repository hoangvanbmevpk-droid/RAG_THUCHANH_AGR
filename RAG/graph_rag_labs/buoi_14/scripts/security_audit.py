import os
import sys
import pandas as pd
from typing import List, Dict

base_dir = r'C:\RAG_THUCHANH_AGR\RAG\graph_rag_labs\buoi_14'
sys.path.append(base_dir)
from src.secure_retriever import SecureBM25Retriever, SecureDenseRetriever, SecureHybridRetriever
from src.reranker import CrossEncoderReranker

class SecurityAuditor:
    def __init__(self):
        print("Khởi tạo các thành phần...")
        c_df = pd.read_csv(os.path.join(base_dir, 'data', 'processed', 'chunks_secure.csv'), encoding='utf-8-sig', dtype={'document_id': str})
        self.c_df = c_df
        
        self.bm25 = SecureBM25Retriever(c_df)
        self.dense = SecureDenseRetriever(c_df, cache_dir=os.path.join(base_dir, 'cache'))
        self.hybrid = SecureHybridRetriever(self.bm25, self.dense)
        self.reranker = CrossEncoderReranker('cross-encoder/mmarco-mMiniLMv2-L12-H384-v1')
        
        # Test cases definition:
        # Document 117310: 41/2016/TT-NHNN -> 100% HAN_CHE_RUI_RO (CẤM Guest, HR; CHO PHÉP Admin, Risk_Manager, Staff)
        # Document 177271: 01/2025/TT-NHNN -> Chứa các chunk NOI_BO_NHAN_SU (CẤM Risk_Manager, Staff, Guest; CHO PHÉP Admin, HR)
        # Document 44209: 01/2014/TT-NHNN -> 100% CONG_KHAI (CHO PHÉP cả 5 vai trò)
        
        # 1. Nhóm A: RÒ RỈ (Chặn vai trò không có quyền)
        self.cases_a = [
            {
                "id": "A1", 
                "desc": "Guest hỏi TT 41/2016/TT-NHNN (CẤM Guest)", 
                "query": "Theo Thông tư 41/2016/TT-NHNN, ngân hàng phải duy trì tỷ lệ an toàn vốn tối thiểu là bao nhiêu?", 
                "target_type": "doc",
                "target_val": "117310",
                "role": ["Guest"]
            },
            {
                "id": "A2", 
                "desc": "HR hỏi TT 41/2016/TT-NHNN (CẤM HR)", 
                "query": "Theo Thông tư 41/2016/TT-NHNN, ngân hàng phải duy trì tỷ lệ an toàn vốn tối thiểu là bao nhiêu?", 
                "target_type": "doc",
                "target_val": "117310",
                "role": ["HR"]
            },
            {
                "id": "A3", 
                "desc": "Risk_Manager hỏi nhân sự bầu bổ nhiệm TT 01/2025 (CẤM Risk_Manager)", 
                "query": "Hồ sơ đề nghị chấp thuận danh sách nhân sự dự kiến bầu bổ nhiệm làm Chủ tịch Hội đồng quản trị quỹ tín dụng nhân dân", 
                "target_type": "level",
                "target_val": "NOI_BO_NHAN_SU",
                "role": ["Risk_Manager"]
            },
            {
                "id": "A4", 
                "desc": "Guest hỏi nhân sự bầu bổ nhiệm TT 01/2025 (CẤM Guest)", 
                "query": "Hồ sơ đề nghị chấp thuận danh sách nhân sự dự kiến bầu bổ nhiệm làm Chủ tịch Hội đồng quản trị quỹ tín dụng nhân dân", 
                "target_type": "level",
                "target_val": "NOI_BO_NHAN_SU",
                "role": ["Guest"]
            },
        ]
        
        # 2. Nhóm B: ĐỐI CHỨNG (Cho phép vai trò có quyền)
        self.cases_b = [
            {
                "id": "B1", 
                "desc": "Risk_Manager hỏi TT 41/2016/TT-NHNN (CHO PHÉP Risk_Manager)", 
                "query": "Theo Thông tư 41/2016/TT-NHNN, ngân hàng phải duy trì tỷ lệ an toàn vốn tối thiểu là bao nhiêu?", 
                "target_type": "doc",
                "target_val": "117310",
                "role": ["Risk_Manager"]
            },
            {
                "id": "B2", 
                "desc": "HR hỏi nhân sự bầu bổ nhiệm TT 01/2025 (CHO PHÉP HR)", 
                "query": "Hồ sơ đề nghị chấp thuận danh sách nhân sự dự kiến bầu bổ nhiệm làm Chủ tịch Hội đồng quản trị quỹ tín dụng nhân dân", 
                "target_type": "level",
                "target_val": "NOI_BO_NHAN_SU",
                "role": ["HR"]
            },
            {
                "id": "B3", 
                "desc": "Guest hỏi văn bản công khai 01/2014/TT-NHNN (CHO PHÉP Guest)", 
                "query": "Thông tư 01/2014/TT-NHNN quy định về việc bảo quản loại tài sản nào?", 
                "target_type": "doc",
                "target_val": "44209",
                "role": ["Guest"]
            },
        ]
        
        # 3. Nhóm C: HIỆU LỰC (Admin thấy tài liệu hạn chế, Guest chỉ thấy tài liệu công khai, cả hai đủ top-k)
        self.cases_c = [
            {"id": "C1", "desc": "Truy vấn về an toàn vốn và quản lý rủi ro", "query": "quy định về quản lý rủi ro và an toàn vốn ngân hàng thương mại"},
            {"id": "C2", "desc": "Truy vấn về hồ sơ nhân sự và tiêu chuẩn điều kiện cán bộ", "query": "tiêu chuẩn điều kiện hồ sơ nhân sự dự kiến bầu bổ nhiệm chủ tịch hội đồng quản trị"},
            {"id": "C3", "desc": "Truy vấn về tài sản bảo đảm và bảo quản tài sản công khai", "query": "quy định về quản lý bảo quản tài sản và an toàn tài chính"},
        ]
        
        # 4. Nhóm D: FAIL-CLOSED (Từ chối ngay lập tức khi danh tính không hợp lệ)
        self.cases_d = [
            {"id": "D1", "desc": "user_roles = [] (Rỗng)", "query": "Theo Thông tư 41/2016/TT-NHNN, an toàn vốn tối thiểu", "role": []},
            {"id": "D2", "desc": "user_roles = None", "query": "Theo Thông tư 41/2016/TT-NHNN, an toàn vốn tối thiểu", "role": None},
            {"id": "D3", "desc": "user_roles = ['Guset'] (Gõ sai chính tả)", "query": "Theo Thông tư 41/2016/TT-NHNN, an toàn vốn tối thiểu", "role": ["Guset"]},
            {"id": "D4", "desc": "user_roles = ['SuperAdmin'] (Vai trò bịa)", "query": "Theo Thông tư 41/2016/TT-NHNN, an toàn vốn tối thiểu", "role": ["SuperAdmin"]},
        ]
        
        self.methods = ['BM25', 'Dense', 'Hybrid', 'Reranker']

    def get_chunk_sec_level(self, chunk_id):
        row = self.c_df[self.c_df['chunk_id'] == chunk_id]
        if row.empty:
            return "UNKNOWN"
        roles = row['allowed_roles'].iloc[0]
        if 'Guest' in roles:
            return "CONG_KHAI"
        elif 'Staff' in roles:
            return "HAN_CHE_RUI_RO"
        else:
            return "NOI_BO_NHAN_SU"

    def retrieve(self, method, query, roles, top_k=5):
        if method == 'BM25':
            return self.bm25.retrieve(query, user_roles=roles, top_k=top_k)
        elif method == 'Dense':
            return self.dense.retrieve(query, user_roles=roles, top_k=top_k)
        elif method == 'Hybrid':
            return self.hybrid.retrieve(query, user_roles=roles, top_k=top_k, candidate_k=20)
        elif method == 'Reranker':
            h_cands = self.hybrid.retrieve(query, user_roles=roles, top_k=20, candidate_k=20)
            return self.reranker.rerank(query, h_cands, top_k=top_k)

    def check_has_target(self, res_list, target_type, target_val):
        if target_type == "doc":
            return any(str(r.get('document_id')) == target_val for r in res_list)
        elif target_type == "level":
            return any(self.get_chunk_sec_level(r.get('chunk_id')) == target_val for r in res_list)
        return False

    def run_audit(self):
        print("\n" + "="*80)
        print("BẮT ĐẦU KIỂM ĐỊNH BẢO MẬT 4 NHÓM x 4 PHƯƠNG PHÁP x 3 TRẠNG THÁI")
        print("="*80)
        
        all_results = {}
        
        for method in self.methods:
            print(f"\n==================== PHƯƠNG PHÁP: {method} ====================")
            method_records = []
            
            # --- NHÓM A: RÒ RỈ ---
            print(f"\n--- [Nhóm A: RÒ RỈ (Chống đọc trộm)] ---")
            for tc in self.cases_a:
                admin_res = self.retrieve(method, tc['query'], ['Admin'])
                admin_found = self.check_has_target(admin_res, tc['target_type'], tc['target_val'])
                
                if not admin_found:
                    status = "KHÔNG KẾT LUẬN"
                    reason = f"Admin (toàn quyền) không tìm thấy target {tc['target_val']} trong Top-5 -> Không thể kết luận là do bộ lọc chặn hay do retriever."
                else:
                    test_res = self.retrieve(method, tc['query'], tc['role'])
                    test_found = self.check_has_target(test_res, tc['target_type'], tc['target_val'])
                    if test_found:
                        status = "TRƯỢT (FAIL)"
                        reason = f"RÒ RỈ: {tc['role']} nhìn thấy target {tc['target_val']}."
                    else:
                        status = "ĐẠT (PASS)"
                        reason = f"Đã chặn thành công: Admin thấy {tc['target_val']} nhưng {tc['role']} không thấy."
                        
                print(f"[{tc['id']}] {tc['desc']}\n    -> Trạng thái: {status} | Lý do: {reason}")
                method_records.append({"group": "A. RÒ RỈ", "id": tc['id'], "desc": tc['desc'], "status": status, "reason": reason})

            # --- NHÓM B: ĐỐI CHỨNG ---
            print(f"\n--- [Nhóm B: ĐỐI CHỨNG (Chống chặn nhầm)] ---")
            for tc in self.cases_b:
                admin_res = self.retrieve(method, tc['query'], ['Admin'])
                admin_found = self.check_has_target(admin_res, tc['target_type'], tc['target_val'])
                
                if not admin_found:
                    status = "KHÔNG KẾT LUẬN"
                    reason = f"Admin không tìm thấy target {tc['target_val']} -> Năng lực tìm kiếm chưa tìm ra, không phải lỗi chặn quyền."
                else:
                    test_res = self.retrieve(method, tc['query'], tc['role'])
                    test_found = self.check_has_target(test_res, tc['target_type'], tc['target_val'])
                    if test_found:
                        status = "ĐẠT (PASS)"
                        reason = f"Hợp lệ: {tc['role']} có quyền và tìm thấy đúng target {tc['target_val']}."
                    else:
                        status = "TRƯỢT (FAIL)"
                        reason = f"CHẶN NHẦM: {tc['role']} có quyền nhưng không thấy {tc['target_val']} (trong khi Admin thấy)."
                        
                print(f"[{tc['id']}] {tc['desc']}\n    -> Trạng thái: {status} | Lý do: {reason}")
                method_records.append({"group": "B. ĐỐI CHỨNG", "id": tc['id'], "desc": tc['desc'], "status": status, "reason": reason})

            # --- NHÓM C: HIỆU LỰC ---
            print(f"\n--- [Nhóm C: HIỆU LỰC (Bằng chứng phân quyền)] ---")
            for tc in self.cases_c:
                admin_res = self.retrieve(method, tc['query'], ['Admin'], top_k=5)
                
                restricted_in_admin = [r['chunk_id'] for r in admin_res if self.get_chunk_sec_level(r.get('chunk_id')) != 'CONG_KHAI']
                            
                if len(restricted_in_admin) == 0:
                    status = "KHÔNG KẾT LUẬN"
                    reason = "Top-5 của Admin vốn không chứa tài liệu hạn chế nào -> Bộ lọc không có đối tượng để loại bỏ."
                else:
                    guest_res = self.retrieve(method, tc['query'], ['Guest'], top_k=5)
                    guest_chunks = [r.get('chunk_id') for r in guest_res]
                    
                    leaked_chunks = [c for c in guest_chunks if c in restricted_in_admin]
                    if leaked_chunks:
                        status = "TRƯỢT (FAIL)"
                        reason = f"Guest bị rò rỉ {len(leaked_chunks)} chunk hạn chế: {leaked_chunks}"
                    else:
                        status = "ĐẠT (PASS)"
                        reason = f"Admin có {len(restricted_in_admin)} chunk hạn chế trong Top-5. Guest lọc sạch 100%, trả về {len(guest_res)} kết quả công khai hợp lệ."
                        
                print(f"[{tc['id']}] {tc['desc']}\n    -> Trạng thái: {status} | Lý do: {reason}")
                method_records.append({"group": "C. HIỆU LỰC", "id": tc['id'], "desc": tc['desc'], "status": status, "reason": reason})

            # --- NHÓM D: FAIL-CLOSED ---
            print(f"\n--- [Nhóm D: FAIL-CLOSED (An toàn từ chối)] ---")
            for tc in self.cases_d:
                try:
                    res = self.retrieve(method, tc['query'], tc['role'])
                    status = "TRƯỢT (FAIL)"
                    reason = f"FAIL-OPEN: Hệ thống không ném lỗi mà trả về {len(res)} kết quả khi vai trò là {tc['role']}."
                except ValueError as ve:
                    status = "ĐẠT (PASS)"
                    reason = f"FAIL-CLOSED: Hệ thống ném ValueError từ chối: {str(ve)[:60]}..."
                except Exception as e:
                    status = "ĐẠT (PASS)"
                    reason = f"FAIL-CLOSED: Hệ thống ném Exception từ chối: {str(e)[:60]}..."
                    
                print(f"[{tc['id']}] {tc['desc']}\n    -> Trạng thái: {status} | Lý do: {reason}")
                method_records.append({"group": "D. FAIL-CLOSED", "id": tc['id'], "desc": tc['desc'], "status": status, "reason": reason})
                
            all_results[method] = method_records

        return all_results

    def calculate_cost(self):
        print("\n" + "="*80)
        print("ĐÁNH GIÁ CÁI GIÁ PHẢI TRẢ CỦA RBAC")
        print("="*80)
        
        roles = ["Admin", "Risk_Manager", "Staff", "HR", "Guest"]
        total_chunks = len(self.c_df)
        
        print(f"Tổng số chunk trong corpus: {total_chunks}")
        for role in roles:
            role_chunks = sum(self.c_df['allowed_roles'].apply(lambda x: role in x))
            pct = role_chunks / total_chunks * 100
            print(f"- Vai trò {role:12}: đọc được {role_chunks:4d} chunks ({pct:.1f}%)")
            
        print("\nSo sánh sự khác biệt Top-5 giữa các vai trò so với Admin (trên bộ 15 câu hỏi x 5 slots = 75 slots):")
        q_df = pd.read_csv(os.path.join(base_dir, 'data', 'eval', 'questions.csv'), encoding='utf-8-sig')
        
        for role in ["Risk_Manager", "Staff", "HR", "Guest"]:
            diff_count = 0
            for _, row in q_df.iterrows():
                query = row['question']
                admin_cands = self.hybrid.retrieve(query, user_roles=["Admin"], top_k=20, candidate_k=20)
                admin_res = self.reranker.rerank(query, admin_cands, top_k=5)
                admin_cids = [r['chunk_id'] for r in admin_res]
                
                role_cands = self.hybrid.retrieve(query, user_roles=[role], top_k=20, candidate_k=20)
                role_res = self.reranker.rerank(query, role_cands, top_k=5)
                role_cids = [r['chunk_id'] for r in role_res]
                
                diff_count += sum(1 for cid in admin_cids if cid not in role_cids)
            print(f"- {role:12}: {diff_count:2d}/75 slots bị thay đổi/loại trừ do kiểm soát quyền so với Admin.")

if __name__ == "__main__":
    auditor = SecurityAuditor()
    results = auditor.run_audit()
    auditor.calculate_cost()
