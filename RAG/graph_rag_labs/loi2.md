[ROLE]

Bạn là kỹ sư Graph RAG hoàn thiện Bài thực hành 2 (Buổi 11) — Multi-hop Graph RAG
trên Neo4j. Đây là vòng sửa thứ hai.

[BỐI CẢNH — ĐÃ ĐO ĐƯỢC TRÊN CHÍNH HỆ THỐNG CỦA BẠN]

Hỏi "quy định về đầu tư gián tiếp ra nước ngoài", hệ thống trả về một câu trả lời
chỉ liệt kê TÊN CHƯƠNG, TÊN MỤC — giống mục lục, không có nội dung.

Gemini KHÔNG sai. Nó kể lại đúng những gì nó nhận được. Lỗi nằm ở khâu truy xuất:

  Ngữ cảnh đưa vào prompt gồm:
      chuong 4 · muc 3 · dieu 3 · meta_van_ban 2 · noi_dung 9 · khoan 1 · diem 0
      -> chỉ 1/22 chunk là nội dung thật

  Top-3 chunk lấy về đều là tiêu đề:
      "Chương IV HOẠT ĐỘNG ĐẦU TƯ GIÁN TIẾP RA NƯỚC NGOÀI"
      "Mục 1 TỰ DOANH ĐẦU TƯ GIÁN TIẾP RA NƯỚC NGOÀI"
      "Mục 2 NHẬN ỦY THÁC ĐẦU TƯ GIÁN TIẾP RA NƯỚC NGOÀI"

  Trong khi database CÓ SẴN nội dung chi tiết:
      135/2015/NĐ-CP : 123 khoản + 73 điểm
      105/2016/TT-BTC:  81 khoản + 94 điểm
      Ví dụ chunk có thật mà không được lấy:
        "2. Để được cấp giấy chứng nhận đăng ký đầu tư gián tiếp ra nước ngoài,
         công ty..."
        "a) Có lãi trong 05 năm liên tục liền trước năm nộp hồ sơ đề nghị cấp
         giấy chứng nhận..."

Nguyên nhân: tiêu đề ngắn khớp tốt hơn nội dung dài với model embedding này. Câu
hỏi gần trùng nguyên văn tên chương nên tiêu đề luôn thắng.

[VIỆC 1 — QUAN TRỌNG NHẤT: ĐI XUỐNG QUA PARENT_OF]

Bạn ĐANG CÓ quan hệ PARENT_OF trong đồ thị nhưng chưa dùng.

Trúng tiêu đề KHÔNG phải thất bại — đó là tìm đúng chỗ. Chỉ thiếu bước đi xuống
lấy nội dung.

Phải làm:
1. Sau khi vector search, với mỗi chunk có loai thuộc {chuong, muc, dieu}, đi
   xuống PARENT_OF để lấy các Khoản/Điểm con.
2. CẨN THẬN NGỮ CẢNH PHÌNH TO: một Chương có thể có hàng trăm con. KHÔNG được
   đổ hết vào prompt. Hãy xếp hạng các con theo độ tương đồng với câu hỏi
   (dùng vector.similarity.cosine) rồi chỉ lấy N con tốt nhất (đề xuất N = 5..10
   cho mỗi heading).
3. Loại chunk loai = "meta_van_ban" khỏi ngữ cảnh. Đó là quốc hiệu, ngày tháng,
   câu "Căn cứ..." — chiếm chỗ vô ích.
4. Giữ nguyên tiêu đề trong ngữ cảnh (nó cho biết vị trí trong văn bản), nhưng
   nội dung khoản/điểm phải chiếm phần lớn.

Lưu ý: đây chính là phần "Graph" thật của Graph RAG. Cả bài đang mới chỉ nhảy
NGANG giữa các văn bản (CAN_CU/THAY_THE) mà quên nhảy DỌC trong cây phân cấp
Chương → Mục → Điều → Khoản → Điểm đã dựng ở Bài thực hành 1.

[VIỆC 2 — KIỂM LẠI BỐN VIỆC CỦA VÒNG SỬA TRƯỚC]

Nếu đã làm rồi thì chứng minh bằng output. Nếu chưa thì làm:

2.1 Loại văn bản gốc khỏi kết quả mở rộng (WHERE NOT khac.id IN $doc_ids).
    Nếu không có văn bản mới, in rõ "(không có văn bản mới)".
    TUYỆT ĐỐI không lặp lại danh sách 0 hop để trông như đã tìm được thêm.

2.2 Hiển thị SỐ BƯỚC và CẠNH ĐÃ ĐI QUA kèm chiều, ví dụ:
        43/2024/TT-NHNN (1 bước): 43/2024/TT-NHNN -SUA_DOI_BO_SUNG-> 01/2014/TT-NHNN

