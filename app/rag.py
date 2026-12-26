"""Deterministic TF-IDF retrieval over policy chunks.

No embeddings API is required: TF-IDF + cosine similarity is fully
offline, reproducible, and good enough for a seeded policy corpus.
The interface (search -> scored chunks with citations) is the same
shape a pgvector/embedding implementation would expose, so swapping
the retriever later does not change the agent or the tools.
"""
import math
import re
from collections import Counter

from .policies import POLICY_CHUNKS

STOPWORDS = {
    "a", "an", "the", "is", "are", "am", "i", "me", "my", "we", "you",
    "to", "of", "for", "in", "on", "at", "and", "or", "how", "what",
    "when", "where", "can", "do", "does", "please", "tell", "about",
    "with", "from", "it", "this", "that", "be", "if", "get", "got",
}

# Light synonym expansion so natural phrasing matches policy wording.
SYNONYMS = {
    "holiday": ["leave"], "vacation": ["leave"], "pto": ["leave"],
    "sick": ["sick", "leave"], "salary": ["payroll", "salary"],
    "pay": ["payroll"], "payslip": ["payroll", "payslips"],
    "remote": ["home", "wfh"], "wfh": ["home"],
    "wifi": ["vpn", "network"], "internet": ["vpn"],
    "locked": ["lockout", "locked"], "login": ["sign", "account"],
    "claim": ["reimbursement", "expense"], "insurance": ["health", "insurance"],
    "joining": ["onboarding"], "joiner": ["onboarding"],
}


def tokenize(text):
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    expanded = []
    for tok in tokens:
        if tok in STOPWORDS:
            continue
        expanded.append(tok)
        expanded.extend(SYNONYMS.get(tok, []))
    return expanded


class TfidfIndex:
    def __init__(self, chunks=None):
        self.chunks = list(chunks or POLICY_CHUNKS)
        self._doc_tokens = [tokenize(c["title"] + " " + c["text"]) for c in self.chunks]
        n = len(self.chunks)
        df = Counter()
        for tokens in self._doc_tokens:
            df.update(set(tokens))
        self._idf = {t: math.log((n + 1) / (c + 1)) + 1.0 for t, c in df.items()}
        self._doc_vectors = [self._vectorize(tokens) for tokens in self._doc_tokens]

    def _vectorize(self, tokens):
        tf = Counter(tokens)
        vec = {t: (1 + math.log(c)) * self._idf.get(t, 1.0) for t, c in tf.items()}
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        return {t: v / norm for t, v in vec.items()}

    def search(self, query, top_k=3):
        """Return [{chunk, score, citation}] sorted by cosine similarity."""
        qvec = self._vectorize(tokenize(query))
        if not qvec:
            return []
        scored = []
        for chunk, dvec in zip(self.chunks, self._doc_vectors):
            score = sum(w * dvec.get(t, 0.0) for t, w in qvec.items())
            if score > 0:
                scored.append({
                    "chunk": chunk,
                    "score": round(score, 4),
                    "citation": f"[{chunk['category']}: {chunk['title']} #{chunk['id']}]",
                })
        scored.sort(key=lambda r: r["score"], reverse=True)
        return scored[:top_k]


def extractive_answer(results):
    """Compose a grounded answer only from retrieved chunk text.

    Extractive (quote-the-source) answering is the safe fallback when
    no LLM is configured: every sentence is traceable to a citation,
    so the agent cannot hallucinate policy.
    """
    if not results:
        return None
    top = results[0]
    answer = f"{top['chunk']['text']} {top['citation']}"
    # Add a second source only if it is also strongly relevant.
    if len(results) > 1 and results[1]["score"] >= 0.6 * top["score"] and results[1]["score"] > 0.15:
        second = results[1]
        answer += f"\n\nRelated: {second['chunk']['text']} {second['citation']}"
    return answer
