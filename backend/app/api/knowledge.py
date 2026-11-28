# CareerMind AI Knowledge API
# 个人收藏题库 / 学习资料：关键词与向量混合检索，面试题按用户隔离。
from fastapi import APIRouter, Depends, Query, Response
from typing import Literal
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.knowledge import (
    KnowledgeSearchRequest,
    KnowledgeSearchResponse,
)
from app.services.knowledge_service import KnowledgeService
from app.services.question_favorite_service import QuestionFavoriteService
from app.repositories.question_favorite_repo import QuestionFavoriteRepo
from app.schemas.knowledge import FavoriteQuestionListResponse
from app.schemas.knowledge import FavoriteQuestionDetail
from app.services.question_answer_service import QuestionAnswerService
from app.utils.security import get_current_user_id

router = APIRouter(prefix="/api/v1/knowledge", tags=["Knowledge"])


@router.get('/favorites', response_model=FavoriteQuestionListResponse)
async def list_favorites(category: Literal['technical', 'behavioral'] | None = None,
                         difficulty: Literal['easy', 'medium', 'hard'] | None = None,
                         limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0),
                         user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    return await QuestionFavoriteService.list(db, user_id, category, difficulty, limit, offset)


@router.delete('/favorites/{question_id}', status_code=204)
async def remove_favorite(question_id: str, user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    await QuestionFavoriteRepo.remove(db, user_id, question_id)
    return Response(status_code=204)


@router.get('/favorites/{question_id}', response_model=FavoriteQuestionDetail)
async def favorite_detail(question_id: str, user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    return await QuestionAnswerService.get_detail(db, user_id, question_id)


@router.post('/favorites/{question_id}/answer', response_model=FavoriteQuestionDetail)
async def favorite_answer(question_id: str, user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    return await QuestionAnswerService.ensure_answer(db, user_id, question_id)


@router.post("/search", response_model=KnowledgeSearchResponse)
async def search_knowledge(
    data: KnowledgeSearchRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """在已有题库或学习资料库中执行混合检索与精排。"""
    return await KnowledgeService.search_knowledge(db, data, user_id)
