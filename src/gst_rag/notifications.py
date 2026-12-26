"""Source-reviewed notification clauses and conservative update-check packets.

No legal precedence inference, automatic rate calculation, or answer approval.
"""

import hashlib
import re
from datetime import date
from collections import defaultdict

from .benchmark import allowed, normalize, assemble_context
from .ingestion import read_json
from .notification_identity import GAZETTE_PREFIX, gazette_numbers, references

MONTHS = {name.lower(): i for i, name in enumerate([
    "January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"], 1)}


def notification_key(number):
    match = re.fullmatch(r"(\d{1,3})/(\d{4})", number)
    if not match or int(match[1]) == 0:
        raise ValueError("Expected a Central Tax (Rate) notification number n/yyyy")
    return f"central_tax_rate:{int(match[1])}/{match[2]}"


def explicit_references(text):
    """Series is mandatory: Central Tax and Central Tax (Rate) are different."""
    return references(text)


def english_date(text):
    pattern = r"\b(\d{1,2}\s*(?:st|nd|rd|th)?|first)\s+(?:day\s+of\s+)?(" + "|".join(MONTHS) + r")\s*,?\s*(\d{4})\b"
    matches = re.findall(pattern, text, flags=re.I)
    if len(matches) != 1:
        raise ValueError("Date evidence needs exactly one explicit English calendar date")
    day, month, year = matches[0]
    return date(int(year), MONTHS[month.lower()], 1 if day.lower() == "first" else int(re.match(r"\d+", day)[0])).isoformat()


def source_items(directory):
    from docling_core.types.doc import DoclingDocument
    doc = DoclingDocument.load_from_json(directory / "docling.json")
    items = {}
    for item, _ in doc.iterate_items():
        label = str(getattr(item, "label", ""))
        text = item.export_to_markdown(doc=doc) if label == "table" else getattr(item, "text", "")
        if label == "formula" and not text.strip():
            # Docling can retain a formula in orig while leaving text empty.
            text = getattr(item, "orig", "")
        if label == "table":
            # Preserve cell content/order, omit token-expensive Markdown padding
            # and separator rules. No legal text is summarized or generated.
            rows = [" | ".join(cell.strip() for cell in line.strip().strip("|").split("|")) for line in text.splitlines()
                    if line.strip() and not re.fullmatch(r"[\s|:\-]+", line)]
            text = "\n".join(rows)
        if text.strip() and label not in {"page_header", "page_footer"}:
            items[item.self_ref] = {"source_ref": item.self_ref, "text": text,
                                    "pages": sorted({p.page_no for p in item.prov}), "label": label}
    return items


