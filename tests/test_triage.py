"""Tests for the rule-based triage pipeline. Run with:  python3 -m pytest"""

from pathlib import Path

import pytest

from triage.knowledge_base import load_articles
from triage.retriever import Retriever, tokenize
from triage.triage import score_priority, triage_ticket

KB_DIR = Path(__file__).resolve().parent.parent / "knowledge_base"


@pytest.fixture(scope="module")
def retriever():
    return Retriever(load_articles(KB_DIR))


@pytest.mark.parametrize(
    "ticket, expected_category",
    [
        ("I can't connect to the library wi-fi on my laptop", "network"),
        ("My account is locked and I forgot my password", "account"),
        ("The printer on floor 3 has a paper jam", "hardware"),
        ("I need MATLAB installed for my class", "software"),
        ("Outlook won't send emails since this morning", "software"),
        ("My computer is really slow and keeps freezing", "hardware"),
    ],
)
def test_category(retriever, ticket, expected_category):
    assert triage_ticket(ticket, retriever).category == expected_category


def test_security_overrides_category_and_priority(retriever):
    result = triage_ticket("I clicked a link in a phishing email and typed my password", retriever)
    assert result.category == "security"
    assert result.priority == "High"


@pytest.mark.parametrize(
    "ticket, expected",
    [
        ("wifi down and my presentation is in 20 minutes", "High"),
        ("would like Adobe installed when you can, no rush", "Low"),
        ("printer is printing blurry pages", "Medium"),
    ],
)
def test_priority(ticket, expected):
    assert score_priority(ticket) == expected


def test_unrelated_ticket_asks_for_details(retriever):
    result = triage_ticket("zzz qqq", retriever)
    assert result.category == "general"
    assert result.confidence == 0.0


def test_empty_ticket_rejected(retriever):
    with pytest.raises(ValueError):
        triage_ticket("   ", retriever)


def test_tokenize_drops_stopwords_and_normalizes_wifi():
    assert tokenize("I can't connect to the Wi-Fi") == ["connect", "wifi"]


def test_fix_steps_parsed(retriever):
    wifi = next(a for a in retriever.articles if a.id == "wifi_connectivity")
    steps = wifi.fix_steps()
    assert len(steps) == 5 and steps[0].startswith("Toggle Wi-Fi")
