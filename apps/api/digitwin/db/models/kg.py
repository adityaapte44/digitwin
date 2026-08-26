import uuid

from pgvector.sqlalchemy import Vector
from sqlalchemy import ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from digitwin.db.base import Base


class KnowledgeGraphNode(Base):
    """STUB table. One row per twin object today, embedding left null.

    Real plan: populate `embedding` from a text summary of the twin object
    (type, recent state, linked manual excerpts via the RAG pipeline) so the
    knowledge graph becomes queryable by pgvector similarity search and by
    the LangGraph agents for retrieval-augmented reasoning.
    """

    __tablename__ = "knowledge_graph_nodes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    twin_object_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("twin_objects.id", ondelete="CASCADE"), unique=True
    )
    node_type: Mapped[str] = mapped_column(String(64), default="twin_object")
    embedding: Mapped[list[float] | None] = mapped_column(Vector(1536), nullable=True)

    twin_object: Mapped["TwinObject"] = relationship(back_populates="kg_node")  # noqa: F821
