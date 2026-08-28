import os
import sys
import json
import time
import pandas as pd
from dotenv import load_dotenv
from datasets import Dataset
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_huggingface import HuggingFaceEmbeddings

# Setup paths
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, '..'))
sys.path.append(BASE_DIR)

# Load env variables
load_dotenv(os.path.join(BASE_DIR, '.env'))

# Fallback: Use GEMINI_API_KEY as the token if HF_TOKEN is not found
token = os.environ.get("HF_TOKEN") or os.environ.get("GEMINI_API_KEY")
if not token:
    raise ValueError("Missing Token in environment variables.")

# MOCK VertexAI to fix ragas import error on langchain-community >= 0.3.0
import types
try:
    from langchain_community.chat_models import vertexai
except ImportError:
    if 'langchain_community.chat_models' not in sys.modules:
        sys.modules['langchain_community.chat_models'] = types.ModuleType('langchain_community.chat_models')
    mock_vertexai = types.ModuleType('langchain_community.chat_models.vertexai')
    mock_vertexai.ChatVertexAI = type('ChatVertexAI', (object,), {})
    sys.modules['langchain_community.chat_models.vertexai'] = mock_vertexai

# Set Neo4j env vars for SecureRetriever if not set
os.environ.setdefault("NEO4J_URI", "bolt://localhost:7687")
os.environ.setdefault("NEO4J_USER", "neo4j")
os.environ.setdefault("NEO4J_PASSWORD", "password")
os.environ.setdefault("NEO4J_DATABASE", "neo4j")
os.environ.setdefault("CANDIDATE_K", "20")
os.environ.setdefault("FINAL_TOP_K", "5")

from src.secure_retriever import SecurePipeline

def generate_qa_pairs(chunk_text, llm):
    prompt = f"""You are an expert AI creating a QA dataset. 
Given the text below, generate 2 questions and their ground truth answers based ONLY on the text.
Include the difficulty level (easy, medium, hard) and usecase category.
Respond strictly in JSON format as a list of dictionaries. For example:
[
  {{"question": "What is...?", "ground_truth": "It is...", "difficulty": "easy", "usecase": "HR"}},
  {{"question": "How does...?", "ground_truth": "By doing...", "difficulty": "hard", "usecase": "Risk"}}
]

Text: {chunk_text}
"""
    try:
        response = llm.invoke(prompt)
        content = response.content.strip()
        # Clean markdown formatting if present
        if content.startswith("```json"):
            content = content[7:]
        if content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
        content = content.strip()
        
        start = content.find('[')
        end = content.rfind(']')
        if start != -1 and end != -1:
            json_str = content[start:end+1]
            return json.loads(json_str)
        return []
    except Exception as e:
        print(f"Error generating QA: {e}")
        return []

