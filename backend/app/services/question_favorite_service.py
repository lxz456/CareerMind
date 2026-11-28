"""Explicit save/unsave operations bound to an owned interview question."""
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from app.agents.interview_graph import get_interview_state
from app.core.interview_types import QUESTION_CATEGORIES, TYPE_TO_CATEGORY
from app.repositories import ConversationRepo, KnowledgeRepo, VectorKnowledgeRepo
from app.repositories.question_favorite_repo import QuestionFavoriteRepo
from app.schemas.knowledge import FavoriteStateResponse, FavoriteQuestionListResponse, QuestionItem
from app.services.knowledge_ingestion_service import KnowledgeIngestionService


class QuestionFavoriteService:
    @staticmethod
    async def annotate(db, user_id, response):
        items = [response.current_question, response.last_feedback]
        if response.result:
            items.extend(response.result.feedbacks)
        items = [item for item in items if item is not None]
        legacy_state = None
        if any(item.category not in QUESTION_CATEGORIES for item in items):
            legacy_state = await get_interview_state(response.session_id)
        original_cards = {item.get('question_id'): item for item in (legacy_state or {}).get('questions', [])}
        for item in items:
            if item.category not in QUESTION_CATEGORIES:
                original = original_cards.get(item.question_id) or original_cards.get(item.parent_question_id) or {}
                item.category = original.get('category') or TYPE_TO_CATEGORY.get(response.interview_type)
            item.knowledge_id = VectorKnowledgeRepo.question_id(item.model_dump())
        favorites = set(await QuestionFavoriteRepo.ids(db, user_id, [item.knowledge_id for item in items]))
        for item in items:
            item.is_favorited = item.knowledge_id in favorites
        return response

    @staticmethod
    async def set_for_session(db, user_id, session_id, question_id, favorite: bool):
        conversation = await ConversationRepo.get_by_thread_and_user(db, session_id, user_id)
        if not conversation:
            raise HTTPException(status_code=404, detail='面试会话不存在')
        state = await get_interview_state(session_id)
        cards = []
        if state:
            cards.extend(state.get('questions') or [])
            cards.extend(state.get('feedbacks') or [])
            if state.get('current_question'):
                cards.append(state['current_question'])
        archive = (conversation.metadata_ or {}).get('interview_archive') or {}
        cards.extend((archive.get('result') or {}).get('feedbacks') or [])
        card = next((item for item in cards if item.get('question_id') == question_id), None)
        if not card or not card.get('question'):
            raise HTTPException(status_code=404, detail='该面试题目不存在')
        if card.get('category') not in QUESTION_CATEGORIES:
            card = {**card, 'category': TYPE_TO_CATEGORY.get(conversation.agent_type)}
        if card.get('category') not in QUESTION_CATEGORIES:
            raise HTTPException(status_code=400, detail='该历史题目缺少有效分类，暂时无法收藏')
        knowledge_id = VectorKnowledgeRepo.question_id({**card, 'knowledge_id': None})
        already_saved = bool(await QuestionFavoriteRepo.ids(db, user_id, [knowledge_id]))
        if favorite and not already_saved:
            try:
                async with db.begin_nested():
                    await KnowledgeIngestionService.ingest_questions(db, [{**card, 'knowledge_id': knowledge_id}])
            except IntegrityError:
                if not await KnowledgeRepo.get_question_by_id(db, knowledge_id):
                    raise
            await QuestionFavoriteRepo.add(db, user_id, knowledge_id)
        elif not favorite:
            await QuestionFavoriteRepo.remove(db, user_id, knowledge_id)
        if favorite:
            # The question card can precede its feedback in the graph snapshot.
            answer = next((item.get('model_answer') for item in reversed(cards)
                           if item.get('question_id') == question_id and isinstance(item.get('model_answer'), str)
                           and item['model_answer'].strip()), None)
            if answer:
                await QuestionFavoriteRepo.store_reference(db, user_id, knowledge_id, answer.strip(), 'interview')
        return FavoriteStateResponse(question_id=question_id, knowledge_id=knowledge_id, is_favorited=favorite)

    @staticmethod
    async def list(db, user_id, category=None, difficulty=None, limit=20, offset=0):
        rows, total = await QuestionFavoriteRepo.list(db, user_id, category, difficulty, limit, offset)
        return FavoriteQuestionListResponse(questions=[QuestionItem(
            id=row.id, question=row.question, category=row.category, difficulty=row.difficulty,
            topic=row.topic, expected_points=row.expected_points or [], created_at=created_at,
            is_favorited=True,
        ) for row, created_at in rows], total=total)
