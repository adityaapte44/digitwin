import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from digitwin.db.models.document import Document, DocumentChunk
from digitwin.services.rag.chunking import chunk_text
from digitwin.services.rag.embeddings import get_embedder


async def ingest_document(
    db: AsyncSession, project_id: uuid.UUID, filename: str, content_type: str, text: str
) -> tuple[Document, int]:
    """Chunks `text`, embeds each chunk (mock or OpenAI — see embeddings.py),
    and stores everything. Returns (document, chunk_count) rather than
    relying on the caller lazily accessing `document.chunks` afterward —
    that relationship load isn't awaited and raises MissingGreenlet under
    asyncio (the same class of bug fixed in db/session usage elsewhere;
    see docs/ARCHITECTURE.md's "Verified end-to-end" notes).

    Real plan for non-plain-text formats: extract text from PDF/DOCX/DWG
    before calling this (out of scope for this slice — see routers/rag.py's
    upload endpoint docstring).
    """
    document = Document(project_id=project_id, filename=filename, content_type=content_type)
    db.add(document)
    await db.flush()

    embedder = get_embedder()
    chunks = chunk_text(text)
    for index, chunk in enumerate(chunks):
        embedding = await embedder.embed(chunk)
        db.add(DocumentChunk(document_id=document.id, chunk_index=index, text=chunk, embedding=embedding))

    await db.commit()
    await db.refresh(document)
    return document, len(chunks)


async def query_chunks(
    db: AsyncSession, project_id: uuid.UUID, question: str, top_k: int = 3
) -> list[tuple[DocumentChunk, str]]:
    """Returns the top_k chunks (with their source filename) most similar
    to `question` by cosine distance, scoped to the project. Empty if no
    documents have been ingested for this project yet.
    """
    embedder = get_embedder()
    query_embedding = await embedder.embed(question)

    result = await db.execute(
        select(DocumentChunk, Document.filename)
        .join(Document, Document.id == DocumentChunk.document_id)
        .where(Document.project_id == project_id, DocumentChunk.embedding.is_not(None))
        .order_by(DocumentChunk.embedding.cosine_distance(query_embedding))
        .limit(top_k)
    )
    return [(chunk, filename) for chunk, filename in result.all()]