def reviewed_records(directory, review_path, tokenizer):
    """Fail on stale anchors; retain full selected clause/table, not a summary."""
    review, manifest = read_json(review_path), read_json(directory / "manifest.json")
    if (review.get("review_status") != "source_audited" or review.get("reviewer_type") not in {"assistant", "human"}
            or review.get("source_sha256") != manifest["sha256"] or review.get("document_id") != manifest["document_id"]
            or review.get("docling_sha256") != hashlib.sha256((directory / "docling.json").read_bytes()).hexdigest()
            or manifest["source_type"] != "notification" or manifest["plan_required"] != "plus"):
        raise ValueError("Notification review is unreviewed or belongs to another PDF/parse")
    items = source_items(directory)
    for anchor in review["anchors"].values():
        item = items.get(anchor["source_ref"])
        if not item or anchor["pages"] != item["pages"] or normalize(anchor["quote"]) not in normalize(item["text"]):
            raise ValueError("Notification metadata anchor is not present on its claimed source page")
    key = notification_key(review["number"])
    if key not in explicit_references(review["anchors"]["identity"]["quote"]):
        raise ValueError("Notification identity does not match source evidence")
    for field in ["issued_on", "effective_from"]:
        if english_date(review["anchors"][field]["quote"]) != review[field]:
            raise ValueError("Notification date differs from its explicit source date")
    # The sample contains prospective amendments only; do not silently accept a
    # retrospective amendment through this intentionally limited schema.
    if review["effective_from"] < review["issued_on"]:
        raise ValueError("Retrospective effect needs a separate reviewed policy")
    if notification_key(review["amends"]) not in explicit_references(review["anchors"]["amends"]["quote"]):
        raise ValueError("Amendment target is not supported by its source anchor")
    records = []
    seen = set()
    for clause in review["clauses"]:
        if clause["id"] in seen or not clause["source_refs"] or not clause["topic_id"]:
            raise ValueError("Duplicate/empty notification clause")
        seen.add(clause["id"])
        if not set(clause["source_refs"]) <= set(items):
            raise ValueError("Notification clause points to an unknown source item")
        spans = [dict(anchor) for anchor in review["anchors"].values()]
        spans += [{"source_ref": ref, "pages": items[ref]["pages"], "quote": items[ref]["text"]} for ref in clause["source_refs"]]
        text = "\n\n".join(dict.fromkeys(span["quote"] for span in spans))
        prefix = f"Notification {review['number']} Central Tax (Rate) | issued {review['issued_on']} | effective {review['effective_from']}\n{clause['subject']}\n"
        embedding_text = prefix + text
        tokens = len(tokenizer.encode(embedding_text, add_special_tokens=False))
        if tokens > 512:
            raise ValueError(f"Reviewed notification clause {clause['id']} exceeds 512 tokens; do not truncate conditions")
        records.append({"chunk_id": f"{manifest['document_id']}:notification-v1:{clause['id']}",
            "document_id": manifest["document_id"], "source_type": "notification", "plan_required": "plus",
            "variant": "reviewed_notification_clause", "text": text, "embedding_text": embedding_text,
            "headings": [f"Notification {review['number']} Central Tax (Rate)", clause["subject"]],
            "source_refs": list(dict.fromkeys(s["source_ref"] for s in spans)), "pages": sorted({p for s in spans for p in s["pages"]}),
            "evidence_spans": spans, "token_count": tokens,
            "notification": {"key": key, "issued_on": review["issued_on"], "effective_from": review["effective_from"],
                "effective_to": None, "amends": notification_key(review["amends"]), "topic_id": clause["topic_id"],
                "provisions": clause["provisions"], "operative_change": clause["operative_change"],
                "conditions": "Retained verbatim in full selected clause; not automatically interpreted",
                "exceptions": "No global absence-of-exceptions claim; surrounding instruments may be required",
                "rate_scope": "cgst_only", "supersession_status": "not_established", "chain_complete": False,
                "review_status": "assistant_source_audited_not_admin_approved", "source_url": review["source_url"]}})
    return records


def book_links(book_records, notification_records):
    """Explicit-number candidate links only, not evidence of legal precedence."""
    by_key = {}
    for record in notification_records:
        by_key.setdefault(record["notification"]["key"], record["document_id"])
    return [{"book_document_id": book["document_id"], "book_chunk_id": book["chunk_id"],
             "book_source_type": book["source_type"], "notification_key": key, "notification_document_id": by_key[key],
             "status": "candidate_pending_admin_review", "basis": "explicit_number_and_series_reference"}
            for book in book_records if book["source_type"] in {"firm_book", "icai_book"}
            for key in sorted(explicit_references(book["text"]) & set(by_key))]


def check_updates(records, topic_ids, as_of, plan, links=()):
    """Mandatory separate notification lane: independent of book top-K ranking.

    Caller supplies reviewed topic IDs. Automatic question/topic classification
    and authenticated role lookup are not implemented by this library.
    """
    if plan not in {"plus", "pro"}:
        raise ValueError("Unknown access plan")
    visible = [r for r in records if allowed(r, plan)]
    topics = set(topic_ids)
    candidates = [r for r in visible if r["source_type"] == "notification" and r["notification"]["topic_id"] in topics]
    relevant_links = [link for link in links if link["book_document_id"] in {r["document_id"] for r in visible}
                      and link["notification_document_id"] in {r["document_id"] for r in candidates}]
    if as_of is None:
        return {"status": "clarification_required", "reason": "explicit_as_of_date_required", "candidates": [], "links": relevant_links}
    when = date.fromisoformat(as_of)
    eligible = [r for r in candidates if date.fromisoformat(r["notification"]["issued_on"]) <= when
                and date.fromisoformat(r["notification"]["effective_from"]) <= when]
    future = [r for r in candidates if date.fromisoformat(r["notification"]["issued_on"]) <= when
              and date.fromisoformat(r["notification"]["effective_from"]) > when]
    # Keep ALL matching amendments, not simply the one with the newest issue date.
    eligible.sort(key=lambda r: (r["notification"]["effective_from"], r["chunk_id"]))
    return {"status": "review_required", "reason": "incomplete_amendment_chain_and_unverified_applicability" if eligible else "no_effective_notification_evidence_in_loaded_corpus",
            "as_of": as_of, "candidates": eligible, "published_not_yet_effective": future,
            "links": [link for link in relevant_links if link["notification_document_id"] in {r["document_id"] for r in eligible}],
            "current_law_verified": False}


