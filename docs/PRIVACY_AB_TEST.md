# Offline privacy A/B test

Run November 21, 2026 on 30 synthetic GST prompts. The benchmark labels 18 private values that should be removed and 44 context strings that should survive. These are occurrence counts, including values repeated across separate cases. The check detects whether the exact seeded value survives after Unicode normalization. It does not establish that every fragment was removed or measure all unlabelled text changes.

| Variant | Private values removed | Useful context strings removed | Median warm call |
|---|---:|---:|---:|
| A — current regex | 5 of 18 | 0 of 44 | 0.021 ms |
| B — current regex plus Presidio person and location detection | 14 of 18 | 10 of 44 | 11.318 ms |
| Diagnostic — current regex plus Presidio person only | 11 of 18 | 1 of 44 | 9.783 ms |

B catches some private names and home cities. It also removed location names from place-of-supply examples and an example person's name. Person-only reduced that over-masking but still missed some names and all three labelled home-city values. Both sample emails followed by a sentence-ending period remained visible in every tested variant because the comparison only added person/location recognizers. This points to a narrow regression case in the current email rule before adding broader detection. These results provide no production recall estimate.

Presidio ran directly in a separate local environment. Its analyzer and anonymizer were version 2.2.366. spaCy 3.8.18 used `en_core_web_sm` 3.8.0 because the larger official model download did not complete. Model setup took 1.269 seconds in this run. Measured calls exclude setup and do not include NeMo wrapper overhead. No real user data was used and the live privacy filter was left unchanged. [NVIDIA's Presidio integration guide](https://docs.nvidia.com/nemo/guardrails/latest/configure-guardrails/guardrail-catalog/third-party/presidio)

Reproduce in a separate environment with the two Presidio packages and the spaCy pipeline installed:

```powershell
python scripts/benchmark_privacy_ab.py --model en_core_web_sm --output data/app/privacy-ab/result.json
```
