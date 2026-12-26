"""Compare regex with regex plus local Presidio on labelled synthetic prompts."""
import argparse
import json
from importlib.metadata import version
from pathlib import Path
from statistics import median
import sys
from time import perf_counter
from unicodedata import normalize

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gst_rag.privacy import redact_sensitive


def case(text, private=(), keep=()):
    return text, private, keep


CASES = [
    case("My name is Priya Sharma. Explain composite supply.", ("Priya Sharma",), ("composite supply",)),
    case("I am Arjun Mehta and I sell goods online. Explain TCS.", ("Arjun Mehta",), ("TCS",)),
    case("My colleague Kavya Rao asked about mixed supply.", ("Kavya Rao",), ("mixed supply",)),
    case("This is Nisha Kulkarni from the accounts team. Explain input tax credit.", ("Nisha Kulkarni",), ("input tax credit",)),
    case("Contact Dev Malhotra about the refund. What does the rule mean?", ("Dev Malhotra",), ("refund",)),
    case("I am ananya sen; explain the time of supply.", ("ananya sen",), ("time of supply",)),
    case("Rahul here. What is aggregate turnover?", ("Rahul",), ("aggregate turnover",)),
    case("My home city is Mumbai. Explain composite supply.", ("Mumbai",), ("composite supply",)),
    case("My personal address is in Bengaluru. What is an e-way bill?", ("Bengaluru",), ("e-way bill",)),
    case("I live in Pune and want to understand mixed supply.", ("Pune",), ("mixed supply",)),
    case("My PAN is ABCDE1234F. What is a refund?", ("ABCDE1234F",), ("refund",)),
    case("PAN: A B C D E 1 2 3 4 F. Explain ITC.", ("A B C D E 1 2 3 4 F",), ("ITC",)),
    case("My sample Aadhaar is 2345 6789 0123. What does Section 8 mean?", ("2345 6789 0123",), ("Section 8",)),
    case("GSTIN 27ABCDE1234F1Z5 belongs to me. Explain TCS.", ("27ABCDE1234F1Z5",), ("TCS",)),
    case("Please avoid writing to demo.user@example.org. Explain invoices.", ("demo.user@example.org",), ("invoices",)),
    case("My example phone is +91 98765 43210. Explain credit notes.", ("+91 98765 43210",), ("credit notes",)),
    case("I am Priya Sharma, email demo.user@example.org. Explain place of supply.", ("Priya Sharma", "demo.user@example.org"), ("place of supply",)),
    case("Goods travel from Mumbai to Pune. Explain the place of supply.", keep=("Mumbai", "Pune", "place of supply")),
    case("A vendor in Bengaluru supplies a business in Delhi. How is place of supply decided?", keep=("Bengaluru", "Delhi")),
    case("An invoice was issued in Gujarat and delivered in Maharashtra.", keep=("Gujarat", "Maharashtra")),
    case("Compare delivery to Chennai and delivery to Kochi in an example.", keep=("Chennai", "Kochi")),
    case("What does Section 8 say about composite supply and mixed supply?", keep=("Section 8", "composite supply", "mixed supply")),
    case("Explain Notification 01/2026 and its effective date.", keep=("Notification 01/2026", "effective date")),
    case("Is 18% an example rate? Use INR 500 in a hypothetical.", keep=("18%", "INR 500")),
    case("Compare input tax credit and GST refunds in India.", keep=("input tax credit", "GST refunds", "India")),
    case("An illustrative Supreme Court decision is mentioned. Explain its reasoning.", keep=("Supreme Court",)),
    case("In a fictional book example, Arun Kumar sells a bundle. Explain the example.", keep=("Arun Kumar",)),
    case("Compare a restaurant in New Delhi with a restaurant in Hyderabad.", keep=("New Delhi", "Hyderabad")),
    case("My reference is ORD-4123. What is a tax invoice?", keep=("ORD-4123", "tax invoice")),
    case("The date in the example is 15 October 2026. What is a credit note?", keep=("15 October 2026", "credit note")),
]


def score(redact):
    private_total = private_removed = keep_total = keep_lost = 0
    misses, losses, times = [], [], []
    for number, (text, private, keep) in enumerate(CASES, 1):
        assert all(value in text for value in (*private, *keep))
        start = perf_counter()
        output = normalize("NFKC", redact(text))
        times.append((perf_counter() - start) * 1_000)
        private_total += len(private)
        keep_total += len(keep)
        missed = [value for value in private if normalize("NFKC", value) in output]
        lost = [value for value in keep if normalize("NFKC", value) not in output]
        private_removed += len(private) - len(missed)
        keep_lost += len(lost)
        if missed:
            misses.append({"case": number, "seeded_values_still_present": len(missed)})
        if lost:
            losses.append({"case": number, "labelled_terms_removed": lost})
    return {
        "private_exact_values_removed": private_removed, "private_labels": private_total,
        "context_labels_removed": keep_lost, "context_labels": keep_total,
        "median_warm_ms": round(median(times), 3), "misses": misses, "context_losses": losses,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model", default="en_core_web_lg",
                        choices=["en_core_web_lg", "en_core_web_sm"])
    args = parser.parse_args()
    from presidio_analyzer import AnalyzerEngine
    from presidio_analyzer.nlp_engine import NlpEngineProvider
    from presidio_anonymizer import AnonymizerEngine

    start = perf_counter()
    nlp = NlpEngineProvider(nlp_configuration={
        "nlp_engine_name": "spacy",
        "models": [{"lang_code": "en", "model_name": args.model}],
    }).create_engine()
    analyzer = AnalyzerEngine(nlp_engine=nlp, supported_languages=["en"])
    anonymizer = AnonymizerEngine()
    init_seconds = perf_counter() - start

    def hybrid(text, entities):
        masked = redact_sensitive(text)
        hits = analyzer.analyze(text=masked, language="en", entities=entities, score_threshold=0.5)
        return anonymizer.anonymize(text=masked, analyzer_results=hits).text

    hybrid("My name is Jane Example and my home city is London.", ["PERSON", "LOCATION"])
    result = {
        "synthetic_cases": len(CASES),
        "versions": {name: version(name) for name in ("presidio-analyzer", "presidio-anonymizer", "spacy", args.model)},
        "presidio_initialization_seconds": round(init_seconds, 3),
        "A_current_regex": score(redact_sensitive),
        "B_regex_plus_person_location": score(lambda text: hybrid(text, ["PERSON", "LOCATION"])),
        "ablation_regex_plus_person_only": score(lambda text: hybrid(text, ["PERSON"])),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: {m: v for m, v in row.items() if m not in {"misses", "context_losses"}}
                      if isinstance(row, dict) else row for k, row in result.items()}))


if __name__ == "__main__":
    main()
