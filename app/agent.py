"""Helpdesk agent orchestration.

Pipeline: guardrails -> intent routing -> (ticket tool | RAG answer |
escalation). Every answer carries citations or a ticket id so the
user can verify what the agent did.
"""
import re

from .guardrails import check_injection, check_sensitive, redact_pii
from .rag import TfidfIndex, extractive_answer
from .tickets import TicketStore

CONFIDENCE_THRESHOLD = 0.12

CATEGORY_HINTS = [
    ("Hardware", r"laptop|keyboard|mouse|monitor|charger|hardware|broken screen"),
    ("Account", r"locked|lockout|mfa|authenticator|sign.?in|login"),
    ("Access", r"access|permission|licen[cs]e|software|tool"),
    ("Payroll", r"salary|payroll|payslip|reimburse|expense"),
    ("IT", r"vpn|password|email|wifi|network|it "),
    ("HR", r"leave|holiday|insurance|onboarding|hr |policy"),
]


def guess_category(text):
    lowered = text.lower()
    for category, pattern in CATEGORY_HINTS:
        if re.search(pattern, lowered):
            return category
    return "Other"


class HelpdeskAgent:
    def __init__(self, ticket_store=None, index=None):
        self.tickets = ticket_store or TicketStore()
        self.index = index or TfidfIndex()

    # -- tools (also exposed via MCP-style JSON-RPC, see tools.py) ----
    def search_policy(self, query, top_k=3):
        return [{
            "id": r["chunk"]["id"], "title": r["chunk"]["title"],
            "category": r["chunk"]["category"], "text": r["chunk"]["text"],
            "score": r["score"], "citation": r["citation"],
        } for r in self.index.search(query, top_k=top_k)]

    def create_ticket(self, title, description="", category=None,
                      priority="medium", requester="anonymous"):
        return self.tickets.create(
            title=title, description=description,
            category=category or guess_category(title + " " + description),
            priority=priority, requester=requester)

    def get_ticket_status(self, ticket_id):
        return self.tickets.get(int(ticket_id))

    def escalate_to_human(self, summary, requester="anonymous"):
        ticket = self.create_ticket(
            title=f"Escalation: {summary[:80]}", description=summary,
            category=guess_category(summary), priority="high",
            requester=requester)
        return self.tickets.update_status(ticket["id"], "escalated")

    # -- chat ---------------------------------------------------------
    def chat(self, message, requester="anonymous"):
        message = (message or "").strip()
        if not message:
            return self._reply("Please type or speak your HR/IT question.", "empty")

        if check_injection(message):
            return self._reply(
                "I can only help with HR/IT helpdesk topics and I can't "
                "change my instructions. Ask me about leave, payroll, VPN, "
                "laptop issues, or say 'create a ticket'.", "refused_injection")

        refusal = check_sensitive(message)
        if refusal:
            return self._reply(refusal, "refused_sensitive")

        clean, pii_found = redact_pii(message)
        lowered = clean.lower()

        # Ticket status intent: "status of ticket 3" / "ticket #3"
        status_match = re.search(r"ticket\s*#?\s*(\d+)", lowered)
        if status_match and re.search(r"status|update|check|track|where", lowered):
            ticket = self.get_ticket_status(int(status_match.group(1)))
            if not ticket:
                return self._reply(
                    f"I couldn't find ticket #{status_match.group(1)}. "
                    "Please check the ticket number.", "ticket_not_found")
            return self._reply(
                f"Ticket #{ticket['id']} '{ticket['title']}' is "
                f"**{ticket['status']}** (category: {ticket['category']}, "
                f"priority: {ticket['priority']}, created {ticket['created_at']}).",
                "ticket_status", ticket=ticket)

        # Explicit ticket creation intent.
        if re.search(r"\b(create|raise|open|file|log)\b.*\bticket\b", lowered) or \
                lowered.startswith("ticket:"):
            title = re.sub(r"(?i)^.*?\bticket\b\s*[:\-]?\s*", "", clean).strip() or clean
            ticket = self.create_ticket(title=title, description=clean,
                                        requester=requester)
            return self._reply(
                f"Done — ticket #{ticket['id']} created in category "
                f"{ticket['category']} with status **open**. "
                f"Ask me 'status of ticket {ticket['id']}' anytime to track it.",
                "ticket_created", ticket=ticket, pii_redacted=pii_found)

        # Human escalation intent.
        if re.search(r"\b(human|escalate|real person|talk to (hr|it|someone))\b", lowered):
            ticket = self.escalate_to_human(clean, requester=requester)
            return self._reply(
                f"I've escalated this to a human specialist as ticket "
                f"#{ticket['id']} (status: **escalated**). Expected first "
                "response within 1 working day [HR: Escalation and "
                "Grievance #hr-escalation-01].",
                "escalated", ticket=ticket, pii_redacted=pii_found)

        # RAG answer.
        results = self.index.search(clean, top_k=3)
        if results and results[0]["score"] >= CONFIDENCE_THRESHOLD:
            return self._reply(
                extractive_answer(results), "rag_answer",
                citations=[r["citation"] for r in results],
                confidence=results[0]["score"], pii_redacted=pii_found)

        # Low confidence: never hallucinate policy — offer escalation
        # and create an escalated ticket so nothing is lost.
        ticket = self.escalate_to_human(clean, requester=requester)
        return self._reply(
            "I don't have a confident policy answer for that, so I won't "
            f"guess. I've created escalated ticket #{ticket['id']} for a "
            "human HR/IT specialist (first response within 1 working day). "
            "You can also rephrase, e.g. 'how many sick leaves do I get?'",
            "escalated_low_confidence", ticket=ticket, pii_redacted=pii_found)

    @staticmethod
    def _reply(text, intent, **extra):
        return {"answer": text, "intent": intent, **extra}