def public_status(check):
    """No source passages, draft conclusions, internal links, or PDF URLs leak."""
    if check["status"] == "clarification_required":
        return {"status": "clarification_required", "message": "Which transaction date should be checked? Please provide YYYY-MM-DD."}
    return {"status": "pending_review", "message": "This query needs admin review before an answer can be shown."}


def related_amendments(candidates, keys):
    """Follow amendment targets within the already authorised, date-filtered set."""
    children = defaultdict(set)
    for record in candidates:
        meta = record["notification"]
        if meta.get("amends"):
            children[meta["amends"]].add(meta["key"])
    related = set(keys)
    pending = list(keys)
    while pending:
        for child in children.get(pending.pop(), ()):
            if child not in related:
                pending.append(child)
                related.add(child)
    return related


def notification_context(check, question, topic_ids, ranked_books, ranked_notifications=None):
    """Small context-routing heuristic, NEVER a legal applicability decision.

    All checked candidates stay in the private packet. Explicit user topics
    remain mandatory. Known topic terms/numbers and top-book references can
    prioritise topic chains. Without a regulatory signal, preserve book context
    and keep unmatched candidate keys in the review audit.
    """
    candidates = check["candidates"]
    lowered = question.casefold()
    terms = {"renewable_energy": ("renewable", "solar", "photovoltaic", "wind"),
             "pencil_sharpeners": ("pencil sharpener", "pencil sharpeners"),
             "beverage_tariff": ("caffeinated beverage", "caffeinated drink", "non-alcoholic beverage",
                                 "fruit juice-based", "milk-based beverage", "2202")}
    if re.search(r"\bgstr[- ]?3b\b", lowered):
        terms["gstr3b_deadline"] = ("due date", "deadline", "extension", "extended", "last date", "march 2026")
    matched_topics = {r["notification"]["topic_id"] for r in candidates
        if any(re.search(r"\b" + re.escape(term) + r"\b", lowered)
               for term in (r["notification"]["topic_id"].replace("_", " "),
                            *terms.get(r["notification"]["topic_id"], ())))}
    keys = explicit_references(question)
    gazette = {series: gazette_numbers(series, question) for series in GAZETTE_PREFIX}
    for r in candidates:
        key = r["notification"]["key"]
        series, _, number = key.partition(":")
        if series in gazette and number.split("/", 1)[0] in {str(n) for n in gazette[series]}:
            keys.add(key)
    direct = keys.copy()
    top_ids = {r["chunk_id"] for r in ranked_books[:3]}
    keys.update(link["notification_key"] for link in check.get("links", [])
                if link.get("book_chunk_id") in top_ids)
    keys = related_amendments(candidates, keys)
    matched_topics.update(r["notification"]["topic_id"] for r in candidates
                          if r["notification"]["key"] in keys and r["notification"]["topic_id"] != "other_gst")
    if topic_ids:
        selected, strategy = candidates, "explicit_topics"
    elif matched_topics or any(r["notification"]["key"] in keys for r in candidates):
        selected = [r for r in candidates if r["notification"]["topic_id"] in matched_topics or r["notification"]["key"] in keys]
        if direct and not re.search(r"\b(?:compare|across|both|all series)\b", lowered):
            # A shared topic does not make parallel CGST, IGST and UTGST instruments interchangeable.
            series = {key.partition(":")[0] for key in direct}
            selected = [r for r in selected if r["notification"]["key"] in keys
                        or r["notification"]["key"].partition(":")[0] in series]
        strategy = "positive_topic_or_reference_match_pending_review"
    elif ranked_notifications is not None and not keys and not re.search(
            r"\b(?:notifications?|amend\w*|corrigend\w*|revis\w*|updates?|latest|recent\w*|"
            r"changes?\s+(?:in|to)\s+(?:the\s+)?(?:gst|tax|rules?|rates?)|effective|deadlines?|extensions?|supersed\w*|gazette|circular|rules?\s+\d+[a-z]+|"
            r"tariff|heading\s+\d+|(?:cgst|igst|utgst)\s+(?:rates?|rules?|entry))\b", lowered):
        selected, strategy = [], "no_notification_signal_pending_review"
    elif ranked_notifications is None and re.search(r"\b(conceptual|definitions?|meaning|explain|what is|what are|distinction|difference|compare|distinguish)\b", lowered) and not keys:
        selected, strategy = [], "conceptual_no_positive_notification_match_pending_review"
    else:
        selected, strategy = candidates, "unclassified_broad_candidates_pending_review"
    if ranked_notifications is not None and len(selected) > 4 and not topic_ids:
        order = {r["chunk_id"]: i for i, r in enumerate(ranked_notifications)}
        selected = sorted(selected, key=lambda r: (r["notification"]["key"] not in direct,
                                                   r["notification"]["key"] not in keys,
                                                    order.get(r["chunk_id"], len(order))))[:4]
        strategy += "_ranked_shortlist"
        if not keys and not matched_topics:
            # Parallel tax series often describe identical changes.
            series = set()
            for pattern, prefix in ((r"\b(?:cgst|central)\b", "central_tax"),
                                    (r"\b(?:igst|integrated)\b", "integrated_tax"),
                                    (r"\b(?:utgst|union territory)\b", "union_territory_tax")):
                if re.search(pattern, lowered):
                    series.add(prefix)
            if len(series) == 1:
                prefix = next(iter(series))
                specific = [r for r in selected if r["notification"]["key"].startswith(prefix)]
                if re.search(r"\brate\b", lowered):
                    rates = [r for r in specific if "_rate:" in r["notification"]["key"]]
                    specific = rates or specific
                selected = specific or selected
            if (series or re.search(r"\b(?:corrigendum|rule\s+\d+|notification\s+\d+)", lowered)) and len(series) <= 1 and selected and not re.search(r"\b(?:compare|notifications|both series)\b", lowered):
                best = selected[0]["document_id"]
                chain = related_amendments(candidates, {selected[0]["notification"]["key"]})
                selected = [r for r in selected if r["document_id"] == best or r["notification"]["key"] in chain]
    considered = sorted({r["notification"]["key"] for r in candidates})
    selected_keys = sorted({r["notification"]["key"] for r in selected})
    audit = {"strategy": strategy, "considered_keys": considered, "selected_keys": selected_keys,
             "omitted_keys": sorted(set(considered) - set(selected_keys)), "scope_verified": False}
    return {**check, "candidates": selected}, audit


