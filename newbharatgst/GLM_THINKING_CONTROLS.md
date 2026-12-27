# GLM thinking-control verification

The user requested reasoning disabled for `glm-5.3-flash-1m` on IndieRouter. Three control formats were tested on the actual configured endpoint. Only metadata was printed. Returned reasoning text was not displayed.

| Control | HTTP | Completion tokens | Reasoning tokens | Observed result |
|---|---:|---:|---:|---|
| `chat_template_kwargs.enable_thinking=false`, tiny JSON prompt | 200 | 48 | 41 | Reasoning continued |
| `thinking.type=disabled`, tiny JSON prompt after one connection-timeout retry | 200 | 85 | 78 | Reasoning continued |
| `chat_template_kwargs.thinking=false`, tiny JSON prompt | 200 | 44 | 37 | Reasoning continued |
| `chat_template_kwargs.enable_thinking=false`, full saved RAG replay | 200 | 20000 | 20000 | 48.333 seconds, finish length, no final visible answer |

The controls were accepted but did not produce zero reasoning on this hosted endpoint. This does not establish that every possible provider-specific control is unsupported. It establishes that the tested controls cannot be presented as working. IndieRouter's generic docs and other-model examples do not confirm a GLM-specific disable contract.

The ineffective production flag was removed after testing. Model selection, validation and fallback policy were preserved. The local curl payload was restored to its prior request format. No claim is made that GLM reasoning has been disabled. A verified provider-supported setting or an explicitly selected model that supports non-thinking output is required before claiming completion.

References examined include [IndieRouter documentation](https://indierouter.ai/docs/), [their model catalogue](https://indierouter.ai/models/), and [Z.AI's GLM-5 API example](https://docs.z.ai/guides/llm/glm-5). Controls documented for another provider or another model are hypotheses to test, not guarantees for this endpoint.
