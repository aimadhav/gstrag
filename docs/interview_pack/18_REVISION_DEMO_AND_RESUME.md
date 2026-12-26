# Revision, demo and resume guide

## Five-minute demo

1. State the corpus boundary and show the home screen. Name which mode is running if you use labelled preview.
2. Ask a known conceptual question. Show waiting state, final source/page references and follow up using a referent.
3. Show an exceptional review path with a clearly labelled test case. Switch to admin, inspect evidence and explain approval or clarification.
4. Point to the RRF function and the original-to-repaired parent diagram or example. Quote a measured result with its denominator and scope.
5. Explain one next experiment and the pending hosted state. Have a screenshot/local fixture available if credentials or a network call fail.

## Resume bullets to adapt

- Built a GST document assistant using Docling, FastAPI, React, Jina, Pinecone and Gemini, with plan-scoped retrieval, citation checks and asynchronous admin review.
- Compared three chunking strategies using source-span retrieval labels, diagnosed publisher-specific parsing failures and preserved a frozen held-out coverage comparison.
- Implemented BM25 and dense fusion with RRF, bounded reranking and a separate notification applicability lane. Added regression tests for access, stale snapshots and evidence handling.
- Integrated local identifier masking and NeMo rules, an off-path RAGAS runner and metadata-only Langfuse instrumentation.

## Rehearse separately for each role

| Role | Lead with | Show one hard follow-up |
|---|---|---|
| GenAI/ML | Controlled ingestion and retrieval evaluation | Why a perfect held-out coverage result can hide an easy dataset |
| Backend | Durable states, revisions and current permissions | Downgrade after retrieval or a crash after external generation |
| Full-stack | Public/private query projections and asynchronous UI | How a pending draft stays hidden across refresh and polling |

Before a demo verify the right local application owns the expected port, protect logs and credentials, and use the source-appropriate account. If a provider is unavailable, show the explicit unavailable path or use the labelled preview and saved test evidence. Leave nondeterministic live timings framed as observations. Practise drawing the system in 90 seconds and explaining three failure stories without reading the screen.