def update_context(check, ranked_books, tokenizer, budget, plan, *, whole_books=False):
    """Reserve complete required notification clauses before book context.

    Never truncate a mandatory notification condition just to fill the budget.
    whole_books opts the app into complete-child packing, skipping oversized
    books instead of cutting a definition. Frozen experiments retain their
    original prefix packing unless explicitly opted in.
    """
    if budget <= 0:
        raise ValueError("Context budget must be positive")
    if check["status"] == "clarification_required":
        return [], 0, "clarification_required"
    required = check["candidates"]
    if any(not allowed(r, plan) for r in required + ranked_books):
        raise ValueError("Update context contains a source disallowed for the plan")
    size = sum(len(tokenizer.encode(r["embedding_text"], add_special_tokens=False)) for r in required)
    if size > budget:
        return [], 0, "notification_evidence_over_budget_requires_review"
    if whole_books:
        context, used, seen = [], 0, set()
        for record in required + ranked_books:
            text = record["embedding_text"]
            identity = hashlib.sha256(text.encode()).hexdigest()
            if identity in seen:
                continue
            tokens = len(tokenizer.encode(text, add_special_tokens=False))
            if tokens > budget - used:
                continue
            context.append({**record, "truncated_for_budget": record.get("truncated_for_budget", False)})
            used += tokens
            seen.add(identity)
        return context, used, "whole_chunks_only_notification_candidates_reserved"
    context, used, _ = assemble_context(required + ranked_books, [], [], tokenizer, budget, "child", plan)
    return context, used, "notification_evidence_reserved"


def qualified_group_covered(group, records):
    """Docling refs restart at #/texts/0 in every PDF: match document identity too."""
    return any(r["document_id"] == a["document_id"]
               and normalize(a["quote"]) in normalize(r.get("embedding_text", r["text"]))
               and any(span["source_ref"] in a["source_refs"] and normalize(a["quote"]) in normalize(span["quote"])
                       for span in r.get("evidence_spans", []))
               for a in group for r in records)
