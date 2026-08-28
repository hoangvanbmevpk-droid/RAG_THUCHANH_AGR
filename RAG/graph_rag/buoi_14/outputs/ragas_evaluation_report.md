# Ragas Evaluation Report

**Date:** 2026-08-20 16:40:01

## Average Metrics
| Metric | Average Score |
|--------|---------------|
| context_precision | nan |
| context_recall | nan |
| faithfulness | nan |
| answer_relevancy | nan |

## Analysis of Low-Scoring Questions
The following questions scored less than 0.7 on at least one metric:

All questions scored >= 0.7 on all metrics. Great job!
## Optimization Recommendations
1. **Retrieval**: Consider tuning Hybrid search weights (BM25 vs Dense) or RRF parameters if Context Recall/Precision is low.
2. **Generation**: If Faithfulness is low, try using a more powerful model for generation or restrict the prompt further.
3. **Chunking**: If Context Precision is low, chunks might be too large or noisy. Consider adjusting chunk size and overlap.
