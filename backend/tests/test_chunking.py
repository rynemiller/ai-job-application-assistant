from app.services.chunking import chunk_text


def test_empty_text_gives_no_chunks():
    assert chunk_text("") == []


def test_short_text_is_one_chunk():
    assert chunk_text("Built APIs in FastAPI.") == ["Built APIs in FastAPI."]


def test_chunks_never_exceed_max_size():
    text = "\n\n".join(["word " * 50] * 20)
    chunks = chunk_text(text, max_chars=800)
    assert len(chunks) > 1
    assert all(len(chunk) <= 800 for chunk in chunks)


def test_long_paragraph_is_split():
    chunks = chunk_text("a" * 2000, max_chars=800, overlap=150)
    assert len(chunks) >= 3
    assert all(len(chunk) <= 800 for chunk in chunks)