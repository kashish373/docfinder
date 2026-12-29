"""Turn files into text, text into passages, and passages into search tokens."""

import io
import re

from pypdf import PdfReader

STOPWORDS = set(
    "a an and are as at be been but by can did do does for from had has have how if in into is it "
    "its of on or that the their then there these they this to was were what when where which who "
    "whom why will with would".split()
)


def extract_text(filename, data):
    name = filename.lower()
    if name.endswith(".pdf"):
        return "\n\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(data)).pages)
    if name.endswith((".txt", ".md")):
        return data.decode("utf-8", errors="replace")
    raise ValueError("Only .pdf, .txt and .md files are supported")


def stem(word):
    """Very light stemming so that 'engines' matches 'engine'."""
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


def tokenize(text):
    return [stem(w) for w in re.findall(r"\w+", text.lower()) if w not in STOPWORDS]


def chunk(text, max_words=120, overlap=30):
    """Split into overlapping windows, so an answer on a boundary stays whole in one of them."""
    if not 0 <= overlap < max_words:
        raise ValueError("overlap must be at least 0 and smaller than max_words")
    words = text.split()
    chunks = []
    for start in range(0, len(words), max_words - overlap):
        chunks.append(" ".join(words[start : start + max_words]))
        if start + max_words >= len(words):
            break
    return chunks
