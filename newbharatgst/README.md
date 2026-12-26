# BharatGST rebuild

Start with [the four-stage plan](PLAN.md), [execution log](PROGRESS.md) and [rollback instructions](ROLLBACK.md).

Technical decisions and component tests are documented in [local retrieval](LOCAL_VECTORS.md), [worker concurrency](WORKERS.md), and [model resilience](MODEL_RESILIENCE.md). Additional acceptance and delivery notes are added as the parallel work integrates.

The rebuild uses the existing Python and React entry points. This folder contains the rebuild documentation. Source stays under `src/gst_rag` and `frontend/src` to keep one application and avoid a second divergent implementation.

The deployment boundary is currently one backend process per SQLite queue with bounded concurrent jobs. The project must not be described as horizontally scalable until claim leases and multi-instance ownership are implemented and verified. Measured local retrieval latency does not establish full answer latency. The five-second answer target remains subject to generation and independent verification measurements.
