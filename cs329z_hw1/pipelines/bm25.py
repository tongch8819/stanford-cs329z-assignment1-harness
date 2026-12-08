from __future__ import annotations

import math
from collections import Counter, defaultdict
from dataclasses import dataclass

from cs329z_hw1.tokenizer import tokenize

K1 = 1.5
B = 0.75


@dataclass(frozen=True)
class BM25Index:
    doc_lengths: list[int]
    avgdl: float
    postings: dict[str, list[tuple[int, int]]]

    @property
    def num_docs(self) -> int:
        return len(self.doc_lengths)


def build_bm25_index(docs: list[str]) -> BM25Index:
    doc_lengths: list[int] = []
    postings_map: dict[str, list[tuple[int, int]]] = defaultdict(list)
    total_length = 0

    for doc_id, doc in enumerate(docs):
        tokens = tokenize(doc)
        length = len(tokens)
        doc_lengths.append(length)
        total_length += length

        term_counts = Counter(tokens)
        for term, tf in term_counts.items():
            postings_map[term].append((doc_id, tf))

    avgdl = (total_length / len(docs)) if docs else 0.0
    return BM25Index(
        doc_lengths=doc_lengths,
        avgdl=avgdl,
        postings=dict(postings_map),
    )


def search_bm25(index: BM25Index, query: str, k: int) -> list[tuple[int, float]]:
    if k <= 0:
        return []

    query_terms = set(tokenize(query))
    if not query_terms:
        return []

    scores: dict[int, float] = {}
    n_docs = index.num_docs
    avgdl = index.avgdl

    for term in query_terms:
        postings = index.postings.get(term)
        if not postings:
            continue

        df = len(postings)
        idf = math.log((n_docs - df + 0.5) / (df + 0.5) + 1.0)

        for doc_id, tf in postings:
            doc_length = index.doc_lengths[doc_id]
            norm = K1 * (1.0 - B + B * doc_length / avgdl) if avgdl else K1
            score = idf * tf * (K1 + 1.0) / (tf + norm)
            scores[doc_id] = scores.get(doc_id, 0.0) + score

    if not scores:
        return []

    ranked = sorted(scores.items(), key=lambda pair: (-pair[1], pair[0]))
    return [(doc_id, float(score)) for doc_id, score in ranked[:k]]
