"""Bounded, opt-in request-isolation experiment. Fictional evidence only.

Captures the adapter's actual request without networking, then varies its output
format/schema. Never changes the production adapter, key, model, index or users.
At most six generation requests, no retries; never runs in unit-test discovery.
"""

import argparse
import copy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import time

from dotenv import load_dotenv
import requests

from gst_rag.auth import Settings
from gst_rag.generation import GeminiClient, GeneratedAnswer, GenerationError, validate_answer
from gst_rag.ingestion import write_json
from live_gemini_smoke import FIXTURE

ROOT = Path(__file__).resolve().parents[1]


class Capture:
    def post(self, url, **kwargs):
        self.url, self.body = url, kwargs["json"]
        raise requests.ConnectionError("Capture only; no network")


def inline_refs(schema):
    definitions = schema.get("$defs", {})
    def visit(node):
        if isinstance(node, list):
            return [visit(item) for item in node]
        if not isinstance(node, dict):
            return node
        if "$ref" in node:
            ref = node["$ref"]
            if not ref.startswith("#/$defs/"):
                raise ValueError("Unexpected schema reference")
            return visit(copy.deepcopy(definitions[ref.split("/")[-1]]))
        return {key: visit(value) for key, value in node.items() if key != "$defs"}
    return visit(schema)


