# DeepSeek primary with thinking disabled

The user explicitly selected `deepseek-v4.1-flash` and supplied the provider control `chat_template_kwargs.thinking=false`. That model is now the configured and default IndieRouter primary. Gemini remains the availability fallback. Existing subscription, firm-content export, citation and release checks are retained.

The app uses Python Requests rather than the OpenAI SDK. The SDK's `extra_body` contents therefore become top-level JSON fields in the HTTP body. Both draft and verification requests send the following fields.

```json
{
  "model": "deepseek-v4.1-flash",
  "chat_template_kwargs": {"thinking": false}
}
```

HTTP timing events are labeled `http.deepseek.chat` for this model. GLM remains selectable for rollback and retains its GLM labels. The existing `test-glm.ps1` command still runs the selected request payload; its historical filename does not select the model. The local replay payload now specifies DeepSeek and thinking false.

## Live verification

One real request used the saved six-passage RAG replay with the full prompt and response schema. It returned HTTP 200 in **4.794 seconds**, finish reason `stop`, **3,415 prompt tokens**, **927 completion tokens**, **zero reasoning tokens**, **3,918 visible characters** and zero reasoning characters. Raw output and metrics remain local in `tmp/deepseek-thinking-off-response.json` and `tmp/deepseek-thinking-off-metrics.json`.

This verifies that the provider honored the setting for that request. It is a draft-call timing, not an end-to-end latency, legal-correctness result or production percentile. The replay was reconstructed with cached local retrieval and without remote reranking, as described in the preceding curl export documentation.

Transport tests verify the model and thinking control for both generate and verify. Existing generation regression tests exercise schema, citations, quotations, privacy and delivery gates. A new backend process is required for a running application to load the changed source and local environment.
