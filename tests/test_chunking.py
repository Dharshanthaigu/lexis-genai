import pytest

from lexis.index.chunking import chunk_pages


def words(n, prefix="w"):
    return " ".join(f"{prefix}{i}" for i in range(n))


def test_window_and_overlap():
    chunks = chunk_pages([(1, words(10))], size=4, overlap=1)
    assert [c.text for c in chunks] == ["w0 w1 w2 w3", "w3 w4 w5 w6", "w6 w7 w8 w9"]


def test_short_page_gives_one_chunk():
    chunks = chunk_pages([(1, words(3))], size=10, overlap=2)
    assert len(chunks) == 1 and chunks[0].text == "w0 w1 w2"


def test_chunks_never_cross_pages():
    chunks = chunk_pages([(1, words(5, "a")), (2, words(5, "b"))], size=4, overlap=1)
    for c in chunks:
        prefixes = {t[0] for t in c.text.split()}
        assert len(prefixes) == 1
        assert prefixes == ({"a"} if c.page == 1 else {"b"})


def test_ord_is_sequential_across_pages():
    chunks = chunk_pages([(1, words(8, "a")), (2, words(8, "b"))], size=4, overlap=1)
    assert [c.ord for c in chunks] == list(range(len(chunks)))


def test_empty_page_gives_no_chunks():
    assert chunk_pages([(1, ""), (2, "   ")], size=4, overlap=1) == []


def test_overlap_must_be_smaller_than_size():
    with pytest.raises(ValueError):
        chunk_pages([(1, words(5))], size=4, overlap=4)