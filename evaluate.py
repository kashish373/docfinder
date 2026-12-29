"""Measure ranking quality on SQuAD: does each question find the paragraph it was written for?"""

import json
import sys
import time
import urllib.request
from pathlib import Path

from docfinder.search import Index
from docfinder.text import tokenize

URL = "https://raw.githubusercontent.com/rajpurkar/SQuAD-explorer/master/dataset/dev-v1.1.json"


def main():
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "data/dev-v1.1.json")
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(URL, path)

    paragraphs, questions = [], []
    for article in json.loads(path.read_text(encoding="utf-8"))["data"]:
        for paragraph in article["paragraphs"]:
            for qa in paragraph["qas"]:
                questions.append((qa["question"], len(paragraphs)))
            paragraphs.append(paragraph["context"])

    index = Index([tokenize(p) for p in paragraphs])
    print(f"{len(questions):,} questions, {len(paragraphs):,} paragraphs\n")
    print("| Method | Recall@1 | Recall@5 | MRR@10 | ms per query |")
    print("|---|---|---|---|---|")
    for method in ("tfidf", "bm25", "hybrid"):
        at_1 = at_5 = reciprocal = 0
        start = time.perf_counter()
        for question, target in questions:
            top = [i for i, _ in getattr(index, method)(tokenize(question))[:10]]
            if target in top:
                position = top.index(target) + 1
                at_1 += position == 1
                at_5 += position <= 5
                reciprocal += 1 / position
        n = len(questions)
        ms = (time.perf_counter() - start) / n * 1000
        print(f"| {method} | {at_1 / n:.1%} | {at_5 / n:.1%} | {reciprocal / n:.3f} | {ms:.2f} |")


if __name__ == "__main__":
    main()
