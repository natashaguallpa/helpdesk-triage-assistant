"""Load runbook articles (the "knowledge base") from Markdown files.

Each runbook is a .md file whose first lines look like:

    # Title
    category: network
    keywords: wifi, wireless, internet, ...

followed by the article body (symptoms, fix steps, when to escalate).
"""

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Article:
    """One runbook article from the knowledge base."""

    id: str                      # file name without .md, e.g. "wifi_connectivity"
    title: str                   # text after the "# " heading
    category: str                # e.g. "network", "account", "hardware"
    keywords: list[str] = field(default_factory=list)
    body: str = ""               # full Markdown text of the article

    def fix_steps(self) -> list[str]:
        """Return the numbered lines under the '## Fix steps' heading."""
        return _section_lines(self.body, "## Fix steps")

    def escalation(self) -> list[str]:
        """Return the bullet lines under the '## Escalate when' heading."""
        return _section_lines(self.body, "## Escalate when")


def _section_lines(body: str, heading: str) -> list[str]:
    """Collect the non-empty lines that follow `heading` until the next heading."""
    lines, inside = [], False
    for line in body.splitlines():
        if line.startswith("## "):
            inside = line.strip() == heading
            continue
        if inside and line.strip():
            # Strip list markers like "1. " or "- " so callers get clean text.
            text = line.strip().lstrip("-").strip()
            if text[:2].rstrip(".").isdigit():
                text = text.split(".", 1)[1].strip()
            lines.append(text)
    return lines


def load_articles(folder: str | Path) -> list[Article]:
    """Read every .md file in `folder` and turn it into an Article."""
    articles = []
    for path in sorted(Path(folder).glob("*.md")):
        text = path.read_text(encoding="utf-8")
        title, category, keywords = path.stem, "general", []
        for line in text.splitlines()[:5]:  # metadata lives at the top of the file
            if line.startswith("# "):
                title = line[2:].strip()
            elif line.lower().startswith("category:"):
                category = line.split(":", 1)[1].strip().lower()
            elif line.lower().startswith("keywords:"):
                keywords = [k.strip().lower() for k in line.split(":", 1)[1].split(",") if k.strip()]
        articles.append(Article(path.stem, title, category, keywords, text))
    if not articles:
        raise FileNotFoundError(f"No runbook .md files found in {folder}")
    return articles
