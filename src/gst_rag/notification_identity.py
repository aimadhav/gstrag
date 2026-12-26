"""Central-government notification series and their distinct legal identities."""
import re
from typing import Literal

NotificationSeries = Literal["central_tax", "central_tax_rate", "integrated_tax_rate", "union_territory_tax_rate",
                             "gazette_order", "gazette_rule"]
NotificationTopic = Literal["renewable_energy", "pencil_sharpeners", "other_gst", "gstr3b_deadline", "beverage_tariff"]
PUBLICATION_MAX_SOURCES = 50
SERIES = {
    "central_tax": "Central Tax",
    "central_tax_rate": "Central Tax (Rate)",
    "integrated_tax_rate": "Integrated Tax (Rate)",
    "union_territory_tax_rate": "Union Territory Tax (Rate)",
    "gazette_order": "Gazette statutory order",
    "gazette_rule": "Gazette statutory rule",
}
RATE_SCOPE = {
    "central_tax": "not_a_rate",
    "central_tax_rate": "cgst_only",
    "integrated_tax_rate": "igst_only",
    "union_territory_tax_rate": "utgst_only",
    "gazette_order": "not_a_rate",
    "gazette_rule": "not_a_rate",
}
KEY_PATTERN = rf"^({'|'.join(SERIES)}):([1-9][0-9]{{0,3}})/([0-9]{{4}})$"
GAZETTE_PREFIX = {"gazette_order": "S.O.", "gazette_rule": "G.S.R."}
_GAZETTE = {series: re.compile(r"\b" + r"\s*\.\s*".join(prefix.rstrip(".").split("."))
                              + r"\s*\.\s*(\d{1,4})\s*\(\s*E\s*\)", re.I)
            for series, prefix in GAZETTE_PREFIX.items()}
_REFERENCE = re.compile(
    r"\b(\d{1,3})\s*/\s*(\d{4})(?:\s*\]\s*\d{0,2})?\s*[-–—]?\s*"
    r"(Central\s+Tax(?:\s*\(\s*Rate\s*\))?|(?:Integrated|Union\s+Territory)\s+Tax\s*\(\s*Rate\s*\))",
    re.I,
)
_SERIES_FIRST = re.compile(
    r"\b(Central\s+Tax(?:\s*\(\s*Rate\s*\))?|(?:Integrated|Union\s+Territory)\s+Tax\s*\(\s*Rate\s*\))"
    r"\s*(?:notification\s*)?(?:no\.?\s*)?[-:–—]?\s*(\d{1,3})\s*/\s*(\d{4})\b", re.I)
_SERIES_BY_LABEL = {re.sub(r"\s+", "", label.lower()): series for series, label in SERIES.items()}


def references(text):
    matches = _REFERENCE.findall(text)
    matches.extend((n, year, label) for label, n, year in _SERIES_FIRST.findall(text))
    return {f"{_SERIES_BY_LABEL[''.join(label.lower().split())]}:{int(n)}/{year}"
            for n, year, label in matches if int(n)}


def gazette_numbers(series, text):
    return {int(n) for n in _GAZETTE[series].findall(text)}


def notification_title(series, number, year):
    if series in GAZETTE_PREFIX:
        return f"{GAZETTE_PREFIX[series]} {number}(E) · {year}"
    return f"Notification {number}/{year} · {SERIES[series]}"
