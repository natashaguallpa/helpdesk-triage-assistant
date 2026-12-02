"""Command-line entry point.

Usage:
    python3 -m triage "I can't connect to the library wifi and my presentation is in 20 minutes"
    python3 -m triage --json "My printer keeps jamming"
    python3 -m triage            # interactive mode: type tickets, blank line to quit
"""

import argparse
import json
from pathlib import Path

from .knowledge_base import load_articles
from .retriever import Retriever
from .triage import TriageResult, triage_ticket

KB_DIR = Path(__file__).resolve().parent.parent / "knowledge_base"


def show(result: TriageResult) -> None:
    print(f"\nCategory:   {result.category}")
    print(f"Priority:   {result.priority}")
    print(f"Runbooks:   {', '.join(result.matched_runbooks) or 'none'}  (confidence {result.confidence})")
    print("Suggested steps:")
    for i, step in enumerate(result.suggested_steps, 1):
        print(f"  {i}. {step}")
    if result.escalate_if:
        print("Escalate if:")
        for item in result.escalate_if:
            print(f"  - {item}")
    print("\nDraft reply:\n" + "-" * 40 + f"\n{result.draft_reply}\n" + "-" * 40)


def main() -> None:
    parser = argparse.ArgumentParser(description="Triage an IT help desk ticket.")
    parser.add_argument("ticket", nargs="*", help="ticket text (omit for interactive mode)")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    args = parser.parse_args()

    retriever = Retriever(load_articles(KB_DIR))

    def handle(text: str) -> None:
        result = triage_ticket(text, retriever)
        print(json.dumps(result.to_dict(), indent=2)) if args.json else show(result)

    if args.ticket:
        handle(" ".join(args.ticket))
        return

    print("Help Desk Triage Assistant. Type a ticket (blank line to quit).")
    while (text := input("\nTicket> ").strip()):
        handle(text)


if __name__ == "__main__":
    main()
