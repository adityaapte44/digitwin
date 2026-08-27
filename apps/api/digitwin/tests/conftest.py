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
from digitwin.services.connection_manager import manager


@pytest_asyncio.fixture(autouse=True)
async def _reset_event_loop_bound_singletons():
    """Both the module-level SQLAlchemy `engine` (db/session.py) and the
    ConnectionManager singleton's redis client are created once and held
    for the app's lifetime — correct for production (one event loop,
    forever), wrong for pytest-asyncio, which hands each test function a
    new event loop. A pooled asyncpg connection or redis client opened on
    a previous test's (now-closed) loop surfaces as "attached to a
    different loop" / "Event loop is closed" errors in a *later*,
    unrelated test. Dispose/reset both before every test so they're
    (re)created fresh on the current test's loop.
    """
    await engine.dispose()
    manager._redis = None
    yield
    if manager._redis is not None:
        await manager._redis.aclose()
        manager._redis = None


@pytest_asyncio.fixture
async def db_connection():
    async with engine.connect() as conn:
        trans = await conn.begin()
        yield conn
        await trans.rollback()


@pytest_asyncio.fixture
async def db(db_connection):
    """A session for the test body itself to seed fixtures with."""
    session_factory = async_sessionmaker(
        bind=db_connection, expire_on_commit=False, join_transaction_mode="create_savepoint"
    )
    async with session_factory() as session:
        yield session


@pytest_asyncio.fixture
async def client(db_connection):
    """A fresh AsyncSession per request, exactly like production's `get_db`
    — reusing one session across multiple simulated requests (as an earlier
    version of this fixture did) leaves ORM objects loaded by one request
    subtly stale for the next, unlike real independent HTTP requests. All
    sessions share `db_connection`'s outer transaction so everything still
    rolls back together when the test ends.
    """
    session_factory = async_sessionmaker(
        bind=db_connection, expire_on_commit=False, join_transaction_mode="create_savepoint"
    )

    async def _get_db_override():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = _get_db_override
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()
