import os
import google.generativeai as genai
from sentence_transformers import SentenceTransformer
from neo4j import GraphDatabase

# ================= CẤU HÌNH =================
NEO4J_URI = "bolt://localhost:7687"
NEO4J_AUTH = ("neo4j", "123456789")

# Cấu hình Gemini API Key
# LƯU Ý: Vui lòng thay thế bằng API Key của bạn hoặc thiết lập biến môi trường GEMINI_API_KEY
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "NAQ.Ab8RN6IDyEIjzhiB6aVxfSJVQu0kmp5vx4VMDqGgSY7G_sYUIA")
genai.configure(api_key=GEMINI_API_KEY)

# Khởi tạo mô hình
print("Initializing Embedding Model...")
embed_model = SentenceTransformer('thuannc/vi-distilled-msmarco-MiniLM-L12-cos-v5', device='cpu')
llm_model = genai.GenerativeModel('gemini-1.5-flash-latest') # Sử dụng 1.5 flash

def embed_query(query):
    """Chuyển đổi câu hỏi thành vector"""
    return embed_model.encode([query])[0].tolist()

def vector_search(query_emb, k, hops):
    """Truy vấn Vector kết hợp Graph Traversal (Multi-hop)"""
    driver = GraphDatabase.driver(NEO4J_URI, auth=NEO4J_AUTH)
    
    if hops == 0:
        query = """
        CALL db.index.vector.queryNodes('chunk_embedding_index', $k, $embedding) YIELD node AS chunk, score
        MATCH (chunk)-[:PART_OF]->(doc:Document)
        RETURN doc.title AS doc_title, chunk.text AS text, score, [] AS related_docs
        """
    else:
        # Multi-hop query
        query = f"""
        CALL db.index.vector.queryNodes('chunk_embedding_index', $k, $embedding) YIELD node AS chunk, score
        MATCH (chunk)-[:PART_OF]->(doc:Document)
        
        OPTIONAL MATCH path=(doc)-[*1..{hops}]-(related_doc:Document)
        
        WITH doc, chunk, score, related_doc, path
        // Lấy một vài chunk đầu tiên của tài liệu liên quan làm ngữ cảnh bổ sung
        OPTIONAL MATCH (related_doc)<-[:PART_OF]-(related_chunk:Chunk)
        WITH doc, chunk, score, related_doc, path, related_chunk
        ORDER BY related_chunk.id ASC
        WITH doc, chunk, score, related_doc, path, collect(related_chunk.text)[0..3] AS related_texts
        
        RETURN doc.title AS doc_title, chunk.text AS text, score,
               collect(DISTINCT {{
                   related_title: related_doc.title,
                   rel_path: reduce(s = "", r IN relationships(path) | s + type(r) + " "),
                   related_texts: related_texts
               }}) AS related_docs
        """
        
    with driver.session(database="kb-hops") as session:
        result = session.run(query, k=k, embedding=query_emb)
        records = [record.data() for record in result]
        
    driver.close()
    return records

def format_context(records):
    """Định dạng kết quả trả về từ Neo4j thành chuỗi văn bản ngữ cảnh cho LLM"""
    context = ""
    for i, record in enumerate(records):
        context += f"\n--- TÀI LIỆU KHỚP TRỰC TIẾP {i+1} ---\n"
        context += f"Nguồn: {record['doc_title']}\n"
        context += f"Nội dung: {record['text']}\n"
        
        if record.get('related_docs') and record['related_docs'][0].get('related_title') is not None:
            context += f"--- CÁC TÀI LIỆU LIÊN QUAN (MULTI-HOP) ---\n"
            for rel_doc in record['related_docs']:
                context += f"- Tài liệu: {rel_doc['related_title']}\n"
                context += f"  Mối quan hệ: {rel_doc['rel_path'].strip()}\n"
                if rel_doc['related_texts']:
                    context += f"  Nội dung trích xuất: {' '.join(rel_doc['related_texts'])}\n"
    return context

def generate_answer(query, context):
    """Gọi Gemini API để sinh câu trả lời dựa trên ngữ cảnh"""
    prompt = f"""Bạn là một chuyên gia pháp lý ảo tại Việt Nam.
Dưới đây là một số thông tin được trích xuất từ cơ sở dữ liệu đồ thị luật (bao gồm các nội dung khớp trực tiếp và các tài liệu liên quan qua đồ thị Hợp nhất, Sửa đổi, Thay thế, Căn cứ...):

<NGỮ CẢNH>
{context}
</NGỮ CẢNH>

Dựa trên ngữ cảnh trên, hãy trả lời câu hỏi sau của người dùng một cách chính xác và đầy đủ.
Nếu ngữ cảnh không chứa đủ thông tin để trả lời, hãy nói rõ là "Tôi không tìm thấy thông tin trong cơ sở dữ liệu để trả lời câu hỏi này" thay vì tự suy đoán. Hãy chú ý đến các mối quan hệ luật pháp (ví dụ: luật này thay thế luật kia) để đưa ra câu trả lời toàn diện.

Câu hỏi: {query}
"""
    try:
        response = llm_model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"Lỗi khi gọi LLM: {str(e)}"

def ask_graph_rag(query, k=3, hops=1):
    """Hàm wrapper tổng hợp"""
    print(f"\n[?] Câu hỏi: {query} (Hops: {hops})")
    emb = embed_query(query)
    records = vector_search(emb, k, hops)
    context = format_context(records)
    answer = generate_answer(query, context)
    return answer

if __name__ == "__main__":
    # Test thử
    q = "Nghị định 46/2023/NĐ-CP thay thế cho nghị định nào?"
    print(ask_graph_rag(q, k=3, hops=1))
