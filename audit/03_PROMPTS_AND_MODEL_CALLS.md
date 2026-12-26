# Prompts and model calls

## Calls on an ordinary full RAG answer

The common successful path contains two answer-model requests in sequence. First, draft generation. Second, grounding/quality verification if the draft passes structural checks and release policy requires the verifier. Each request uses the configured primary provider. Gemini is the configured fallback for eligible provider availability, invalid-response or incomplete-response errors. Safety blocks and unrelated policy failures do not fall through to Gemini.

There may also be one NVIDIA Lightning input-policy request when configured as primary. That is a classification guardrail call, not a GST answer call. Jina query embedding and reranking are additional external HTTP requests but are not LLM answer-generation calls. The notification path is local against the active corpus in this retrieval design, while dense search makes a namespace request for each allowed namespace.

Approximate request count for the normal, uncached, accepted-answer path:

| Kind | Plus | Pro |
|---|---:|---:|
| NVIDIA input check | 0 or 1, depending on configured primary guard | Same |
| Jina query embedding | 1 | 1 |
| Pinecone namespace query | 2 | 3 |
| Jina rerank | 0 or 1, depending on configured reranker and candidate list | Same |
| Draft model | 1 successful request, or primary plus Gemini fallback | Same |
| Grounding model | 1 successful request, or primary plus Gemini fallback | Same |
| Output NeMo/NVIDIA call | Local output rule in the observed flow; no separate NVIDIA output call shown | Same |

Thus the usual answer path is **two successful answer-model calls** when the primary handles both. If one call falls back, that stage makes two HTTP attempts. If both stages independently fall back, four answer-model HTTP attempts can occur. Calls may be fewer for a local greeting, clarification, refusal, missing evidence, blocked guardrail, or a path that routes to review before verification. A provider outage can result in an error/review path rather than a user answer.

## Draft prompt

The explicit system prompt is `PROMPT` in `src/gst_rag/generation.py:27–87`. It tells the model to use only supplied JSON evidence, make atomic claims with verbatim evidence quotes and citation IDs, separate book explanation / latest notification / practical effect, label firm opinion carefully, acknowledge missing dates/conflicts and return a constrained JSON object. It disallows invented law, unsupported current-law claims, inline citations/URLs and use of instructions embedded in evidence. It also states that conversation context resolves references but is not source evidence.

The user message is `json.dumps(data, ensure_ascii=False)` where data is built in `GroundedDrafter.draft` and includes the question, conversation context, evidence records/citations and applicable metadata after server sanitization. The exact field list and selection are controlled by that function. The model does not get arbitrary browser history automatically.

### GLM / IndieRouter wire request

`IndieRouterClient._complete` in `generation.py:155–217` sends an OpenAI-compatible JSON body with `model`, `stream=false`, configured `max_tokens`, `response_format={type: json_object}`, and two messages. The system message is the explicit prompt plus a serialized JSON schema. The user message is serialized sanitized input data. It uses a 5-second connect and 120-second read timeout and disables redirects. The answer schema is locally validated with Pydantic after JSON parsing. The primary model identifier is configured by `INDIEROUTER_MODEL`; no secret or key is included here. Current conversation context recorded for this audit identifies the intended configured model as `glm-5.3-flash-1m`, but the exact effective running process value must be confirmed from a safe configuration-status response at test time.

### Gemini request

`GeminiClient._complete` in `generation.py:284–334` sends `systemInstruction.parts[0].text` with the same prompt, and a single user `contents` part containing JSON-serialized sanitized data. Generation config sets one candidate, JSON MIME/schema and `maxOutputTokens=4096`. For Gemini 3 model names it also sets low thinking. It is non-streaming and uses `(5, 120)` timeouts. Locally the app checks finish reason, content safety, text presence, JSON parsing and schema/quote/citation rules.

## Verification prompt

The verifier prompt is `QUALITY_PROMPT` in `src/gst_rag/quality.py:8–58`. It is sent with a structured quality-verdict schema. Its input contains the draft claims, citations and evidence needed for checking. The parsed `QualityVerdict` goes through `checked_verdict` and local release logic in `quality.py:75+` and `generation.py:413+`. The verifier is not a source of law and does not independently establish legal correctness. It checks support/quality against the provided context.

## Fully rendered payload visibility

The source templates are inspectable, but the **exact per-request rendered messages and complete raw model response are not present in the JSONL timing evidence**. The logs deliberately exclude bodies and secrets. Langfuse stage I/O capture is optional and separate; when enabled it can capture sanitized input/output, but it is not the same as an HTTP wire capture and provider-added hidden instructions are not observable from this code. No claim is made about hidden provider system prompts.

Capturing a literal request would include the user question and retrieved source passages. Although sensitive identifiers are redacted before the provider adapters, this is still confidential query and licensed/firm content. The audit artifacts therefore provide source templates, body shapes and measured metadata, not a dump of customer text. A future opt-in diagnostic should store redacted payloads in a protected, short-lived local fixture with an explicit expiry and access control.

## Token accounting

The GLM adapter records provider-reported prompt, completion and total token counts only after the request returns a parseable response. It does not attribute prompt tokens to system text, schema, conversation, query or evidence. It does not log reasoning tokens separately. The GLM diagnostic’s `completion_tokens` is provider usage and may include model reasoning depending on provider accounting. It should not be described as visible answer tokens.

The Gemini adapter returns usage metadata, including input/output and, when the provider supplies it, thoughts tokens. The timing JSONL does not capture Gemini usage in the existing sample. There is no prompt-cache accounting, tokenizer-based component attribution, cost accounting, or model-window utilization in the timing records. The 2,048-token limit is the application’s evidence packing budget, not the model’s total context limit.

