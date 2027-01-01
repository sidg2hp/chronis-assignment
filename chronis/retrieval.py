"""Dense latent semantic retrieval and BM25 over one permitted snapshot."""

import math
import re
from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass

import numpy as np

Encoder = Callable[[str], Sequence[float]]
RRF_K = 60
K1, B = 1.2, 0.75
DIMENSIONS = 16
_STOP = frozenset(
    "a an the am are is was were be been i my me you your he she it they their we "
    "this that in on at of to for about with and or do does did what which who "
    "when where how why".split()
)


def tokens(text: str) -> list[str]:
    return re.findall(r"\w+(?:-\w+)*", text.casefold())


_FORMS = {"runs": "run", "running": "run", "ran": "run",
          "delivery": "deliver", "delivered": "deliver", "handover": "deliver",
          "captioning": "caption", "captions": "caption", "ordered": "order",
          "paid": "pay", "payment": "pay", "closure": "closed", "shut": "closed",
          "reopened": "reopen", "reopening": "reopen",
          "would": "condition", "if": "condition", "conditional": "condition"}


def terms(words: Iterable[str]) -> Counter[str]:
    # Normalize both queries and documents. Avoid treating "like usual" as a preference.
    counts = Counter()
    previous = None
    words = list(words)
    for i, word in enumerate(words):
        if word == "handed" and words[i + 1:i + 2] == ["over"]:
            word = "deliver"
        if word in {"prefers", "preferred", "preference", "preferences", "likes",
                    "favourite", "favorite"} or (word == "like" and previous in {"i", "we"}):
            word = "prefer"
        word = _FORMS.get(word, word)
        if word not in _STOP:
            counts[word] += 1
        previous = word
    return counts


def document_terms(words: Iterable[str], speaker: str, subject: str) -> Counter[str]:
    counts = terms(words)
    for name in (speaker, subject):
        for part in terms(tokens(name)):
            counts.setdefault(part, 1)
    return counts


class LatentSpace:
    """Fit on permitted documents only. Queries use the same IDF and projection."""

    def __init__(self, counts: list[Counter[str]], df: Counter[str]):
        self.columns = {term: i for i, term in enumerate(sorted(df))}
        self.idf = np.array([1 + math.log((1 + len(counts)) / (1 + df[t]))
                             for t in self.columns])
        matrix = np.zeros((len(counts), len(self.columns)))
        for i, row in enumerate(counts):
            matrix[i] = self._tfidf(row)
        if not matrix.size:
            self.basis = np.empty((len(self.columns), 0))
            self.documents = np.empty((len(counts), 0))
            return
        _, singular, vt = np.linalg.svd(matrix, full_matrices=False)
        rank = min(DIMENSIONS, int(np.count_nonzero(singular > 1e-12)))
        self.basis = vt[:rank].T.copy()
        self.documents = matrix @ self.basis

    def _tfidf(self, counts: Counter[str]) -> np.ndarray:
        result = np.zeros(len(self.columns))
        for term, freq in counts.items():
            if term in self.columns:
                i = self.columns[term]
                result[i] = (1 + math.log(freq)) * self.idf[i]
        return result / (np.linalg.norm(result) or 1.0)

    def project(self, counts: Counter[str]) -> np.ndarray:
        return self._tfidf(counts) @ self.basis


def ordered(scores: dict[str, float]) -> list[str]:
    """Full audit order, including nonmatches. Document IDs break ties."""
    return sorted(scores, key=lambda key: (-scores[key], key))


@dataclass(frozen=True, slots=True)
class Ranked:
    record_id: str
    dense_rank: int
    cosine: float
    bm25_rank: int
    bm25: float
    rrf_rank: int
    rrf: float


def fuse(dense: dict[str, float], lexical: dict[str, float]) -> tuple[Ranked, ...]:
    if dense.keys() != lexical.keys():
        raise ValueError("Retrieval signals must use identical record IDs")
    dr = {key: rank for rank, key in enumerate(ordered(dense), 1)}
    br = {key: rank for rank, key in enumerate(ordered(lexical), 1)}
    # Only positive matches vote. Zero-score tails must not earn credit by ID.
    scores = {key: (1 / (RRF_K + dr[key]) if dense[key] > 0 else 0.0)
                   + (1 / (RRF_K + br[key]) if lexical[key] > 0 else 0.0)
              for key in dense}
    return tuple(Ranked(key, dr[key], dense[key], br[key], lexical[key], rank, scores[key])
                 for rank, key in enumerate(ordered(scores), 1))


class RetrievalIndex:
    def __init__(self, counts: dict[str, Counter[str]], texts: dict[str, str],
                 embed: Encoder | None):
        self.counts = counts
        self.df: Counter[str] = Counter()
        for row in counts.values():
            self.df.update(row.keys())
        self.lengths = {key: row.total() for key, row in counts.items()}
        self.avg_length = sum(self.lengths.values()) / max(1, len(counts))
        self.embed = embed
        self.space = None
        if embed is None:
            self.space = LatentSpace(list(counts.values()), self.df)
            self.vectors = dict(zip(counts, self.space.documents, strict=True))
        else:
            self.vectors = {key: self._checked(embed(texts[key])) for key in counts}
            if len({len(v) for v in self.vectors.values()}) > 1:
                raise ValueError("Inconsistent embedding dimensions")

    @staticmethod
    def _checked(vector: Sequence[float]) -> np.ndarray:
        out = np.asarray(vector, dtype=float)
        if out.ndim != 1 or not out.size or not np.isfinite(out).all():
            raise ValueError("Invalid embedding")
        return out.copy()

    def dense(self, query: str) -> dict[str, float]:
        if self.space is not None:
            vector = self.space.project(terms(tokens(query)))
        else:
            vector = self._checked(self.embed(query))
        norm = np.linalg.norm(vector)
        result = {}
        for key, doc in self.vectors.items():
            if vector.shape != doc.shape:
                raise ValueError("Query and document dimensions differ")
            denom = norm * np.linalg.norm(doc)
            cosine = float(vector @ doc / denom) if denom > 1e-12 else 0.0
            result[key] = round(cosine, 12)
        return result

    def bm25(self, query: str) -> dict[str, float]:
        n = len(self.counts)
        weights = {term: math.log1p((n - self.df[term] + 0.5) / (self.df[term] + 0.5))
                   for term in terms(tokens(query)) if term in self.df}
        result = {}
        for key, doc in self.counts.items():
            normalizer = K1 * (1 - B + B * self.lengths[key] / (self.avg_length or 1))
            result[key] = round(sum(weight * (K1 + 1) * doc[t] / (doc[t] + normalizer)
                                    for t, weight in weights.items()), 12)
        return result
