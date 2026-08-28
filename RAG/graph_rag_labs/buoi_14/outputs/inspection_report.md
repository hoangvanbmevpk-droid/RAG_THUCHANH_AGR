# Báo cáo Kiểm tra Dữ liệu (Inspection Report)

## File: `metadata.csv`
- **Số dòng:** 15
- **Tên cột:** id, title, so_ky_hieu, ngay_ban_hanh, loai_van_ban, ngay_co_hieu_luc, ngay_het_hieu_luc, nguon_thu_thap, ngay_dang_cong_bao, nganh, linh_vuc, co_quan_ban_hanh, chuc_danh, nguoi_ky, pham_vi, thong_tin_ap_dung, tinh_trang_hieu_luc
- **Encoding:** utf-8
- **Số dòng trùng lặp (duplicate):** 0
- **Dữ liệu Null:** ngay_co_hieu_luc: 1, ngay_het_hieu_luc: 14, nguon_thu_thap: 5, ngay_dang_cong_bao: 11, nganh: 3, linh_vuc: 2, thong_tin_ap_dung: 15
- **Khóa có thể sử dụng (Candidate keys):** id, title, so_ky_hieu, ngay_ban_hanh
- **Trường text phù hợp Retrieval:** title
- **Metadata phù hợp Citation:** loai_van_ban, ngay_co_hieu_luc, ngay_het_hieu_luc, nguon_thu_thap, ngay_dang_cong_bao, nganh, linh_vuc, co_quan_ban_hanh, chuc_danh, nguoi_ky, pham_vi, thong_tin_ap_dung, tinh_trang_hieu_luc

## File: `content.csv`
- **Số dòng:** 15
- **Tên cột:** id, content_html
- **Encoding:** utf-8
- **Số dòng trùng lặp (duplicate):** 0
- **Dữ liệu Null:** Không có
- **Khóa có thể sử dụng (Candidate keys):** id, content_html
- **Trường text phù hợp Retrieval:** content_html
- **Metadata phù hợp Citation:** Không rõ

## File: `relationships.csv`
- **Số dòng:** 8
- **Tên cột:** doc_id, other_doc_id, relationship, relationship_type
- **Encoding:** utf-8
- **Số dòng trùng lặp (duplicate):** 0
- **Dữ liệu Null:** Không có
- **Khóa có thể sử dụng (Candidate keys):** doc_id
- **Trường text phù hợp Retrieval:** Không rõ
- **Metadata phù hợp Citation:** other_doc_id, relationship, relationship_type

## Môi trường & Code hiện có
- **Files trong buoi_14/:** scripts\inspect_kb.py
- **Thao tác phá dữ liệu:** CÓ TÌM THẤY: os.remove trong scripts\inspect_kb.py, shutil.rmtree trong scripts\inspect_kb.py, open(..., 'w') trong scripts\inspect_kb.py, DELETE trong scripts\inspect_kb.py, DROP trong scripts\inspect_kb.py, DETACH DELETE trong scripts\inspect_kb.py
- **Python env:** C:\Users\HP\AppData\Local\Python\pythoncore-3.14-64
- **Pandas version:** 2.3.3