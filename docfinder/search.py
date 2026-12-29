"""Two ranking methods, both using an inverted index, and a way to combine them."""

import math
from collections import Counter, defaultdict


class Index:
    def __init__(self, token_lists):
        self.n = len(token_lists)
        self.lengths = [len(tokens) for tokens in token_lists]
        self.avg_length = (sum(self.lengths) / self.n if self.n else 0) or 1
        # Inverted index: term -> [(passage id, how often the term appears there)]
        self.postings = defaultdict(list)
        for i, tokens in enumerate(token_lists):
            for term, count in Counter(tokens).items():
                self.postings[term].append((i, count))
        # Length of each TF-IDF vector, needed for cosine similarity.
        squares = [0.0] * self.n
        for term, posting in self.postings.items():
            for i, count in posting:
                squares[i] += self._tfidf(term, count) ** 2
        self.norms = [math.sqrt(s) for s in squares]

    def _tfidf(self, term, count):
        idf = math.log((1 + self.n) / (1 + len(self.postings[term]))) + 1
        return (1 + math.log(count)) * idf

    def bm25(self, query, k1=1.5, b=0.75):
        scores = defaultdict(float)
        for term in set(query):
            posting = self.postings.get(term, [])
            idf = math.log(1 + (self.n - len(posting) + 0.5) / (len(posting) + 0.5))
            for i, count in posting:
                length_penalty = 1 - b + b * self.lengths[i] / self.avg_length
                scores[i] += idf * count * (k1 + 1) / (count + k1 * length_penalty)
        return rank(scores)

    def tfidf(self, query):
        scores = defaultdict(float)
        for term, query_count in Counter(query).items():
            for i, count in self.postings.get(term, []):
                scores[i] += self._tfidf(term, query_count) * self._tfidf(term, count)
        return rank({i: score / self.norms[i] for i, score in scores.items()})

    def hybrid(self, query, k=60):
        """Reciprocal rank fusion: add up 1 / (k + rank) from both rankings."""
        fused = defaultdict(float)
        for ranking in (self.bm25(query), self.tfidf(query)):
            for position, (i, _) in enumerate(ranking, 1):
                fused[i] += 1 / (k + position)
        return rank(fused)


def rank(scores):
    return sorted(scores.items(), key=lambda pair: (-pair[1], pair[0]))
