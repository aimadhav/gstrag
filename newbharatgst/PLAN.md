# BharatGST rebuild plan

The existing application remains the rollback baseline. Rebuild changes are incremental and independently tested. Public answers retain evidence, subscription, PII and review controls. Documentation lives in this folder. Source modules remain in the existing package so the normal launcher continues to work.

## Stage 1 — Recovery and acceptance gates

Record the current Git revision and preserve the dirty working tree before implementation. Read the senior review, map its recommendations to actual code and define measurable acceptance gates. Publish a rebuild branch with checkpoints, without rewriting main or uploading local data or credentials.

## Stage 2 — Retrieval and execution

Implement exact local normalized vector retrieval using existing document embeddings. Keep Pinecone selectable. Preserve top-K per authorized namespace, canonical metadata and notification checks. Add bounded job execution, startup loading, safe snapshot refresh and admission control with tests. Measure local search separately from model and browser latency.

## Stage 3 — Model resilience and delivery

Add provider circuit breaking and bounded capacity without relaxing safety decisions. Apply finite call budgets. Deliver approved status through authenticated progress transport, retain polling recovery, measure user-visible progress and delivery. Never release a private unverified draft.

## Stage 4 — Integration, measurements and release checkpoints

Run access, conversation, notification, concurrency, provider failure and release regression tests. Exercise the normal API/frontend entry points using isolated test data. Record measured limitations and deployment boundaries. Push verified commits to the rebuild branch and document rollback by commit and feature flags. Do not claim a latency target was met without a full workflow measurement.

## Parallel ownership

- Local vector agent owns local_vectors.py and focused tests.
- Resilience agent owns model_resilience.py and focused tests.
- Review agent owns acceptance and requirement documents.
- Main agent owns integration, recovery, runtime tests and Git checkpoints.

## Targets

Warm vector search should remain below 10 ms p95 for the current corpus. Progress should appear immediately after submission. Verified answer delivery has a target below five seconds, dependent on provider draft and verification time. Bounded concurrent work must preserve release/access rules. Multiple application replicas require a shared durable queue/database design before deployment.
