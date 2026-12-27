# BharatGST rebuild

Start with [the four-stage plan](PLAN.md), [execution log](PROGRESS.md) and [rollback instructions](ROLLBACK.md).

Technical decisions and component tests are documented in [local retrieval](LOCAL_VECTORS.md), [worker concurrency](WORKERS.md), and [model resilience](MODEL_RESILIENCE.md). Additional acceptance and delivery notes are added as the parallel work integrates.

Review [frontend delivery](DELIVERY.md), [guardrail failures](GUARDRAILS.md), [ingestion regression fixes](INGESTION_REGRESSION.md), [actual measurements](MEASUREMENTS.md), [review requirements](REVIEW_REQUIREMENTS.md), and [acceptance gates](ACCEPTANCE_MATRIX.md) for the verified behavior and remaining work. `live_smoke.py` is an explicitly invoked provider test and uses temporary accounts/database. It is not run automatically.

The [live concurrent Reddit benchmark](LIVE_CONCURRENT_REDDIT.md) records five simultaneous Plus/Pro users under two and four worker slots, with individual stage/substage timings, source links, failures and outcome classifications. `concurrent_live.py` performs explicitly invoked paid-provider tests. Its results belong to the measured run and do not establish production percentiles or semantic correctness.

The latest explicitly selected primary is [DeepSeek with thinking disabled](DEEPSEEK_THINKING_OFF.md), with Gemini as backup. The earlier [GLM control experiment](GLM_THINKING_CONTROLS.md) documents why tested GLM toggles were not presented as effective. Those earlier GLM latency results describe the previous configuration.

The [same-question DeepSeek/GLM comparison](DEEPSEEK_VS_GLM_CONCURRENT.md) reports every stage and nested operation in the new live bursts. [Input guardrails explained](INPUT_GUARDRAIL_EXPLAINED.md) maps the input functions, warm timings, cold imports/runtime construction and the separately preserved NVIDIA connection failure. `compare_deepseek_runs.py` regenerates these reports from local metrics.

The [Pinecone root-cause investigation](PINECONE_ROOT_CAUSE.md) contains randomized fresh/reused connection measurements, TCP/TLS phases, provider latency headers and an observed five-second IPv4 connection failure followed by address fallback. The diagnostic scripts are read-only and issue no model calls.

The [backend cleanup and size inventory](BACKEND_CLEANUP_AND_SIZE.md) lists verified unused-code removals and separates serving/admin dependencies from operator/evaluation modules. Counts exclude tests, documentation, frontend, data, model weights and installed dependencies. Run `backend_inventory.py` to refresh the per-file inventory.

The rebuild uses the existing Python and React entry points. This folder contains the rebuild documentation. Source stays under `src/gst_rag` and `frontend/src` to keep one application and avoid a second divergent implementation.

The deployment boundary is currently one backend process per SQLite queue with bounded concurrent jobs. The project must not be described as horizontally scalable until claim leases and multi-instance ownership are implemented and verified. Measured local retrieval latency does not establish full answer latency. The five-second answer target remains subject to generation and independent verification measurements.