2.3 Duyệt quan hệ VÔ HƯỚNG: dùng -[r]- chứ KHÔNG phải -[r]->.
    Lý do: cạnh được lưu là 43/2024 -SUA_DOI_BO_SUNG-> 01/2014, nên câu hỏi
    "01/2014 có bị sửa đổi không" cần đi NGƯỢC cạnh. Dùng -[r]-> thì câu 5 ra
    rỗng còn 4 câu kia vẫn đúng — rất dễ đổ oan cho model.
    Nhưng vẫn giữ CHIỀU THẬT bằng startNode(r)/endNode(r) để đưa vào prompt,
    vì "A sửa đổi B" khác hẳn "B sửa đổi A".

2.4 Bắt lỗi Gemini cho gọn, không đổ protobuf ra màn hình. Riêng lỗi 429 hiện:
    "Đã hết hạn mức Gemini miễn phí hôm nay (20 lượt/ngày mỗi model)."

[VIỆC 3 — BƯỚC 4 CỦA ĐỀ BÀI, PHẦN CHẤM CHÍNH, VẪN CHƯA CÓ]

Giao diện hiện chỉ có ô chọn 1 mức bước nhảy. Đề bài yêu cầu SO SÁNH.

3.1 Chạy cả 5 câu hỏi kiểm thử của đề bài, mỗi câu ở 0 / 1 / 2 bước nhảy.
3.2 Ghi kết quả vào tệp `qa_comparison.md`, mỗi câu nêu rõ ở từng mức:
    - số văn bản lấy thêm được qua đồ thị
    - danh sách cạnh đã đi qua (kèm chiều)
    - số chunk và số ký tự ngữ cảnh
    - câu trả lời thu được
    - nhận xét: tăng bước nhảy có làm câu trả lời tốt hơn không, hay chỉ làm
      ngữ cảnh dài thêm mà không thêm thông tin
3.3 Nếu tăng bước nhảy KHÔNG cải thiện, phải ghi đúng như vậy. Mục tiêu là ĐO,
    không phải chứng minh multi-hop luôn tốt.

Hạn mức: 5 câu × 3 mức = 15 lượt gọi Gemini, gần chạm trần 20 lượt/ngày. Hãy
chạy và kiểm phần TRUY XUẤT trước (không tốn quota), đúng rồi mới bật gọi Gemini.

[TỰ KIỂM — LÀM XONG PHẢI ĐẠT ĐỦ 5 TIÊU CHÍ NÀY]

Đo lại bằng chính hệ thống của bạn, dán số thật:

1. Với câu "quy định về đầu tư gián tiếp ra nước ngoài":
   chunk loại khoan + diem phải chiếm ÍT NHẤT 60% ngữ cảnh.
   (Hiện tại: 1/22 ≈ 5%. Đây là con số phải cải thiện rõ rệt.)

2. Câu trả lời cho câu đó phải nêu được ĐIỀU KIỆN CỤ THỂ — ví dụ điều kiện
   "có lãi trong 05 năm liên tục" — chứ không chỉ liệt kê tên Chương, tên Mục.

3. Câu hỏi số 5 phải trả lời được: 01/2014/TT-NHNN được sửa đổi, bổ sung bởi
   43/2024/TT-NHNN. Nếu ra rỗng thì phần duyệt vô hướng chưa đúng.

4. Với ít nhất một câu hỏi, số văn bản ở 1 bước phải KHÁC 0 bước. Nếu mọi câu
   đều không đổi thì hoặc code mở rộng sai, hoặc phải giải thích được vì sao.

5. Tệp `qa_comparison.md` tồn tại, đủ 5 câu × 3 mức.

[RÀNG BUỘC]

1. KHÔNG sửa dữ liệu trong Neo4j. Bài này chỉ ĐỌC đồ thị.
2. KHÔNG sửa file CSV gốc của khoá học.
3. Không sửa kết quả cho khớp mong đợi.
4. Không in API key hay mật khẩu ra màn hình, log hay báo cáo.
5. Prompt gửi Gemini chỉ gồm câu hỏi gốc và ngữ cảnh đã truy xuất. Phải có quy
   tắc: ngữ cảnh không đủ thì nói rõ không đủ, KHÔNG suy đoán, KHÔNG bịa số
   Điều/Khoản.
6. Nhiều văn bản đang "Hết hiệu lực một phần" — trích dẫn phải nêu tình trạng
   hiệu lực.

[CÁCH BÁO CÁO]

- Dán ĐÚNG output thật của từng lệnh, không tóm tắt theo trí nhớ.
- Với mỗi việc đã sửa, cho thấy output TRƯỚC và SAU.
- Bắt buộc dán bảng phân bố loại chunk trước và sau khi thêm PARENT_OF,
  dạng: {chuong: .., muc: .., dieu: .., khoan: .., diem: .., ...}
- Nếu một bước thất bại thì DỪNG, nêu nguyên nhân. KHÔNG bịa số liệu, KHÔNG báo
  thành công khi chưa chạy được.
- Nêu rõ phần nào chưa chạy được vì hết hạn mức Gemini thay vì bỏ qua im lặng.
