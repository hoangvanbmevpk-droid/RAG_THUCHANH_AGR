import pandas as pd

df = pd.read_csv('data/processed/chunks_secure.csv', encoding='utf-8-sig', dtype={'document_id': str})
hr_chunks = df[df['allowed_roles'].str.contains('HR') & ~df['allowed_roles'].str.contains('Guest') & ~df['allowed_roles'].str.contains('Risk_Manager')]
print("Số lượng chunk NOI_BO_NHAN_SU:", len(hr_chunks))
for idx, r in hr_chunks.head(10).iterrows():
    print(f"chunk_id: {r['chunk_id']} | doc_id: {r['document_id']} | so_ky_hieu: {r['so_ky_hieu']} | article: {r['article']}")
    print("Text:", r['text'].replace('\n', ' ')[:100])
    print("-" * 50)
