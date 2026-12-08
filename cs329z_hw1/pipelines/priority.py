from __future__ import annotations

import re

from cs329z_hw1.types import Email, LMCallable

_LABEL_RE = re.compile(r"\b(urgent|normal|ignore)\b", re.IGNORECASE)
_CATEGORY_LINE_RE = re.compile(r"^\s*category\s*:\s*(urgent|normal|ignore)\b", re.IGNORECASE | re.MULTILINE)


def _render_email(email: Email) -> str:
    subject = email.get("subject", "") or "(no subject)"
    body = email.get("body", "") or ""
    sender = email.get("from", "")
    recipients = ", ".join(email.get("to", []))
    return (
        f"From: {sender}\n"
        f"To: {recipients}\n"
        f"Date: {email.get('date', '')}\n"
        f"Subject: {subject}\n\n"
        f"{body}"
    )


def _parse_priority_reply(reply: str) -> tuple[str, str]:
    text = (reply or "").strip()
    category_match = _CATEGORY_LINE_RE.search(text)
    if category_match:
        category = category_match.group(1).lower()
        return category, text or f"Model labeled the email as {category}."

    labels = {match.group(1).lower() for match in _LABEL_RE.finditer(text)}

    if len(labels) == 1:
        category = next(iter(labels))
        reason = text or f"Model labeled the email as {category}."
        return category, reason

    if len(labels) > 1:
        return "unknown", f"Model reply named multiple labels: {text or '(empty reply)'}"

    return "unknown", f"Model reply did not contain a valid label: {text or '(empty reply)'}"


def classify_priority(email: Email, lm: LMCallable) -> dict:
    prompt = (
        "You classify one email for its recipient.\n"
        "Choose exactly one label: urgent, normal, or ignore.\n"
        "urgent = only if BOTH are true:\n"
        "1. the email asks this recipient to take an action or decide something soon, or reports a live issue that this recipient is responsible for\n"
        "2. the action is needed today, by the next working day, or by a stated deadline within two working days\n\n"
        "If either condition is missing, do not choose urgent.\n\n"
        "normal = useful but not time-sensitive.\n"
        "ignore = spam, marketing, newsletters, news alerts, filings, routine reports, or not worth attention.\n\n"
        "Use ignore for automated bulk mail even when it mentions important-sounding topics.\n"
        "Use urgent only when the recipient should likely act soon.\n\n"
        "Reply in exactly this format:\n"
        "Category: <urgent|normal|ignore>\n"
        "Reason: <one short sentence>"
    )
    reply = lm(
        [
            {"role": "system", "content": prompt},
            {"role": "user", "content": _render_email(email)},
        ]
    )
    category, reason = _parse_priority_reply(reply)
    return {"category": category, "reason": reason}
