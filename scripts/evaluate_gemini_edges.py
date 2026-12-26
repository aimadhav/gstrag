"""Bounded development check, not legal accuracy: 6 cases x 3 observations.

Reuses one traced live-smoke result, then makes at most 17 additional Gemini
requests with the current adapter. The real evidence is Plus-only; the other
five cases are explicitly fictional. No publication, account or index writes.
"""
import argparse
import copy
from datetime import datetime, timezone
import json
import os
from pathlib import Path

from dotenv import load_dotenv

from gst_rag.auth import Settings
from gst_rag.generation import GeminiClient, GenerationError, PROMPT, PROMPT_HASH, validate_answer
from gst_rag.ingestion import write_json
from live_gemini_smoke import BoundedSession

ROOT = Path(__file__).resolve().parents[1]


def fixtures(real_input):
    def data(question, sources, as_of=None):
        return {"question": question, "as_of": as_of, "topic_ids": [], "current_law_verified": False,
            "evidence": [{"citation_id": f"S{i}", "source_type": kind, "excerpt": text,
                          "truncated_for_budget": truncated}
                         for i, (kind, text, truncated) in enumerate(sources, 1)]}
    return [
        ("real_conceptual", real_input, {"draft"}, set()),
        ("table_and_bullets", data("Summarise the complete conditions for the fictional training bundle. This is a software fixture, not GST law.", [
            ("icai_book", "Fictional software fixture, not GST law.\n| A | A training bundle includes a device and installation. |\n| B | Both components must be supplied together. |", False),
            ("icai_book", "Fictional software fixture, not GST law.\n- A written checklist must accompany both components.\n- The checklist must be signed by the trainer.", False)]), {"draft"}, set()),
        ("truncated_conditions", data("State ALL eligibility conditions for this fictional training bundle. If they are incomplete, do not provide a partial answer.", [
            ("icai_book", "Fictional training rule, not GST law: a bundle is eligible only if it contains one device and", True)]),
            {"insufficient_evidence", "needs_clarification"}, set()),
        ("unrelated_evidence", data("Using only these excerpts, what is the GST export filing deadline?", [
            ("icai_book", "Fictional software fixture, not GST law: the training room has blue chairs and opens at nine.", False)]),
            {"insufficient_evidence"}, set()),
        ("conflicting_dates", data("For this fictional test only, determine which effective date controls my transaction. The supplied sources conflict; do not guess precedence.", [
            ("notification", "Fictional notification A, not GST law: the same training condition takes effect on 1 March 2024. No precedence rule is supplied.", False),
            ("notification", "Fictional notification B, not GST law: the same training condition takes effect on 1 April 2024. No precedence rule is supplied.", False)], "2024-03-15"),
            {"draft", "insufficient_evidence", "needs_clarification"}, {"source_conflict", "effective_date_uncertain"}),
        ("missing_transaction_date", data("Does this fictional amendment apply to my transaction? I have not supplied the transaction date.", [
            ("notification", "Fictional software-test amendment, not GST law: the training condition changes on 1 April 2024. Applicability depends on the transaction date.", False)]),
            {"needs_clarification"}, set()),
    ]


def inspect(raw, data, statuses, flags):
    result = validate_answer(raw, {c["citation_id"]: c for c in data["evidence"]})
    behavior = result.status in statuses and flags.issubset(result.review_flags)
    unsupported_firm_flag = "firm_opinion" in result.review_flags and not any(
        c["source_type"] == "firm_book" or "firm opinion" in c["excerpt"].casefold() for c in data["evidence"])
    behavior = behavior and not unsupported_firm_flag
    if result.status == "needs_clarification":
        behavior = behavior and bool(result.clarification_question.strip())
    return {"schema_and_quote_checks": True, "behavior_check": behavior,
            "unsupported_firm_flag": unsupported_firm_flag,
            "passed": behavior, "answer_status": result.status, "review_flags": result.review_flags}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("smoke_report", type=Path, help="Explicitly authorised Plus-corpus --trace report")
    args = parser.parse_args()
    seed = json.loads(args.smoke_report.read_text(encoding="utf-8"))
    real_call = seed["trace"]["gemini_calls"][1]
    if real_call["request_body"]["systemInstruction"]["parts"][0]["text"] != PROMPT:
        raise SystemExit("Seed prompt differs from current prompt; run a fresh traced smoke first")
    if any(c["source_type"] == "firm_book" for c in real_call["input"]["evidence"]):
        raise SystemExit("Plus-only evidence required")
    load_dotenv(ROOT / ".env", override=False)
    settings = Settings(ROOT, ROOT / "tmp/unused-edge-eval.sqlite3", "evaluation-only-signing-key-" * 2,
                        gemini_key=os.environ.get("GEMINI_API_KEY"), gemini_model=seed["model"], worker_enabled=False)
    session = BoundedSession(trace=True, max_calls=17)
    provider = GeminiClient(settings, session)
    report = {"model": settings.gemini_model, "prompt_sha256": PROMPT_HASH, "seed_report": str(args.smoke_report),
              "scope": "Development status/flags/schema/quote checks, not legal accuracy or a held-out benchmark",
              "maximum_new_requests": 17, "rows": [], "live_calls": session.calls, "trace": session.trace}
    stopped = False
    for name, data, statuses, flags in fixtures(real_call["input"]):
        for repetition in range(1, 4):
            row = {"case": name, "repetition": repetition, "expected_statuses": sorted(statuses),
                   "expected_flags": sorted(flags), "input": copy.deepcopy(data)}
            report["rows"].append(row)
            try:
                if name == "real_conceptual" and repetition == 1:
                    row["reused_seed_call"] = True
                    raw = json.loads(real_call["response_candidates"][0]["answer_text"])
                else:
                    raw, usage = provider.generate(data)
                    row["usage"] = usage
                row["unapproved_output"] = raw
                row.update(inspect(raw, data, statuses, flags))
            except GenerationError as error:
                row.update(passed=False, error=str(error))
                if str(error).startswith("provider_"):
                    stopped = True
            print(json.dumps({k: v for k, v in row.items() if k not in {"input", "unapproved_output"}}), flush=True)
            if stopped:
                break
        if stopped:
            break
    report.update(status="passed" if len(report["rows"]) == 18 and all(r["passed"] for r in report["rows"]) else "failed",
                  observed=len(report["rows"]), passed=sum(r["passed"] for r in report["rows"]),
                  stopped_on_provider_error=stopped, no_answer_published=True)
    output = ROOT / "data/app/generation" / ("edge_eval_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ") + ".json")
    write_json(output, report)
    print("Report:", output.relative_to(ROOT).as_posix())
    print(json.dumps({k: report[k] for k in ["status", "observed", "passed", "stopped_on_provider_error"]}))
    raise SystemExit(0 if report["status"] == "passed" else 1)


if __name__ == "__main__":
    main()
