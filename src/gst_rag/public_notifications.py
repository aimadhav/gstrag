"""Minimal researcher catalogue from the active corpus, never private staging."""
from datetime import date
import re

from .store import StateError
from .notification_identity import KEY_PATTERN, notification_title


def notification_catalog(corpus):
    rows = {}
    for record in corpus.records:
        if record["source_type"] != "notification" or record.get("eligible_for_retrieval") is False:
            continue
        if corpus.sources[record["document_id"]].get("archived"):
            continue
        try:
            metadata = record["notification"]
            key = metadata["key"]
            match = re.fullmatch(KEY_PATTERN, key)
            if not match:
                raise ValueError()
            issued = date.fromisoformat(metadata["issued_on"]).isoformat()
            effective = date.fromisoformat(metadata["effective_from"]).isoformat()
            row = {"key": key, "title": notification_title(match[1], match[2], match[3]),
                   "issued_on": issued, "effective_from": effective}
            if key in rows and rows[key] != row:
                raise StateError(409, "notification_catalog_conflict")
            rows[key] = row
        except (KeyError, TypeError, ValueError):
            raise StateError(503, "notification_catalog_unavailable") from None
    return sorted(rows.values(), key=lambda r: (r["issued_on"], r["key"]), reverse=True)
