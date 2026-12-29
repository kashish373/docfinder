# DocFinder

Upload PDFs or notes, ask a question, and get the passages that match, with their source. The search engine (inverted index, BM25, TF-IDF and rank fusion) is written from scratch in Python.

![Search](screenshots/search.png)

## Results

Measured on the SQuAD v1.1 development set: 10,570 questions, each searching 2,067 Wikipedia paragraphs for the one it was written about.

| Method | Recall@1 | Recall@5 | MRR@10 |
|---|---|---|---|
| TF-IDF | 72.5% | 90.6% | 0.803 |
| **BM25 (default)** | **76.8%** | **92.4%** | **0.835** |
| Hybrid of both | 75.0% | 91.8% | 0.823 |

Combining the two did not beat BM25 alone. Both match on words, so TF-IDF adds little new information. BM25 is therefore the default.

## Run it

```bash
pip install -r requirements.txt
python -m pytest
python evaluate.py
uvicorn --factory docfinder.api:create_app
```

Then open http://localhost:8000. API documentation is at `/docs`.

## How it works

1. `text.py` extracts text, splits it into overlapping 120-word passages and turns words into tokens.
2. `search.py` builds an inverted index and ranks passages.
3. `store.py` keeps documents in SQLite and rebuilds the index when they change.
4. `api.py` is a FastAPI service, and `static/` is the web page.

## Limitations

- It matches words, not meaning: "car" will not find "automobile". Adding embedding search is the natural next step.
- It returns passages and does not write an answer.
- Scanned PDFs have no text to extract, so they are rejected.
- There are no user accounts. Run it locally.
