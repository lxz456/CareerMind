"""Application-owned SQLite (local) or PostgreSQL (cloud) LangGraph saver."""
from pathlib import Path
from contextlib import AsyncExitStack

import aiosqlite
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.checkpoint.base import BaseCheckpointSaver

from app.config import get_settings


_connection: aiosqlite.Connection | None = None
_checkpointer: BaseCheckpointSaver | None = None
_postgres_stack: AsyncExitStack | None = None


async def init_checkpointer() -> BaseCheckpointSaver:
    """Open the checkpoint database and create LangGraph's tables."""
    global _connection, _checkpointer, _postgres_stack
    if _checkpointer is not None:
        return _checkpointer

    settings = get_settings()
    if settings.CHECKPOINT_DATABASE_URL:
        # Optional dependencies belong to requirements-cloudbase.txt only.
        from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
        stack = AsyncExitStack()
        try:
            saver = await stack.enter_async_context(
                AsyncPostgresSaver.from_conn_string(settings.CHECKPOINT_DATABASE_URL)
            )
            await saver.setup()
        except BaseException:
            await stack.aclose()
            raise
        _postgres_stack, _checkpointer = stack, saver
        return _checkpointer

    db_path = Path(settings.CHECKPOINT_DB_PATH)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    _connection = await aiosqlite.connect(str(db_path))
    _checkpointer = AsyncSqliteSaver(_connection)
    await _checkpointer.setup()
    return _checkpointer


def get_checkpointer() -> BaseCheckpointSaver:
    """Return the initialized saver; initialization belongs to FastAPI lifespan."""
    if _checkpointer is None:
        raise RuntimeError("Checkpointer has not been initialized")
    return _checkpointer


async def delete_checkpoint(thread_id: str) -> None:
    """删除一个 LangGraph 线程的全部 checkpoint 状态。"""
    await get_checkpointer().adelete_thread(thread_id)


async def close_checkpointer() -> None:
    """Flush and close the application-owned SQLite connection."""
    global _connection, _checkpointer, _postgres_stack
    if _postgres_stack is not None:
        await _postgres_stack.aclose()
        _postgres_stack = None
    if _connection is not None:
        await _connection.close()
    _connection = None
    _checkpointer = None