def main():
    print("🚀 Starting Evaluation Pipeline with HF Router...")
    
    # Paths
    chunks_path = os.path.join(BASE_DIR, 'data', 'processed', 'chunks_secure.csv')
    qa_path = os.path.join(BASE_DIR, 'data', 'eval', 'qa_dataset.csv')
    eval_path = os.path.join(BASE_DIR, 'data', 'eval', 'evaluation_results.csv')
    report_path = os.path.join(BASE_DIR, 'outputs', 'ragas_evaluation_report.md')
    
    os.makedirs(os.path.dirname(qa_path), exist_ok=True)
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    
    gemini_key = os.environ.get("GEMINI_API_KEY")
    if not gemini_key:
        raise ValueError("Missing GEMINI_API_KEY")

    generator_llm = ChatGoogleGenerativeAI(
        model="models/antigravity-preview-05-2026",
        google_api_key=gemini_key,
        temperature=0.7,
        timeout=120,
        max_retries=1
    )
    answer_llm = ChatGoogleGenerativeAI(
        model="models/antigravity-preview-05-2026",
        google_api_key=gemini_key,
        temperature=0.0,
        timeout=120,
        max_retries=1
    )
    
    # 1. Generate Golden Dataset
    print("1️⃣ Generating Golden Dataset...")
    if not os.path.exists(qa_path):
        df_chunks = pd.read_csv(chunks_path)
        sample_size = min(15, len(df_chunks))
        sampled_chunks = df_chunks.sample(n=sample_size, random_state=42)
        
        qa_data = []
        for _, row in sampled_chunks.iterrows():
            text = row.get('text', '')
            if len(str(text)) < 50:
                continue
            pairs = generate_qa_pairs(text, generator_llm)
            qa_data.extend(pairs)
            if len(qa_data) >= 20:
                break
        
        qa_data = qa_data[:20]
        if not qa_data:
            print("❌ Failed to generate any questions! Check your API key or model availability.")
            sys.exit(1)
        df_qa = pd.DataFrame(qa_data)
        df_qa.to_csv(qa_path, index=False)
        print(f"✅ Generated {len(df_qa)} questions and saved to {qa_path}")
    else:
        df_qa = pd.read_csv(qa_path)
        print(f"✅ Loaded existing QA dataset with {len(df_qa)} questions.")

    # 2. Run RAG Pipeline
    print("2️⃣ Running RAG Pipeline to generate answers...")
    pipeline = SecurePipeline(data_path=chunks_path)
    
    contexts_list = []
    answers_list = []
    
    for idx, row in df_qa.iterrows():
        question = row['question']
        print(f"  Processing Q{idx+1}: {question}")
        user_roles = ["Admin", "HR", "Risk_Manager", "Staff"]
        
        try:
            retrieved = pipeline.retrieve(question, user_roles, method="dense", top_k=5) 
        except Exception as e:
            print(f"  Retrieval error (fallback to bm25): {e}")
            retrieved = pipeline.retrieve(question, user_roles, method="bm25", top_k=5)
            
        contexts = [r['text'] for r in retrieved]
        contexts_list.append(contexts)
        
        # Generate answer
        context_str = "\n".join(contexts)
        prompt = f"Answer the following question based ONLY on the provided context. If the context does not contain the answer, say 'I cannot answer based on the context.'\n\nContext:\n{context_str}\n\nQuestion: {question}"
        try:
            response = answer_llm.invoke(prompt)
            answer = response.content.strip()
        except Exception as e:
            print(f"  Generation error: {e}")
            answer = "Error generating answer."
        answers_list.append(answer)
        
    df_qa['contexts'] = contexts_list
    df_qa['answer'] = answers_list
    
    # 3. Run Ragas Evaluation
    print("3️⃣ Running Ragas Evaluation...")
    # Limit evaluation to 3 samples to avoid massive API timeouts with the preview model
    dataset = Dataset.from_pandas(df_qa[['question', 'answer', 'contexts', 'ground_truth']].head(3))
    
    judger_llm = ChatGoogleGenerativeAI(
        model="models/antigravity-preview-05-2026",
        google_api_key=gemini_key,
        temperature=0.0,
        timeout=120,
        max_retries=1
    )
    judger_embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
    
    from ragas import evaluate
    from ragas.metrics import context_precision, context_recall, faithfulness, answer_relevancy
    
    try:
        result = evaluate(
            dataset,
            metrics=[context_precision, context_recall, faithfulness, answer_relevancy],
            llm=judger_llm,
            embeddings=judger_embeddings
        )
    except Exception as e:
        print(f"⚠️ Initial evaluation failed: {e}. Trying alternative wrapper...")
        from ragas.llms import LangchainLLMWrapper
        from ragas.embeddings import LangchainEmbeddingsWrapper
        judger_llm_wrapped = LangchainLLMWrapper(judger_llm)
        judger_embeddings_wrapped = LangchainEmbeddingsWrapper(judger_embeddings)
        result = evaluate(
            dataset,
            metrics=[context_precision, context_recall, faithfulness, answer_relevancy],
            llm=judger_llm_wrapped,
            embeddings=judger_embeddings_wrapped
        )
    
    result_df = result.to_pandas()
    result_df['difficulty'] = df_qa['difficulty']
    result_df['usecase'] = df_qa['usecase']
    result_df.to_csv(eval_path, index=False)
    
    print(f"✅ Evaluation complete. Results saved to {eval_path}")
    
    # 4. Generate Report
    print("4️⃣ Generating Report...")
    metrics = ['context_precision', 'context_recall', 'faithfulness', 'answer_relevancy']
    avgs = {m: result_df[m].mean() for m in metrics if m in result_df.columns}
    
    report = f"# Ragas Evaluation Report\n\n"
    report += f"**Date:** {time.strftime('%Y-%m-%d %H:%M:%S')}\n\n"
    
    report += "## Average Metrics\n"
    report += "| Metric | Average Score |\n"
    report += "|--------|---------------|\n"
    for m in metrics:
        val = avgs.get(m, 0.0)
        report += f"| {m} | {val:.4f} |\n"
        print(f"{m}: {val:.4f}")
        
    report += "\n## Analysis of Low-Scoring Questions\n"
    report += "The following questions scored less than 0.7 on at least one metric:\n\n"
    
    low_scores = result_df[(result_df[metrics] < 0.7).any(axis=1)]
    if low_scores.empty:
        report += "All questions scored >= 0.7 on all metrics. Great job!\n"
    else:
        for idx, row in low_scores.iterrows():
            report += f"### Q: {row['question']}\n"
            for m in metrics:
                report += f"- {m}: {row.get(m, 0.0):.4f}\n"
            report += f"- **Diagnosis**: "
            if row.get('context_recall', 1.0) < 0.7:
                report += "Retrieval failed to find the relevant ground truth. "
            if row.get('context_precision', 1.0) < 0.7:
                report += "Relevant context was not ranked highly. "
            if row.get('faithfulness', 1.0) < 0.7:
                report += "Answer contains hallucinations not present in the context. "
            if row.get('answer_relevancy', 1.0) < 0.7:
                report += "Answer is not directly addressing the question. "
            report += "\n\n"
            
    report += "## Optimization Recommendations\n"
    report += "1. **Retrieval**: Consider tuning Hybrid search weights (BM25 vs Dense) or RRF parameters if Context Recall/Precision is low.\n"
    report += "2. **Generation**: If Faithfulness is low, try using a more powerful model for generation or restrict the prompt further.\n"
    report += "3. **Chunking**: If Context Precision is low, chunks might be too large or noisy. Consider adjusting chunk size and overlap.\n"
    
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(report)
        
    print(f"✅ Report saved to {report_path}")

if __name__ == "__main__":
    main()
