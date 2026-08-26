"""Integration test fixtures. These tests run against a real Postgres (with
the pgvector extension) since the schema uses JSONB/UUID/ENUM/Vector types
SQLite can't represent — run them via `make test` (execs inside the `api`
container against the dockerized Postgres) or against any Postgres reachable
at DATABASE_URL with migrations already applied.

Each test runs inside a SAVEPOINT that's rolled back afterward, so tests
never leave data behind even though the code under test calls `session.commit()`.
"""
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker

from digitwin.db.session import engine, get_db
from digitwin.main import app


@pytest_asyncio.fixture
async def db():
    async with engine.connect() as conn:
        trans = await conn.begin()
        session_factory = async_sessionmaker(
            bind=conn, expire_on_commit=False, join_transaction_mode="create_savepoint"
        )
        async with session_factory() as session:
            yield session
        await trans.rollback()


@pytest_asyncio.fixture
async def client(db):
    async def _get_db_override():
        yield db

    app.dependency_overrides[get_db] = _get_db_override
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()
