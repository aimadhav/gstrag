"""Choose supporting clauses inside an already access-filtered hybrid search."""
import re
from collections import Counter
from datetime import datetime, timedelta


def _terms(text):
    return set(re.findall(r"[a-z0-9]+", text.lower())) - set(
        "a an and are as at be by do does for from gst how i if in is it of on or should that the this to what when which with".split())


def companion_clauses(question, books, pool):
    """Join explanations back to provisions and examples in the leading chapters."""
    q = question.lower()
    words = _terms(q)
    terms = set(words)
    for pattern, expansion in (
        (r"\brebates?\b", "discount"), (r"\bbuyer\b", "recipient"),
        (r"\bexpenses?\b", "expenses"), (r"\bpart(?:ial)?\b", "extent"),
        (r"\bcover\w*", "covered"), (r"\btcs\b", "tax source"),
        (r"\bmarketplace\b", "operator commerce"),
    ):
        if re.search(pattern, q):
            terms.update(expansion.split())
    if not books:
        return []
    docs = Counter(r["document_id"] for r in books[:8])
    dates = []
    for match in re.findall(r"\b\d{1,2} [a-z]+ \d{4}\b", q):
        try:
            dates.append(datetime.strptime(match, "%d %B %Y"))
        except ValueError:
            pass
    candidates = {}
    forms = set(re.findall(r"\bgstr[- ]?\d+[a-z]?\b", q))
    for r in pool:
        if r["document_id"] not in docs and "aggregate turnover" not in q:
            continue
        heading = " ".join(r["headings"]).lower()
        body = r["text"].lower()
        if "aggregate turnover" in q and re.search(r"aggregate turnover\W+means\b", body):
            candidates["legal_definition"] = (1, r)
        if r["document_id"] not in docs:
            continue
        overlap = terms & _terms(body)
        kind = None
        if "concept of " in heading and re.search(r"\b(why|concept|meaning|purpose)\b", q):
            if heading.split("concept of ")[-1].strip(" .") in q:
                kind = "concept"
        if re.match(r"^(?:\d+\.\s*)?(?:value of taxable supply|time of supply of (?:goods|services))\b", heading):
            if ("value" in words and ("discount" in overlap or {"liable", "pay"} <= overlap)
                    and "value of taxable supply" in heading):
                kind = "provision"
            if ({"payment", "extent", "covered"} <= overlap and "time of supply" in heading
                    and any(w in heading for w in ("service", "goods") if w in q)):
                kind = "provision"
        if {"order", "payment"} <= overlap and "collect" in words and "collect" in heading:
            kind = "obligation"
        if "payment" in words and "collect" in words and re.search(
                r"collect.{0,80}at the time of payment", body):
            kind = "timing"
        if "principal" in words and "supply" in words:
            if re.search(r"insur\w*|pack\w*|transport\w*", q) and r["source_type"] == "icai_book":
                if "principal supply" in body and "insurance" in body:
                    kind = "illustration"
                elif "composite supply means" in body:
                    kind = "meaning"
            if "principal supply" in heading and "principal supply" in q and "means" in body:
                kind = "definition"
            if "principal supply" in q and "taxability of" in heading and "composite supply" in heading:
                kind = "classification"
            if "highest" in words and "taxability of" in heading and "mixed supply" in heading:
                kind = "alternative"
        if "icai" in words and "statutory provisions" in body and r["headings"] and books[0]["headings"][:1] == r["headings"][:1]:
            kind = "statute"
        if "partly" in words and "price" in words and "sole consideration" in heading and "rule" in body:
            kind = "valuation"
        if "aggregate turnover" in q and "composition" in q:
            if "aggregate turnover" in heading and "threshold" in heading:
                kind = "threshold"
            elif "composition levy" in heading and "aggregate turnover" in body:
                kind = "turnover"
        if "composition" in q and re.search(r"disqualif|ineligib", q):
            if "ineligibility" in heading and "composition" in heading:
                kind = "exclusion"
            if "can't opt" in heading:
                kind = "restriction"
            if "composition levy" in heading and "shall be eligible to opt" in body and "ineligibility" not in heading:
                kind = "condition"
            if "example" in heading and "not leviable" in body and "composition" in body:
                kind = "example"
            if "restriction" in body and "removed" in body and "composition" in body:
                kind = "amendment"
            if "who is engaged" in body and "supply of services" in body and "w.e.f." in heading:
                kind = "services"
        # Match common paraphrases to legal headings, then retain the main explanation.
        if "payment" in words and "tcs" in words and "order" not in words:
            if "requirement to collect" in heading:
                kind = "obligation"
            if "collecting tcs" in heading:
                kind = "basis"
        if "statement" in words and re.search(r"\b(compar\w*|match\w*)\b", q):
            if "matching" in heading and "details" in heading:
                kind = "matching"
            if "statements" in heading and "operator" in overlap:
                kind = "reporting"
        if "valuation" in words and "related" in words and "valuation" in heading and "related person" in body and "proviso" in body:
            kind = "exception"
        if "refund" in words and re.search(r"hold back|withhold\w*", q) and "withheld" in body and "sanction" in heading:
            kind = "withholding"
        if "separately" in words and re.search(r"pric\w*|consideration", q) and "separate consideration" in body:
            kind = "pricing"
        if len(forms) > 1 and all(f in re.sub(r"-\s+", "-", body) for f in forms):
            if "taxpayers" in overlap and " = " in body:
                kind = "forms"
            elif "sequence" in words and "required" in body and "declared in annual return" in heading:
                kind = "dependency"
        if "refund" in words and "credit" in words and re.search(r"\b(unused|unutili[sz]ed)\b", q):
            if "clarification" in heading and re.search(r"prohibiting refund of unutili[sz]ed", body):
                kind = "restriction"
        if "annual return" in q and "outward" in words and "exempt" in words:
            if "reporting required" in heading and "exempted supply" in body[:100]:
                kind = "reporting"
            if "annual return" in body and "outward" in body and "framework" in heading:
                kind = "form_structure"
            if "exempted" in body and "separately report" in body and "non-gst" in body and "notes" in heading:
                kind = "form_notes"
        for date in dates:
            if len(overlap) >= 3 and date.year > 1:
                if (date - timedelta(days=1)).strftime("%d.%m.%Y") in heading:
                    kind = "prior_period"
                elif date.strftime("%d.%m.%Y") in heading:
                    kind = "effective_period"
        if kind:
            score = len(overlap) + docs[r["document_id"]]
            if kind not in candidates or candidates[kind][0] < score:
                candidates[kind] = score, r
    return [r for _, r in candidates.values()][:6]