def strip_keywords(schema, keywords):
    if isinstance(schema, list):
        return [strip_keywords(item, keywords) for item in schema]
    if isinstance(schema, dict):
        return {key: strip_keywords(value, keywords) for key, value in schema.items() if key not in keywords}
    return schema


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--array-bounds", action="store_true", help="Second isolation pass: vary array bounds only.")
    args = parser.parse_args()
    load_dotenv(ROOT / ".env", override=False)
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    model = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
    result = {"model": model, "actual_corpus_exported": False, "production_adapter_changed": False,
              "maximum_generation_requests": 6, "phase": "array_bounds" if args.array_bounds else "envelope_and_schema", "probes": []}
    if not key:
        raise SystemExit("Gemini key missing; no request made")
    settings = Settings(ROOT, ROOT / "tmp/unused-diagnostic.sqlite3", "diagnostic-only-signing-secret-" * 2,
                        gemini_key=key, gemini_model=model, worker_enabled=False, gemini_allow_firm_content=False)
    capture = Capture()
    evidence = {"citation_id": "S1", "source_type": "icai_book", "excerpt": FIXTURE, "truncated_for_budget": False}
    data = {"question": "For this technical smoke test, summarise the fictional training bundle in the supplied note. This is not actual GST law.",
            "as_of": None, "topic_ids": [], "current_law_verified": False, "evidence": [evidence]}
    try:
        GeminiClient(settings, capture).generate(data)
    except GenerationError:
        pass
    base = capture.body
    # Preserve the original failure experiment even after the adapter is fixed.
    base["generationConfig"]["responseFormat"]["text"]["schema"] = GeneratedAnswer.model_json_schema()
    original_schema = base["generationConfig"]["responseFormat"]["text"]["schema"]
    session = requests.Session()

    def probe(name, body, full_schema=False):
        if len(result["probes"]) >= 6:
            raise RuntimeError("Diagnostic request cap reached")
        row = {"name": name, "request_sha256": hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()}
        result["probes"].append(row)
        started = time.monotonic()
        try:
            response = session.post(capture.url, json=body, headers={"x-goog-api-key": key, "Content-Type": "application/json"},
                                    timeout=(5, 45), allow_redirects=False)
            row["http_status"] = response.status_code
            payload = response.json()
            if response.status_code == 200:
                candidates = payload.get("candidates", [])
                row["finish_reasons"] = [c.get("finishReason") for c in candidates]
                row["usage"] = {k: v for k, v in payload.get("usageMetadata", {}).items()
                                if k in {"promptTokenCount", "candidatesTokenCount", "totalTokenCount", "thoughtsTokenCount"}
                                and type(v) is int and v >= 0}
                if full_schema:
                    try:
                        text = "".join(p["text"] for p in candidates[0]["content"]["parts"] if not p.get("thought"))
                        parsed = json.loads(text)
                        validated = validate_answer(parsed, {"S1": evidence})
                        row["unchanged_local_validator"] = "accepted"
                        row["answer_status"] = validated.status
                    except (GenerationError, KeyError, IndexError, TypeError, ValueError):
                        row["unchanged_local_validator"] = "rejected"
            else:
                error = payload.get("error", {})
                row["google_status"] = error.get("status") if error.get("status") in {
                    "INVALID_ARGUMENT", "NOT_FOUND", "RESOURCE_EXHAUSTED", "UNAUTHENTICATED", "PERMISSION_DENIED", "UNAVAILABLE"} else "other"
                safe = str(error.get("message", "")).replace(key, "[REDACTED]")
                safe = re.sub(r"AIza[A-Za-z0-9_-]{20,}", "[REDACTED]", safe)
                row["fictional_probe_error_summary"] = re.sub(r"https?://\S+", "[URL]", safe)[:1000]
        except requests.RequestException as error:
            row["network_error"] = type(error).__name__
        finally:
            row["seconds"] = round(time.monotonic() - started, 3)
        print(json.dumps(row), flush=True)
        return row

    def formatted(schema):
        body = copy.deepcopy(base)
        body["generationConfig"]["responseFormat"]["text"]["schema"] = schema
        return body

    def run_probes():
        if args.array_bounds:
            no_max = strip_keywords(original_schema, {"maxItems"})
            first = probe("original_schema_without_maxItems_only", formatted(no_max), True)
            if first.get("http_status") == 200:
                def capped(node, limit):
                    if isinstance(node, list):
                        return [capped(item, limit) for item in node]
                    if isinstance(node, dict):
                        return {key: min(value, limit) if key == "maxItems" else capped(value, limit) for key, value in node.items()}
                    return node
                probe("original_schema_all_maxItems_capped_at_two", formatted(capped(original_schema, 2)), True)
                evidence_two = copy.deepcopy(original_schema)
                evidence_two["$defs"]["Claim"]["properties"]["evidence"]["maxItems"] = 2
                probe("original_schema_only_evidence_maxItems_six_to_two", formatted(evidence_two), True)
                outer_two = copy.deepcopy(original_schema)
                for field in ["book_explanation", "latest_notification", "practical_effect"]:
                    outer_two["properties"][field]["maxItems"] = 2
                probe("original_schema_only_three_claim_arrays_capped_at_two", formatted(outer_two), True)
            else:
                structural = strip_keywords(inline_refs(original_schema), {"title", "additionalProperties", "minLength", "maxLength", "pattern", "minItems", "maxItems"})
                probe("inlined_structural_schema_without_all_constraints", formatted(structural), True)
                all_bounds = strip_keywords(original_schema, {"minItems", "maxItems"})
                probe("original_schema_without_both_array_bounds", formatted(all_bounds), True)
            return
        plain = copy.deepcopy(base)
        plain["generationConfig"].pop("responseFormat")
        first = probe("same_request_without_response_format", plain)
        if first.get("http_status") != 200:
            minimal = {"contents": [{"role": "user", "parts": [{"text": "Reply with OK."}]}],
                       "generationConfig": {"maxOutputTokens": 256}}
            probe("minimal_plain_text", minimal)
            return
        simple = {"type": "object", "properties": {"status": {"type": "string"}}, "required": ["status"]}
        second = probe("response_format_simple_schema", formatted(simple))
        if second.get("http_status") != 200:
            legacy = copy.deepcopy(base)
            legacy["generationConfig"].pop("responseFormat")
            legacy["generationConfig"].update(responseMimeType="application/json", responseJsonSchema=original_schema)
            probe("legacy_envelope_identical_full_schema", legacy, True)
            return
        original = probe("response_format_original_schema", base, True)
        if original.get("http_status") == 200:
            return
        expanded = inline_refs(original_schema)
        expanded_result = probe("same_schema_with_refs_inlined", formatted(expanded), True)
        if expanded_result.get("http_status") == 200:
            # Keep the original definitions but stop referencing them: controls
            # for definitions' presence versus the actual reference resolution.
            with_defs = copy.deepcopy(expanded)
            with_defs["$defs"] = original_schema["$defs"]
            probe("inlined_schema_with_unused_original_defs", formatted(with_defs), True)
            return
        no_strings = strip_keywords(expanded, {"minLength", "maxLength", "pattern"})
        strings_result = probe("inlined_without_string_constraints", formatted(no_strings), True)
        if strings_result.get("http_status") == 200:
            probe("inlined_without_patterns_only", formatted(strip_keywords(expanded, {"pattern"})), True)
        else:
            probe("inlined_without_additional_properties", formatted(strip_keywords(expanded, {"additionalProperties"})), True)

    try:
        run_probes()
    finally:
        destination = ROOT / "data/app/generation" / ("request_diagnosis_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ") + ".json")
        write_json(destination, result)
        print("Report:", destination.relative_to(ROOT).as_posix(), flush=True)


if __name__ == "__main__":
    main()
