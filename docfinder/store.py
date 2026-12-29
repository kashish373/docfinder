"""SQLite storage. The search index is rebuilt in memory when documents change."""

import sqlite3
import threading

from .search import Index
from .text import chunk, tokenize


class Store:
    def __init__(self, path="docfinder.db"):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS documents (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS passages (
                id INTEGER PRIMARY KEY,
                document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
                position INTEGER NOT NULL,
                body TEXT NOT NULL
            );
        """)
        self.lock = threading.Lock()
        self._reindex()

    def _reindex(self):
        self.passages = self.db.execute(
            "SELECT d.id, d.name, p.position, p.body FROM passages p "
            "JOIN documents d ON d.id = p.document_id ORDER BY p.id"
        ).fetchall()
        self.index = Index([tokenize(row[3]) for row in self.passages])

    def add(self, name, text):
        chunks = chunk(text)
        if not chunks:
            raise ValueError("No text found. Scanned PDFs are not supported.")
        with self.lock:
            with self.db:
                doc_id = self.db.execute(
                    "INSERT INTO documents (name) VALUES (?)", (name,)
                ).lastrowid
                self.db.executemany(
                    "INSERT INTO passages (document_id, position, body) VALUES (?, ?, ?)",
                    [(doc_id, i, body) for i, body in enumerate(chunks, 1)],
                )
            self._reindex()
        return {"id": doc_id, "name": name, "passages": len(chunks)}

    def documents(self):
        with self.lock:
            rows = self.db.execute(
                "SELECT d.id, d.name, COUNT(p.id) FROM documents d "
                "LEFT JOIN passages p ON p.document_id = d.id GROUP BY d.id ORDER BY d.id"
            ).fetchall()
        return [{"id": i, "name": name, "passages": count} for i, name, count in rows]

    def delete(self, doc_id):
        with self.lock:
            with self.db:
                deleted = self.db.execute("DELETE FROM documents WHERE id = ?", (doc_id,)).rowcount
            if deleted:
                self._reindex()
        return bool(deleted)

    def search(self, question, limit=5, method="bm25"):
        with self.lock:
            index, passages = self.index, self.passages
        results = []
        for i, score in getattr(index, method)(tokenize(question))[:limit]:
            doc_id, name, position, body = passages[i]
            results.append(
                {"document_id": doc_id, "document": name, "passage": position,
                 "score": round(score, 4), "text": body}
            )
        return results
