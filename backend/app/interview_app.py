"""Small-program backend profile: auth, interviews and SQL-owned favorites.

Local: uvicorn app.interview_app:app --host 0.0.0.0 --port 8011
Cloud: run the dedicated image with remote business/checkpoint PostgreSQL.
The regular app.main application and its RAG behavior are unchanged.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.cloud_runtime import validate_cloud_runtime
from app.core.logging import configure_logging
from app.database import init_db, get_db
from app.memory.checkpoint import init_checkpointer, close_checkpointer
from app.api import auth, users, interview
from app.services.question_favorite_service import QuestionFavoriteService
from app.services.question_answer_service import QuestionAnswerService
from app.utils.security import get_current_user_id


@asynccontextmanager
async def lifespan(app):
    settings = get_settings()
    validate_cloud_runtime(settings)
    configure_logging()
    await init_db()
    await init_checkpointer()
    from app.agents.interview_graph import init_interview_graph
    init_interview_graph()
    try:
        yield
    finally:
        await close_checkpointer()


app = FastAPI(title='CareerMind Interview', lifespan=lifespan)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(interview.router)


@app.get('/health')
async def health():
    return {'status': 'healthy', 'profile': 'interview'}


@app.get('/api/v1/knowledge/favorites')
async def favorites(user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    return await QuestionFavoriteService.list(db, user_id, limit=100)


@app.get('/api/v1/knowledge/favorites/{question_id}')
async def question_detail(question_id: str, user_id: str = Depends(get_current_user_id),
                          db: AsyncSession = Depends(get_db)):
    return await QuestionAnswerService.get_detail(db, user_id, question_id)
