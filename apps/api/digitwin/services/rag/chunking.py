"""Naive paragraph-based chunker: splits on blank lines, then further
splits any paragraph over `max_chars` into fixed-size windows. Good enough
for the plain-text manuals this slice supports (see routers/rag.py's
docstring on PDF/DOCX extraction being out of scope for now).
"""


def chunk_text(text: str, max_chars: int = 800) -> list[str]:
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[str] = []
    for paragraph in paragraphs:
        if len(paragraph) <= max_chars:
            chunks.append(paragraph)
        else:
            for i in range(0, len(paragraph), max_chars):
                chunk = paragraph[i : i + max_chars].strip()
                if chunk:
                    chunks.append(chunk)
    return chunks
