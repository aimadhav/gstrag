"""Conservative, local query routing. Conversation is never legal evidence."""
from dataclasses import dataclass
import re


@dataclass(frozen=True)
class QueryRoute:
    kind: str
    query: str
    clarification: str | None = None


CLARIFY = "Which provision or GST topic are you referring to? Please name it in your question."
REFERENCE = re.compile(r"\b(it|its|they|their|them|that|those|this|these|above|former|latter)\b", re.I)
CORRECTION = re.compile(r"^(?:actually|correction|i meant|i mean|sorry|instead)\b", re.I)
FOLLOWUP = re.compile(r"^(?:and\b|what about\b|how about\b|what (?:are|is|were) (?:its|their|the (?:exceptions|conditions|rules))\b|(?:are|is|does|do|can|would) (?:it|they|that|this|those|these)\b|(?:its|their)\b)", re.I)
MULTIPLE_TOPICS = re.compile(r'\b(?:or|versus|vs|compare|difference between)\b|\b(?:composite and mixed|goods and services|cgst and igst)\b', re.I)


def route_question(question, history):
    """Use only the nearest user turn for explicit references; fail closed on ambiguity."""
    q = question.strip()
    previous = [t['text'].strip() for t in history if t.get('role') == 'user' and t.get('text', '').strip()]
    if not previous:
        unresolved = re.search(r'\b(?:it|its|they|their|them)\b', q, re.I) or re.fullmatch(
            r'what (?:conditions|exceptions|rules|requirements|rates) (?:apply|are there)\s*[?!.]?', q, re.I)
        return QueryRoute('ambiguous', q, CLARIFY) if unresolved else QueryRoute('standalone', q)
    prior = previous[-1]
    if (history and history[-1].get('role') == 'assistant' and history[-1].get('text') == CLARIFY
            and re.fullmatch(r'[\w -]{2,80}[.!]?', q) and not re.search(r'\b(?:it|that|this|or)\b', q, re.I)):
        topic = q.strip(' .!')
        if re.search(r'\b(?:it|its|they|their|them)\b', prior, re.I):
            resolved = re.sub(r'\bits\b', topic + "'s", prior, count=1, flags=re.I)
            resolved = re.sub(r'\b(?:it|they|them)\b', topic, resolved, count=1, flags=re.I)
            resolved = re.sub(r'\btheir\b', topic + "'s", resolved, count=1, flags=re.I)
            return QueryRoute('clarified', resolved)
    if re.fullmatch(r'what (?:conditions|exceptions|rules|requirements|rates) (?:apply|are there)\s*[?!.]?', q, re.I):
        if REFERENCE.search(prior) or MULTIPLE_TOPICS.search(prior):
            return QueryRoute('ambiguous', q, CLARIFY)
        return QueryRoute('followup', f'Previous question for reference: {prior}\nCurrent question: {q}')
    # Elliptical prompts naming a new subject need no earlier topic.
    if re.match(r'^(?:and\s+)?(?:what about|how about)\s+', q, re.I):
        subject = re.sub(r'^(?:and\s+)?(?:what about|how about)\s+', '', q, flags=re.I).strip(' ?.!')
        if subject and not REFERENCE.search(subject) and not re.fullmatch(
                r'(?:the\s+)?(?:exceptions?|conditions?|rules?|rates?|examples?|timing|requirements?|limits?|eligibility|penalt(?:y|ies)|deadlines?|taxability)', subject, re.I):
            return QueryRoute('standalone', q)
    correction = CORRECTION.match(q)
    if correction:
        # Explicit replacement is safe only when the old text occurs exactly once.
        replacement = re.search(r'\bnot\s+(.+?)[,.!?]?$' , q, re.I)
        new = re.sub(r'^(?:actually|correction|i meant|i mean|sorry|instead)[,: ]*', '', q, flags=re.I)
        # Replace a named fact only when its previous value is unambiguous.
        fact = re.fullmatch(r'(turnover|aggregate turnover|date|taxable value|contract value)\s+(?:is|was)\s+(.+?)\s*[.!?]?', new, re.I)
        if fact:
            field, value = fact.groups()
            pattern = re.compile(r'\b' + re.escape(field) + r'\s+(?:is|was)\s+[^,;?]+', re.I)
            matches = list(pattern.finditer(prior))
            if len(matches) == 1:
                m = matches[0]
                return QueryRoute('correction', prior[:m.start()] + field + ' is ' + value + prior[m.end():])
        if replacement:
            old = replacement.group(1).strip(' ,.!?')
            new = new[:new.lower().rfind(' not ')].strip(' ,.!?')
            matches = list(re.finditer(r'\b' + re.escape(old) + r'\b', prior, re.I)) if old else []
            if new and len(matches) == 1:
                m = matches[0]
                return QueryRoute('correction', prior[:m.start()] + new + prior[m.end():])
        if re.match(r'^(?:what|when|how|why|which|can|does|is|are)\b', new, re.I):
            return QueryRoute('correction', new)
        return QueryRoute('ambiguous', q, CLARIFY)
    if FOLLOWUP.search(q) and (REFERENCE.search(q) or re.match(r'^(?:and|what about|how about)\b', q, re.I)
                               or re.match(r'^what (?:are|is) the (?:exceptions|conditions|rules)\s*[?!.]?$', q, re.I)):
        # A prior unresolved reference or multiple alternatives cannot be safely resolved.
        if REFERENCE.search(prior) or MULTIPLE_TOPICS.search(prior):
            return QueryRoute('ambiguous', q, CLARIFY)
        return QueryRoute('followup', f'Previous question for reference: {prior}\nCurrent question: {q}')
    if REFERENCE.search(q) and re.match(r'^(?:what|how|when|why|does|is|are|can)\b', q, re.I):
        # Demonstratives may name a subject explicitly, e.g. "this supply of services".
        if re.search(r'\b(?:it|its|they|their|them)\b', q, re.I):
            return QueryRoute('ambiguous', q, CLARIFY)
    return QueryRoute('standalone', q)
