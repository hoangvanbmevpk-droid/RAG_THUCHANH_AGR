import os
import sys

# Đảm bảo console hiển thị đúng tiếng Việt
sys.stdout.reconfigure(encoding='utf-8')

from graph_rag import ask_graph_rag

def run_evaluation():
    questions = [
        "Nghị định 46/2023/NĐ-CP thay thế cho nghị định nào, và nghị định bị thay thế đó có nội dung gì nổi bật về kinh doanh bảo hiểm?",
        "Văn bản hợp nhất số 52/VBHN-NHNN được hợp nhất từ văn bản nào, và quy định về hồ sơ, thủ tục cấp giấy phép lần đầu của ngân hàng thương mại gồm những tài liệu gì?",
        "Thông tư số 01/2025/TT-NHNN quy định về cấp giấy phép quỹ tín dụng nhân dân được sửa đổi, bổ sung bởi văn bản nào, và những nội dung sửa đổi bổ sung chính là gì?",
        "Thông tư số 41/2016/TT-NHNN về tỷ lệ an toàn vốn của ngân hàng căn cứ vào luật nào, và luật đó quy định chức năng nhiệm vụ của cơ quan nào?",
        "Hoạt động giao nhận, vận chuyển tiền mặt và tài sản quý của Ngân hàng Nhà nước được điều chỉnh bởi Thông tư nào, và Thông tư đó có được sửa đổi bổ sung bởi văn bản nào không?"
    ]
    
    hops_to_test = [0, 1, 2]
    
    with open("qa_comparison.md", "w", encoding="utf-8") as f:
        f.write("# Báo cáo Đánh giá Multi-hop Graph RAG\n\n")
        f.write("Báo cáo này so sánh câu trả lời của mô hình Gemini khi được cung cấp ngữ cảnh với số lượng bước nhảy (hops) khác nhau trên đồ thị tri thức.\n\n")
        
        for i, q in enumerate(questions):
            print(f"\n[{i+1}/5] Đang xử lý câu hỏi: {q}")
            f.write(f"## Câu hỏi {i+1}: {q}\n\n")
            
            for h in hops_to_test:
                print(f"  -> Đang truy vấn với Hops = {h}...")
                answer = ask_graph_rag(q, k=3, hops=h)
                
                f.write(f"### Hops = {h}\n")
                f.write(f"{answer}\n\n")
                f.write("---\n")
                
    print("\n✅ ĐÃ HOÀN THÀNH ĐÁNH GIÁ! Kết quả được lưu tại qa_comparison.md")

if __name__ == "__main__":
    run_evaluation()
