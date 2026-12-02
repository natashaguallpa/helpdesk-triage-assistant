"""Find the runbooks most relevant to a ticket using TF-IDF + cosine similarity.

This is the "R" (retrieval) in RAG. It is written from scratch with only the
Python standard library so you can explain every line in an interview:

  1. Tokenize: split text into lowercase words.
  2. TF (term frequency): how often a word appears in one document.
  3. IDF (inverse document frequency): words that appear in fewer documents
     (like "printer") get more weight than words in every document (like "the").
  4. Each document becomes a vector of TF * IDF scores.
  5. Cosine similarity: compare the ticket's vector to each runbook's vector;
     a higher score means a more relevant runbook.
"""

import math
import re
from collections import Counter

from .knowledge_base import Article

# Very common words that carry no meaning for matching.
STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "can", "cant", "do",
    "for", "from", "has", "have", "i", "if", "in", "is", "it", "its", "my", "me",
    "not", "of", "on", "or", "so", "that", "the", "this", "to", "was", "when",
    "with", "you", "your", "im", "keeps", "just", "get", "getting", "work",
    "working", "please", "help", "need",
}


def tokenize(text: str) -> list[str]:
    """Lowercase the text, keep letters/numbers, and drop stopwords."""
    words = re.findall(r"[a-z0-9]+", text.lower().replace("wi-fi", "wifi"))
    return [w for w in words if w not in STOPWORDS and len(w) > 1]


class Retriever:
    def __init__(self, articles: list[Article]):
        self.articles = articles
        # Each runbook's searchable text = title + keywords (counted twice, since
        # they are hand-picked and very informative) + body.
        docs = [
            tokenize(f"{a.title} {(' '.join(a.keywords) + ' ') * 2} {a.body}") for a in articles
        ]
        n_docs = len(docs)
        doc_freq = Counter(word for doc in docs for word in set(doc))
        # Smoothed IDF so no word ever gets a weight of zero or divides by zero.
        self.idf = {w: math.log((1 + n_docs) / (1 + df)) + 1 for w, df in doc_freq.items()}
        self.vectors = [self._vectorize(doc) for doc in docs]

    def _vectorize(self, tokens: list[str]) -> dict[str, float]:
        """Turn a list of tokens into a TF-IDF vector (a word -> weight dict)."""
        counts = Counter(tokens)
        total = len(tokens) or 1
        # Words the knowledge base has never seen are ignored (weight 0).
        return {w: (c / total) * self.idf[w] for w, c in counts.items() if w in self.idf}

    @staticmethod
    def _cosine(a: dict[str, float], b: dict[str, float]) -> float:
        """Cosine similarity between two sparse vectors (0 = unrelated, 1 = same)."""
        dot = sum(weight * b.get(word, 0.0) for word, weight in a.items())
        norm_a = math.sqrt(sum(v * v for v in a.values()))
        norm_b = math.sqrt(sum(v * v for v in b.values()))
        return dot / (norm_a * norm_b) if norm_a and norm_b else 0.0

    def search(self, query: str, top_k: int = 2) -> list[tuple[Article, float]]:
        """Return the top_k most relevant (article, score) pairs for `query`."""
        query_vec = self._vectorize(tokenize(query))
        scored = [
            (article, self._cosine(query_vec, vec))
            for article, vec in zip(self.articles, self.vectors)
        ]
        scored.sort(key=lambda pair: pair[1], reverse=True)
        return [pair for pair in scored[:top_k] if pair[1] > 0]