def focused_books(question, books, pool, selection, reranking=None):
    if not books:
        return []
    if selection["selected_keys"] and re.search(
            r"\b(?:notification\w*|corrigendum|amendment|tariff|(?:cgst|igst|utgst)\s+(?:rules?|entry|rates?)\b|rule\s+\d+[a-z]|g\.s\.r\.|s\.o\.)", question, re.I
    ) and not re.search(r"\b(?:book|chapter|compare|conflict|override|icai)\b", question, re.I):
        return []
    q = question.lower()
    if "icai" in q and not re.search(r"\b(compare|firm|both|opinion)\b", q):
        icai = [r for r in books if r["source_type"] == "icai_book"]
        if icai:
            books = icai
            pool = [r for r in pool if r["source_type"] == "icai_book"]
    extra = companion_clauses(question, books, pool)
    # Preserve the best explanation and allow more context for multi-part queries.
    order = [books[0], *extra, *books[1:]]
    unique = {r["chunk_id"]: r for r in order}
    if extra:
        width = 2
        if "valuation" in q and "related" in _terms(q):
            width = 8  # Multiple valuation methods can apply to related parties.
        elif "tcs" in q and "order" not in q:
            width = 6  # Allow collection, reporting and credit evidence.
        if width == 2:
            # Keep a second explanation only if it belongs to a supporting chapter.
            chapters = {r["document_id"] for r in extra}
            order = [books[0], *extra, *(r for r in books[1:] if r["document_id"] in chapters)]
            unique = {r["chunk_id"]: r for r in order}
        return list(unique.values())[:len(extra) + width]
    scores = [r["score"] for r in (reranking or {}).get("top_chunks", [])]
    if (len(scores) >= 2 and scores[0] - scores[1] >= 0.29
            and not re.search(r"\b(?:compare|both|across|versus|vs)\b", q)):
        books = [r for r in books if r["document_id"] == books[0]["document_id"]]
        unique = {r["chunk_id"]: r for r in books}
    # Complete short tables split into child chunks, including continuation rows.
    table = next((r for r in books[:3] if " = " in r["text"] and r["headings"]), books[0])
    headings = table["headings"]
    same = [r for r in pool if r["document_id"] == table["document_id"]
            and headings and r["headings"] == headings]
    # Generic headings such as "Example" recur throughout unrelated sections.
    if (1 < len(same) <= 5 and len(headings[-1].split()) >= 3
            and any(" = " in r["text"] for r in same)):
        return list({r["chunk_id"]: r for r in [books[0], *same, *books[1:]]}.values())[:8]
    # Keep extra context for ambiguous rankings and questions about forms/tables.
    sharp = len(scores) >= 3 and scores[0] - scores[2] >= 0.3
    limit = 3 if sharp and not re.search(r"\b(table|gstr|pan|both|registration|registrations)\b", q) else 8
    picked = list(unique.values())[:limit]
    # Avoid isolated low-ranked chapters when the leading sources agree.
    core = {r["document_id"] for r in picked[:2]}
    return [r for r in picked if r["document_id"] in core]

