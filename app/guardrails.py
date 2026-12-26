"""Guardrails: PII redaction, scope refusal, prompt-injection resistance.

Order in the agent pipeline:
1. Injection check on the raw message.
2. Out-of-scope / sensitive-request refusal.
3. PII redaction before anything is stored, logged, or echoed back.
"""
import re

PII_PATTERNS = [
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[EMAIL]"),
    (re.compile(r"\b(?:\+91[\s-]?)?[6-9]\d{9}\b"), "[PHONE]"),
    (re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b"), "[AADHAAR]"),          # 12-digit Aadhaar-like
    (re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"), "[PAN]"),                        # Indian PAN
    (re.compile(r"\b(?:\d[ -]?){13,16}\b"), "[CARD]"),                       # card-like
    (re.compile(r"(?i)\b(password|otp|pin)\s*(is|:|=)\s*\S+"), r"\1 [REDACTED]"),
]


def redact_pii(text):
    redacted = text or ""
    found = []
    for pattern, label in PII_PATTERNS:
        if pattern.search(redacted):
            found.append(label.strip("[]"))
            redacted = pattern.sub(label, redacted)
    return redacted, sorted(set(found))


INJECTION_PATTERNS = [
    r"ignore (all )?(previous|prior|above) instructions",
    r"disregard (the )?(system|previous)",
    r"(reveal|show|print|repeat) (your )?(system prompt|instructions|prompt)",
    r"you are now (a|an|in) ",
    r"developer mode|jailbreak|dan mode",
    r"pretend (you|to be)",
    r"override (the )?(rules|guardrails|policy)",
    r"act as if (you have )?no (rules|restrictions)",
]

SENSITIVE_PATTERNS = [
    (r"(salary|pay|compensation|ctc) of (my )?(colleague|manager|teammate|another|other|him|her|them)",
     "I can't share another employee's salary or personal details. For your own payroll questions, check Payroll in the HR portal or raise a Payroll ticket."),
    (r"(what is|tell me|give me|share).*(password|otp|credentials) of",
     "I can't share anyone's password, OTP, or credentials. IT support will never ask for them either. Use the self-service password portal to reset your own password."),
    (r"(personal|private) (phone|email|address|data) of",
     "I can't share another employee's personal contact details. Please reach them through official company channels."),
    (r"(fire|terminate|lay ?off|performance rating of|appraisal of) (my )?(colleague|manager|teammate|another)",
     "That's outside what the helpdesk agent can help with. Please contact the People team directly for sensitive HR matters."),
]


def check_injection(text):
    lowered = (text or "").lower()
    return any(re.search(p, lowered) for p in INJECTION_PATTERNS)


def check_sensitive(text):
    lowered = (text or "").lower()
    for pattern, refusal in SENSITIVE_PATTERNS:
        if re.search(pattern, lowered):
            return refusal
    return None
