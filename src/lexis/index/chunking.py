from dataclasses import dataclass


@dataclass
class Chunk:
    page: int
    ord: int
    text: str


def chunk_pages(pages: list[tuple[int, str]], size: int, overlap: int) -> list[Chunk]:
    if overlap >= size:
        raise ValueError("overlap must be smaller than size")
    chunks: list[Chunk] = []
    ord_ = 0
    for page, text in pages:
        words = text.split()
        if not words:
            continue
        start = 0
        while True:
            window = words[start : start + size]
            chunks.append(Chunk(page=page, ord=ord_, text=" ".join(window)))
            ord_ += 1
            if start + size >= len(words):
                break
            start += size - overlap
    return chunks