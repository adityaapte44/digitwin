import uuid

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1/rag", tags=["rag"])

"""STUB. Real plan: POST /documents accepts a manual/inspection-report/
drawing upload, stores the file in S3/MinIO, chunks it, embeds each chunk
with the OpenAI embeddings API, and writes rows into a `documents` +
`document_chunks` table (chunk embedding: pgvector `Vector(1536)`, same
extension already enabled for `knowledge_graph_nodes`). POST /query embeds
the question, does a pgvector cosine-similarity search over chunks scoped
to the project, and asks the AI adapter to answer using retrieved chunks
as context, citing source document + page. Today both endpoints return a
well-formed mock payload describing what *would* happen, so the contract
is visible without the embedding pipeline being built out.
"""


class DocumentUploadResponse(BaseModel):
    document_id: uuid.UUID
    status: str
    message: str


class RagQueryRequest(BaseModel):
    project_id: uuid.UUID
    question: str


class RagQueryResponse(BaseModel):
    answer: str
    sources: list[str]
    mode: str


@router.post("/documents", response_model=DocumentUploadResponse, status_code=202)
async def upload_document() -> DocumentUploadResponse:
    return DocumentUploadResponse(
        document_id=uuid.uuid4(),
        status="not_implemented",
        message="RAG ingestion is stubbed — document would be chunked, embedded, and indexed here.",
    )


@router.post("/query", response_model=RagQueryResponse)
async def query_documents(payload: RagQueryRequest) -> RagQueryResponse:
    return RagQueryResponse(
        answer="RAG retrieval is stubbed for this slice — no documents have been indexed yet.",
        sources=[],
        mode="stub",
    )
