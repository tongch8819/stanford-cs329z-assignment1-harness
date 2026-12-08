from __future__ import annotations

import re
from dataclasses import dataclass

from cs329z_hw1.types import Email, LMCallable

MAX_DIGEST_WORDS = 300
LM_WORD_BUDGET = 180

_POSITIVE_PATTERNS: list[tuple[re.Pattern[str], float]] = [
    (re.compile(r"\b(asap|urgent|immediately|right away)\b", re.IGNORECASE), 3.0),
    (re.compile(r"\b(today|tonight|tomorrow|this morning|this afternoon|within the hour)\b", re.IGNORECASE), 2.5),
    (re.compile(r"\b(by\s+\d{1,2}(:\d{2})?\s*(am|pm)?)\b", re.IGNORECASE), 2.5),
    (re.compile(r"\b(deadline|due|expires?|expir(?:e|es|ing)|closes the book)\b", re.IGNORECASE), 2.5),
    (re.compile(r"\b(need|please|must|required?|waiting for)\b", re.IGNORECASE), 1.4),
    (re.compile(r"\b(approve|approval|signature|sign|review|reply|answer|send|call|decide|decision)\b", re.IGNORECASE), 1.8),
    (re.compile(r"\b(outage|leak|shut\s*in|suspend deliveries|emergency|repair|margin call|trade break|dispute|audit)\b", re.IGNORECASE), 3.2),
]

_NEGATIVE_PATTERNS: list[tuple[re.Pattern[str], float]] = [
    (re.compile(r"\b(unsubscribe|remove from this list|promotional message)\b", re.IGNORECASE), -5.0),
    (re.compile(r"\b(sale|off\b|discount|buy two|get one free|free shipping|specials|deals)\b", re.IGNORECASE), -4.0),
    (re.compile(r"\b(newsletter|weekly update|digest|offers? from our partners)\b", re.IGNORECASE), -4.0),
    (re.compile(r"\b(cruises?|cartridges?|desk|lobby|bake sale|community events)\b", re.IGNORECASE), -3.0),
]

_FIRST_SENTENCE_RE = re.compile(r"(.+?[.!?])(?:\s|$)", re.DOTALL)
_WHITESPACE_RE = re.compile(r"\s+")


@dataclass(frozen=True)
class DigestCandidate:
    email: Email
    score: float
    summary: str


def _clean(text: str) -> str:
    return _WHITESPACE_RE.sub(" ", (text or "").strip())


def _first_sentence(text: str) -> str:
    cleaned = _clean(text)
    if not cleaned:
        return ""
    match = _FIRST_SENTENCE_RE.match(cleaned)
    sentence = match.group(1) if match else cleaned
    return sentence[:220].rstrip()


def _sender_is_internal(email: Email) -> bool:
    sender = (email.get("from", "") or "").lower()
    return sender.endswith("@enron.com")


def _score_email(email: Email) -> float:
    subject = _clean(email.get("subject", "") or "")
    body = _clean(email.get("body", "") or "")
    text = f"{subject}\n{body}"

    score = 0.0
    if _sender_is_internal(email):
        score += 0.7
    if len(email.get("to", [])) <= 3:
        score += 0.5
    if email.get("reply_to"):
        score += 0.3
    if subject:
        score += 0.2

    for pattern, weight in _POSITIVE_PATTERNS:
        if pattern.search(text):
            score += weight
    for pattern, weight in _NEGATIVE_PATTERNS:
        if pattern.search(text):
            score += weight

    if re.search(r"\b(fyi|for your information)\b", text, re.IGNORECASE):
        score -= 0.6
    if re.search(r"\b(thanks|thank you)\b", text, re.IGNORECASE) and score < 2.0:
        score -= 0.4

    return score


def _summarize_email(email: Email) -> str:
    subject = _clean(email.get("subject", "") or "")
    body_sentence = _first_sentence(email.get("body", "") or "")
    if subject and body_sentence:
        return f"{subject}. {body_sentence}"
    if subject:
        return subject
    if body_sentence:
        return body_sentence
    return f"Message from {email.get('from', 'unknown sender')}"


def _collect_candidates(emails: list[Email]) -> list[DigestCandidate]:
    best_by_thread: dict[str, DigestCandidate] = {}
    for email in emails:
        summary = _summarize_email(email)
        candidate = DigestCandidate(email=email, score=_score_email(email), summary=summary)
        thread_id = email.get("thread_id") or email.get("id")
        previous = best_by_thread.get(thread_id)
        if previous is None or candidate.score > previous.score:
            best_by_thread[thread_id] = candidate

    ranked = sorted(
        best_by_thread.values(),
        key=lambda item: (-item.score, item.email.get("date", ""), item.email.get("id", "")),
    )
    return ranked


def _fallback_digest(emails: list[Email]) -> str:
    if not emails:
        return "No important emails for today."

    candidates = _collect_candidates(emails)
    important = [item for item in candidates if item.score >= 2.5][:5]
    if not important:
        routine = [item for item in candidates if item.score >= 0][:3]
        if not routine:
            return "No important emails for today."
        joined = "; ".join(item.summary for item in routine)
        return f"Routine items: {joined}"

    joined = "; ".join(item.summary for item in important)
    digest = f"Priority items for today: {joined}"
    words = digest.split()
    if len(words) > MAX_DIGEST_WORDS:
        digest = " ".join(words[:MAX_DIGEST_WORDS])
    return digest


def _render_selected_emails(emails: list[Email]) -> str:
    candidates = _collect_candidates(emails)
    selected = [item for item in candidates if item.score >= 2.5][:6]
    if not selected:
        selected = [item for item in candidates if item.score >= 0][:3]

    if not selected:
        return "No important emails were selected."

    parts: list[str] = []
    for item in selected:
        email = item.email
        parts.append(
            f"Email {email.get('id', '')}\n"
            f"From: {email.get('from', '')}\n"
            f"To: {', '.join(email.get('to', []))}\n"
            f"Date: {email.get('date', '')}\n"
            f"Priority score: {item.score:.1f}\n"
            f"Summary: {item.summary}\n"
        )
    return "\n".join(parts)


def daily_digest(emails: list[Email], lm: LMCallable) -> str:
    if not emails:
        return "No important emails for today."

    fallback = _fallback_digest(emails)
    selected = _render_selected_emails(emails)
    prompt = (
        "Write a concise morning email digest in plain English.\n"
        f"Stay under {LM_WORD_BUDGET} words.\n"
        "Mention only the important items provided below.\n"
        "Focus on urgent actions, deadlines, outages, disputes, approvals, signatures, and named counterparties or sites.\n"
        "Do not mention spam, promotions, community events, or excluded emails.\n"
        "Use 1 short paragraph or 2 short paragraphs.\n"
        "If there are no important items, say so briefly."
    )
    reply = lm(
        [
            {"role": "system", "content": prompt},
            {"role": "user", "content": selected},
        ]
    )
    digest = _clean(reply)
    if not digest:
        return fallback
    if len(digest.split()) > MAX_DIGEST_WORDS:
        return fallback
    return digest
