"""Local identifier masking before persistence and every external text boundary.

Format recognition, not identity validation. Do not retain a reversible mapping.
"""
import re
import unicodedata

_SEP = r'[\s\-._\u200b\u200c\u200d\ufeff]*'

def _identifier(parts):
    return re.compile(r'(?<![A-Za-z0-9])' + _SEP.join(parts) + r'(?![A-Za-z0-9])', re.I)

GSTIN = _identifier([r'\d', r'\d'] + [r'[A-Z]'] * 5 + [r'\d'] * 4 + [r'[A-Z]'] + [r'[A-Z0-9]'] * 3)
PAN = _identifier([r'[A-Z]'] * 5 + [r'\d'] * 4 + [r'[A-Z]'])
AADHAAR = re.compile(r'(?<![A-Za-z0-9])(?:[2-9]\d{3}[ -]?\d{4}[ -]?\d{4})(?![A-Za-z0-9])')
EMAIL = re.compile(r'(?<![\w.+-])[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}(?![\w-]|\.[\w.-])')
PHONE = re.compile(r'(?<![A-Za-z0-9])(?:\+?91[ -]?)?[6-9]\d{4}[ -]?\d{5}(?![A-Za-z0-9])')


def redact_sensitive(text):
    if not isinstance(text, str):
        raise TypeError('Expected text')
    # Work on a normalized detection view only if it reveals an identifier.
    normalized = unicodedata.normalize('NFKC', text)
    result = normalized
    for pattern, replacement in [(GSTIN, '[GSTIN_REDACTED]'), (PAN, '[PAN_REDACTED]'),
                                  (AADHAAR, '[AADHAAR_REDACTED]'), (EMAIL, '[EMAIL_REDACTED]'),
                                  (PHONE, '[PHONE_REDACTED]')]:
        result = pattern.sub(replacement, result)
    return result if result != normalized else text


def sanitize_payload(value):
    """Mask text values recursively; never inspect/log credentials in headers."""
    if isinstance(value, str):
        return redact_sensitive(value)
    if isinstance(value, dict):
        identity_keys = {'id', 'user_id', 'conversation_id', 'parent_query_id', 'document_id', 'chunk_id',
                         'corpus_id', 'sha256', 'source_sha256', 'stage_sha256', 'content_sha256'}
        return {key: item if key in identity_keys else sanitize_payload(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [sanitize_payload(item) for item in value]
    return value


def require_sanitized(value):
    if sanitize_payload(value) != value:
        raise ValueError('sensitive_identifier_at_provider_boundary')
