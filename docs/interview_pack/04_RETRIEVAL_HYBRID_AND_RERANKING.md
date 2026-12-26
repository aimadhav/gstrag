# Retrieval, hybrid search and reranking

BM25 ranks using term matches, relative term rarity and length normalization. Dense search embeds a question and passages into a shared space so paraphrases can match. Both candidate sets use the current server-side plan. Jina produces vectors, and Pinecone searches the configured namespaces. The local canonical corpus supplies the passage after the hit is validated. This keeps hosted scores and metadata from substituting for approved evidence.

For a fictional query containing an exact reference, lexical rank 1 can rescue a passage absent from dense results. In this implementation each matching branch contributes `1/(60 + rank)`, starting at rank 1. Rank 2 in both branches contributes about 0.03226, while rank 1 in one contributes about 0.01639. Duplicate hits in one branch vote once. Ties break by best branch rank and chunk ID. RRF scores express order. They cannot establish the chance of a correct answer.

Hybrid allows up to 24 book candidates per branch after restrictions and global dense capping. Fusion keeps at most 24 unique candidates. The optional Jina reranker compares query and passage jointly on the bounded pool. It cannot rescue passages missing from that pool. Its outage can fall back to validated fused order. Dense search failure follows the retrieval error path. The notification date/applicability lane remains separate from book ranking and takes part in budgeted context construction.

`hybrid` selects Pinecone for the dense branch and `hybrid_jina` selects local cosine. Keyword-only `bm25` is a useful baseline. Docling HybridChunker forms passages and RRF hybrid search ranks passages. Each can be changed independently.

The one documented live hybrid retrieval took 2.969 seconds and packed six ICAI citations in 1,975 context tokens. A new labelled ablation is needed for quality uplift. See [the hybrid implementation and smoke](90_project_notes/BACKEND_15_HYBRID_RETRIEVAL.md) and [Pinecone parity checks](90_project_notes/BACKEND_02_PINECONE.md).

## Practice questions

### Q021 Why Jina embeddings rather than another hosted or local model?

**Answer.** Jina was the selected provider and became the consistent representation used in the controlled experiments and application. Its task-specific query/passage workflow was made explicit, with a 1,024-dimensional vector contract in the Pinecone adapter. I have not benchmarked it against OpenAI, BGE or every alternative. A local model may better fit privacy or offline constraints; a hosted API reduces model-serving work but adds network, quota and source-permission considerations.

**If pressed.** Which experiment would justify changing the embedding model rather than the chunker?

### Q022 Why cosine similarity, and what does normalization do?

**Answer.** Cosine compares vector direction. For vectors a and b it is dot(a,b) divided by their norms; after nonzero L2 normalization, their dot product equals cosine similarity. The local baseline uses normalized exact ranking so hosted search can be compared against a clear reference. Normalization does not make scores probabilities or guarantee semantic relevance. Mixing incompatible embedding models, tasks or dimensions invalidates that comparison even if both return numeric arrays.

**If pressed.** What should happen if the provider returns a zero vector or a nonfinite value?

### Q023 Why cache embeddings and what belongs in the key?

**Answer.** Reusing unchanged embeddings avoids repeated API work in experiments and indexing. The key includes model, task and text, so the same words under different tasks do not silently share vectors. Text is masked before new outbound embedding work. A model replacement or privacy transformation can invalidate assumptions behind an old cache; older caches were not bulk-rewritten. Caching saves repeated computation but can hide cold-path costs in a benchmark if that is not reported.

**If pressed.** Why is an embedding cache unrelated to a provider's discounted prompt cache?

### Q024 What if the embedding model changes behind the same name?

**Answer.** The current snapshot binds the declared model, dimension, task and corpus content, but it cannot prove a hosted provider never changes behavior under an unchanged identifier. A migration should create versioned vectors, test parity/quality, verify fetch-back and switch the active snapshot after review. Do not mix old passages and new query vectors casually. I would preserve a local baseline and evaluate a new version before activation rather than treating the model name as a complete reproducibility guarantee.

