import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from digitwin.db.session import get_db
from digitwin.services.ai.adapter import get_ai_adapter
from digitwin.services.rag import service as rag_service

router = APIRouter(prefix="/api/v1/rag", tags=["rag"])


class DocumentUploadResponse(BaseModel):
    document_id: uuid.UUID
    filename: str
    chunk_count: int


class RagQueryRequest(BaseModel):
    project_id: uuid.UUID
    question: str


class RetrievedChunk(BaseModel):
    document_filename: str
    chunk_index: int
    text: str


class RagQueryResponse(BaseModel):
    answer: str
    sources: list[str]
    chunks: list[RetrievedChunk]
    mode: str


@router.post("/documents", response_model=DocumentUploadResponse, status_code=201)
async def upload_document(
    project_id: uuid.UUID = Form(...),
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
) -> DocumentUploadResponse:
    """Real ingestion: chunk -> embed (pgvector) -> store. Only plain
    text/markdown is supported today — PDF/DOCX/engineering-drawing text
    extraction is real work with real dependencies (e.g. pypdf,
    python-docx) that's out of scope for this slice; unsupported content
    is rejected with a clear 415 rather than silently mis-ingested.
    """
    raw = await file.read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=415,
            detail=(
                "Only plain text/markdown documents are supported in this slice. "
                "PDF/DOCX extraction is not yet implemented — see services/rag/service.py."
            ),
        )
    if not text.strip():
        raise HTTPException(status_code=400, detail="Document is empty")

    document, chunk_count = await rag_service.ingest_document(
        db, project_id, file.filename or "document.txt", file.content_type or "text/plain", text
    )
    return DocumentUploadResponse(document_id=document.id, filename=document.filename, chunk_count=chunk_count)


@router.post("/query", response_model=RagQueryResponse)
async def query_documents(payload: RagQueryRequest, db: AsyncSession = Depends(get_db)) -> RagQueryResponse:
    """Real retrieval: embeds the question, does a pgvector cosine-
    similarity search over chunks scoped to the project, and asks the AI
    adapter to answer using the retrieved chunks as context — citing the
    source document filenames.
    """
    ai = get_ai_adapter()
    results = await rag_service.query_chunks(db, payload.project_id, payload.question)

    if not results:
        return RagQueryResponse(
            answer="No documents have been indexed for this project yet.", sources=[], chunks=[], mode=ai.mode
        )

    context = "\n\n".join(f"[{filename}] {chunk.text}" for chunk, filename in results)
    answer = await ai.answer_question(payload.question, context)
    sources = sorted({filename for _, filename in results})

    return RagQueryResponse(
        answer=answer,
        sources=sources,
        chunks=[
            RetrievedChunk(document_filename=filename, chunk_index=chunk.chunk_index, text=chunk.text)
            for chunk, filename in results
        ],
        mode=ai.mode,
    )
