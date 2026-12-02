"""Turn a raw ticket into a triage result: category, priority, fix steps, draft reply.

Step 1 (this file): a rule-based "baseline" that works with no AI at all.
Step 2 (next): send the ticket + retrieved runbooks to Claude for a smarter
answer, and fall back to this baseline if the API is unavailable.
"""

import re
from dataclasses import asdict, dataclass

from .retriever import Retriever

# Words that signal the ticket is urgent or affects many people.
HIGH_PRIORITY_SIGNALS = [
    "urgent", "asap", "emergency", "immediately", "presentation", "exam", "deadline",
    "minutes", "everyone", "whole floor", "all users", "outage", "down", "cannot work",
    "phishing", "clicked", "hacked", "compromised", "ransomware",
]
LOW_PRIORITY_SIGNALS = ["when you can", "no rush", "not urgent", "request", "would like", "wondering"]
SECURITY_SIGNALS = ["phishing", "clicked", "hacked", "compromised", "ransomware", "suspicious", "unknown login"]


@dataclass
class TriageResult:
    category: str
    priority: str                 # "High", "Medium", or "Low"
    matched_runbooks: list[str]   # titles of the runbooks used
    suggested_steps: list[str]
    escalate_if: list[str]
    draft_reply: str
    confidence: float             # retrieval score of the best runbook (0 to 1)
    engine: str = "rules"         # "rules" now; "claude" once the AI step is added

    def to_dict(self) -> dict:
        return asdict(self)


def _has_any(text: str, phrases: list[str]) -> bool:
    return any(re.search(rf"\b{re.escape(p)}\b", text) for p in phrases)


def score_priority(ticket: str) -> str:
    """Rule-based priority: security or urgency words -> High, polite requests -> Low."""
    text = ticket.lower()
    if _has_any(text, HIGH_PRIORITY_SIGNALS):
        return "High"
    if _has_any(text, LOW_PRIORITY_SIGNALS):
        return "Low"
    return "Medium"


def draft_reply(steps: list[str], title: str) -> str:
    """Write a short, friendly first response for the technician to review."""
    numbered = "\n".join(f"  {i}. {s}" for i, s in enumerate(steps[:3], 1))
    return (
        "Hi,\n\n"
        f"Thanks for reaching out. It looks like this is a {title.lower()} issue. "
        "Could you try these steps?\n"
        f"{numbered}\n\n"
        "If that doesn't fix it, reply to this message and we'll take a closer look.\n\n"
        "Best,\nIT Support"
    )


def triage_ticket(ticket: str, retriever: Retriever) -> TriageResult:
    """Run the rule-based triage pipeline on one ticket."""
    if not ticket or not ticket.strip():
        raise ValueError("Ticket text is empty.")

    matches = retriever.search(ticket, top_k=2)
    priority = score_priority(ticket)

    if not matches:
        return TriageResult(
            category="general", priority=priority, matched_runbooks=[],
            suggested_steps=["Ask the user for more details: device, location, and exact error message."],
            escalate_if=["No matching runbook. Route to the general support queue."],
            draft_reply="Hi,\n\nThanks for reaching out. Could you share a few more details "
                        "(device, location, and any error message) so we can help?\n\nBest,\nIT Support",
            confidence=0.0,
        )

    best, best_score = matches[0]
    # Only keep a second runbook if it is at least half as relevant as the best one.
    matches = [(a, s) for a, s in matches if s >= best_score * 0.5]
    category = best.category
    # Anything that smells like a security incident is always High and goes to Security.
    if _has_any(ticket.lower(), SECURITY_SIGNALS):
        category, priority = "security", "High"

    return TriageResult(
        category=category,
        priority=priority,
        matched_runbooks=[a.title for a, _ in matches],
        suggested_steps=best.fix_steps(),
        escalate_if=best.escalation(),
        draft_reply=draft_reply(best.fix_steps(), best.title),
        confidence=round(best_score, 3),
    )
