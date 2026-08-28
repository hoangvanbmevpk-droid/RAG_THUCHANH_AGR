import sys
# Đảm bảo hiển thị đúng tiếng Việt trên console
sys.stdout.reconfigure(encoding='utf-8')

# Cảnh báo trước khi load model để người dùng biết quá trình này có thể tốn thời gian
print("Đang tải thư viện sentence_transformers...")
from sentence_transformers import SentenceTransformer
import time

def generate_embeddings(texts):
    print("Đang tải mô hình 'thuannc/vi-distilled-msmarco-MiniLM-L12-cos-v5' lên CPU (vui lòng chờ)...")
    # Thiết lập device là 'cpu' theo đúng yêu cầu bài thực hành (dành cho máy không có GPU)
    model = SentenceTransformer('thuannc/vi-distilled-msmarco-MiniLM-L12-cos-v5', device='cpu')
    
    print(f"Bắt đầu nhúng {len(texts)} đoạn văn bản...")
    start_time = time.time()
    
    # Thực hiện nhúng (encode)
    embeddings = model.encode(texts)
    
    end_time = time.time()
    print(f"Hoàn thành trong {end_time - start_time:.2f} giây.\n")
    return embeddings

if __name__ == "__main__":
    # Lấy 2 đoạn văn bản mẫu để thử nghiệm
    sample_texts = [
        "1. Thông tư này quy định việc giao nhận, bảo quản, vận chuyển; kiểm tra, kiểm kê, bàn giao, xử lý thừa thiếu tiền mặt, tài sản quý, giấy tờ có giá trong ngành Ngân hàng.",
        "2. Việc đóng gói, niêm phong, kiểm đếm, giao nhận vàng, các loại kim khí quý, đá quý và các tài sản quý khác không thuộc phạm vi điều chỉnh của Thông tư này."
    ]
    
    embeddings = generate_embeddings(sample_texts)
    
    print("=== KẾT QUẢ VECTOR NHÚNG (EMBEDDING) MẪU ===")
    for i, emb in enumerate(embeddings):
        print(f"Đoạn văn {i+1}:")
        print(f" - Nội dung: '{sample_texts[i][:60]}...'")
        print(f" - Chiều dài Vector (Dimensions): {len(emb)}")
        print(f" - Giá trị Vector (5 phần tử đầu): [{emb[0]:.4f}, {emb[1]:.4f}, {emb[2]:.4f}, {emb[3]:.4f}, {emb[4]:.4f}, ...]")
        print("-" * 50)
