# Guardrail lifecycle and failure behavior

Each worker slot owns a separate NeMo runtime and event loop. It warms that runtime before claiming work. With retrieval preload enabled, application lifespan waits for all slots to report ready. Import, config-load and runtime-construction spans now identify separate cold costs. Provider keys, question bodies and source excerpts are omitted from those timing events.

The previous configured-primary Lightning path substituted local regular-expression policy when the remote classifier timed out or returned an invalid response. Equivalence had not been demonstrated. The rebuild now returns `unavailable` for primary-classifier timeout, rate limit or malformed response and the worker follows its existing private review route. A valid BLOCK retains the refusal route. Local guard mode remains available when it is deliberately configured as the policy, but no remote outage silently changes an enabled primary policy into a different policy.

Supported identifiers are still masked at intake and provider adapter boundaries. The answer-release, citation, quotation, notification applicability and semantic verification controls remain in place. Status streaming exposes public query projections only. This safety decision can increase reviews during classifier outages; it avoids treating an unproven substitute as equivalent security.

Focused tests cover primary timeout, HTTP 429 and malformed completion behavior. An adversarial labeled comparison of remote and local policies remains necessary before replacing the primary classifier or removing framework checks.
