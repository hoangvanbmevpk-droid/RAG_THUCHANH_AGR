import streamlit as st
import pandas as pd
import os
import plotly.express as px

st.set_page_config(page_title="RAG Evaluation Dashboard", layout="wide")

st.title("📊 RAG Pipeline Evaluation Dashboard")
st.markdown("Visualizing the results of Ragas metrics computation.")

DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'eval', 'evaluation_results.csv')

if not os.path.exists(DATA_PATH):
    st.error(f"Could not find evaluation results at {DATA_PATH}")
    st.stop()

# Load Data
df = pd.read_csv(DATA_PATH)

# Calculate means
metrics = ['context_precision', 'context_recall', 'faithfulness', 'answer_relevancy']
means = {}
for m in metrics:
    if m in df.columns:
        # Fill NaN with 0 for display, or ignore
        val = df[m].mean()
        means[m] = round(val, 4) if pd.notna(val) else 0.0

st.subheader("📈 Overall Metrics")
col1, col2, col3, col4 = st.columns(4)
col1.metric("Context Precision", means.get('context_precision', 'N/A'))
col2.metric("Context Recall", means.get('context_recall', 'N/A'))
col3.metric("Faithfulness", means.get('faithfulness', 'N/A'))
col4.metric("Answer Relevancy", means.get('answer_relevancy', 'N/A'))

st.divider()

st.subheader("🔍 Detailed Question-Answer Analysis")
# Let user select a question to see details
selected_q = st.selectbox("Select a question to view details:", df['user_input'].tolist())
row = df[df['user_input'] == selected_q].iloc[0]

with st.expander("Show Data Details", expanded=True):
    st.markdown("**Ground Truth:**")
    st.info(row.get('reference', 'N/A'))
    
    st.markdown("**Generated Answer:**")
    st.success(row.get('response', 'N/A'))
    
    st.markdown("**Retrieved Contexts:**")
    contexts = eval(row.get('retrieved_contexts', '[]')) if isinstance(row.get('retrieved_contexts'), str) else row.get('retrieved_contexts')
    for i, ctx in enumerate(contexts):
        st.caption(f"Context {i+1}:")
        st.write(ctx)

st.divider()

st.subheader("📊 Score Distribution")
# Display a bar chart for the selected question
scores = {
    'Metric': metrics,
    'Score': [row.get(m, 0.0) for m in metrics]
}
score_df = pd.DataFrame(scores)
fig = px.bar(score_df, x='Metric', y='Score', title="Scores for Selected Question", range_y=[0, 1])
st.plotly_chart(fig, use_container_width=True)

st.subheader("Raw Data Table")
st.dataframe(df, use_container_width=True)
