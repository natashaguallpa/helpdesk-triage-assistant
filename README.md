# AI Help Desk Triage Assistant

Triages IT help desk tickets: it reads a ticket, finds the most relevant runbooks
in a knowledge base, and returns a **category**, **priority**, **fix steps**,
**escalation guidance**, and a **draft reply** for the technician to review.

Built from my experience handling 20+ tickets a week at NYU Library IT.

## Example

```
$ python3 -m triage "I can't connect to the library wifi and I have a presentation in 20 minutes"

Category:   network
Priority:   High
Runbooks:   Wi-Fi / Network Connectivity  (confidence 0.352)
Suggested steps:
  1. Toggle Wi-Fi off and on, then reconnect to the correct network ...
  ...
```

## How it works

```
ticket text
   │
   ▼
Retriever (TF-IDF + cosine similarity)  ──►  top runbooks from knowledge_base/
   │
   ▼
Triage (category, priority, security override, draft reply)
   │
   ▼
TriageResult (printed, or JSON with --json)
```

| File | What it does |
|---|---|
| `knowledge_base/*.md` | Runbook articles (symptoms, fix steps, when to escalate) |
| `triage/knowledge_base.py` | Loads and parses the runbooks |
| `triage/retriever.py` | TF-IDF search written from scratch (the "R" in RAG) |
| `triage/triage.py` | Rule-based triage: category, priority, security override, draft reply |
| `triage/__main__.py` | Command-line interface |
| `tests/test_triage.py` | Unit tests (pytest) |

## Run it

Requires Python 3.10+. No packages needed for the core tool.

```bash
python3 -m triage "My printer keeps jamming"        # one ticket
python3 -m triage --json "Outlook won't send email" # JSON output
python3 -m triage                                   # interactive mode
```

Run the tests (needs `pip install pytest`):

```bash
python3 -m pytest
```

## Add a runbook

Drop a new `.md` file in `knowledge_base/` with this header, and it is searchable immediately:

```
# VPN Connection Problems
category: network
keywords: vpn, remote, cisco, anyconnect, off campus

## Fix steps
1. ...

## Escalate when
- ...
```

## Roadmap

- [x] Step 1: Knowledge base, TF-IDF retrieval, rule-based triage, tests
- [ ] Step 2: Claude API: send ticket + retrieved runbooks, get structured JSON back; fall back to rules if the API is down
- [ ] Step 3: FastAPI web endpoint + simple web page
- [ ] Step 4: Evaluation: labeled sample tickets to measure accuracy (rules vs. Claude)
