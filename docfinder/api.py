import os
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, UploadFile
from fastapi.staticfiles import StaticFiles
from pypdf.errors import PyPdfError

from .store import Store
from .text import extract_text

MAX_BYTES = 10 * 1024 * 1024
STATIC = Path(__file__).parent.parent / "static"


def create_app(db_path=None):
    app = FastAPI(title="DocFinder")
    store = Store(db_path or os.getenv("DOCFINDER_DB", "docfinder.db"))

    @app.post("/api/documents", status_code=201)
    def upload(file: UploadFile):
        data = file.file.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise HTTPException(413, "The file is larger than 10 MB")
        try:
            return store.add(file.filename, extract_text(file.filename, data))
        except PyPdfError:
            raise HTTPException(400, "This PDF could not be read")
        except ValueError as error:
            raise HTTPException(400, str(error))

    @app.get("/api/documents")
    def documents():
        return store.documents()

    @app.delete("/api/documents/{doc_id}", status_code=204)
    def delete(doc_id: int):
        if not store.delete(doc_id):
            raise HTTPException(404, "Document not found")

    @app.get("/api/search")
    def search(
        q: str = Query(min_length=1, max_length=500),
        limit: int = Query(5, ge=1, le=20),
        method: Literal["bm25", "tfidf", "hybrid"] = "bm25",
    ):
        return store.search(q, limit, method)

    app.mount("/", StaticFiles(directory=STATIC, html=True))
    return app
