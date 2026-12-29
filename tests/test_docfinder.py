import pytest
from fastapi.testclient import TestClient

from docfinder.api import create_app
from docfinder.search import Index
from docfinder.text import chunk, tokenize


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(str(tmp_path / "test.db")))


def upload(client, name, text):
    return client.post("/api/documents", files={"file": (name, text)})


def test_chunks_overlap_and_cover_all_words():
    words = [str(i) for i in range(250)]
    chunks = [c.split() for c in chunk(" ".join(words), max_words=100, overlap=20)]
    assert chunks[0][-20:] == chunks[1][:20]
    assert {w for c in chunks for w in c} == set(words)


def test_chunk_rejects_overlap_that_would_never_advance():
    with pytest.raises(ValueError):
        chunk("some text", max_words=10, overlap=10)


def test_tokenize_drops_stopwords_and_plurals():
    assert tokenize("What are the engines?") == ["engine"]


@pytest.mark.parametrize("method", ["bm25", "tfidf", "hybrid"])
def test_best_match_is_first_and_unrelated_is_left_out(method):
    texts = ["cats sleep all day", "rockets reach orbit using engines", "engines need fuel"]
    index = Index([tokenize(t) for t in texts])
    results = [i for i, _ in getattr(index, method)(tokenize("rocket engine orbit"))]
    assert results == [1, 2]


def test_upload_search_delete(client):
    doc = upload(client, "space.txt", "The Saturn V rocket carried astronauts to the Moon.").json()
    upload(client, "food.md", "Bread is made from flour, water and yeast.")
    results = client.get("/api/search", params={"q": "Which rocket went to the moon?"}).json()
    assert [r["document"] for r in results] == ["space.txt"]
    assert client.delete(f"/api/documents/{doc['id']}").status_code == 204
    assert client.get("/api/search", params={"q": "rocket"}).json() == []
    assert client.delete(f"/api/documents/{doc['id']}").status_code == 404


def test_documents_survive_restart(tmp_path):
    path = str(tmp_path / "test.db")
    upload(TestClient(create_app(path)), "a.txt", "persistent data")
    restarted = TestClient(create_app(path))
    assert len(restarted.get("/api/search", params={"q": "persistent"}).json()) == 1


@pytest.mark.parametrize("name, body", [("a.exe", b"x"), ("a.txt", b"  "), ("a.pdf", b"not a pdf")])
def test_bad_files_are_rejected(client, name, body):
    assert upload(client, name, body).status_code == 400
    assert client.get("/api/documents").json() == []


def test_search_works_with_no_documents(client):
    assert client.get("/api/search", params={"q": "anything"}).json() == []