**If pressed.** How would you roll back if a new embedding version reduced exact-reference recall?

### Q025 Why Pinecone at this small scale?

**Answer.** Exact local cosine search is sufficient for 149 records and was useful in the experiment. Pinecone demonstrates managed vector search, source namespaces and an application integration with explicit metadata checks. It is not justified by a large-data requirement in this demo. It also introduces a service dependency, network latency and operational costs. I would choose local search for offline experiments or pgvector if an existing relational platform made vector operations easier to own.

**If pressed.** Which requirements would make pgvector preferable without changing the user-visible behavior?

### Q026 Do namespaces enforce Plus and Pro?

**Answer.** Namespaces partition records, but the backend enforces the user's entitlement. Plus searches ICAI and notification namespaces; Pro adds the firm-book namespace. The current database plan determines the allowed set before search, hydration, reranking and generation. Returned IDs and metadata are checked against the local source snapshot. A researcher cannot pass an extra namespace in the request. Namespaces are source partitions in this design, not separate accounts or cryptographic access control. [R3]

**If pressed.** Why is filtering unauthorized results only after reranking too late?

### Q027 What does the corpus fingerprint protect against?

**Answer.** An old vector must not be silently attached to replacement source text with the same convenient chunk label. The snapshot fingerprint binds source bundle, declared embedding setup and schema; vector IDs also bind the snapshot and chunk identity. Query filters and local validation reject mismatches before hydration. This helps prevent stale vectors, wrong source types and unknown IDs from becoming citations. It does not prove that all required documents were published or that legal content is current.

**If pressed.** Why should metadata validation still run when the vector service is trusted infrastructure?

### Q028 Did hosted search match exact local search?

**Answer.** The recorded development comparison matched the top-ten sets in 12 of 12 cases, but order matched in 10 of 12 and strict numeric score parity failed. Complete evidence remained available on the seven labelled notification-related cases. I describe that as evidence preservation on the tested set, not identical computation or general parity. Approximate retrieval, score representation and tie behavior are reasons to inspect differences, not reasons to silently weaken the comparison until it passes.

**If pressed.** What extra evaluation would be needed before claiming a latency or recall advantage?

### Q029 What does reranking add after vector retrieval?

**Answer.** Vector retrieval produces candidates efficiently; the reranker compares the question with the candidate text to improve ordering. The current app reranks only already-permitted book candidates and keeps notification checking separate. It caps the book input at 24 and retains up to eight; actual namespace limits can produce fewer candidates. It does not search the whole corpus again or prove answer confidence. I have verified the integration, not a measured relevance gain.

**If pressed.** What happens if the correct exception never entered the candidate set?

### Q030 How does reranking fail safely?

**Answer.** The adapter validates result count, unique in-range indexes and finite scores. Its cache key binds model, question, ordered texts and requested count, and cached indexes map to the current permitted candidates. Failure falls back to the prior vector order with private audit metadata. This preserves answer availability without exposing another plan's saved records. It does not excuse missing evidence; downstream grounding and routing still decide whether a substantive reply can be released.

**If pressed.** Why are invalid indexes more serious than a merely disappointing relevance score?

### Q031 Why not refuse whenever the top reranker score is low?

**Answer.** A reranker score is not automatically a calibrated probability of having a correct answer. Thresholds can vary across models, query types and candidate sets, and a high score cannot establish current law. The current system uses source/quality checks and risk routing rather than a made-up score cutoff. A future abstention threshold should be calibrated on labelled answerable and unanswerable cases, measuring false answers and unnecessary refusals separately.

**If pressed.** Which errors become more common as you raise the refusal threshold?

### Q032 How does the application implement hybrid retrieval?

**Answer.** It searches permitted books with BM25 and local or hosted dense search, then merges ranks with RRF. A candidate receives 1/(60 + rank) per branch that found it. The fused candidate set can pass through Jina reranking, followed by context packing with an independent notification check. The exact-reference test and one live provider smoke demonstrate execution. A fresh labelled comparison would establish any quality gain.

**If pressed.** Which budgets would you hold fixed during an ablation?
