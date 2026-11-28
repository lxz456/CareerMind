"""Private reference answers belong to a favorite, never to a globally shared question."""
import asyncio
import logging
import weakref

from fastapi import HTTPException
from sqlalchemy import select

from app.llm.question_answer import generate_reference_answer
from app.models.conversation import Conversation, Message
from app.models.knowledge import InterviewQuestion
from app.repositories.question_favorite_repo import QuestionFavoriteRepo
from app.schemas.knowledge import FavoriteQuestionDetail


logger = logging.getLogger(__name__)
_locks = weakref.WeakValueDictionary()


def _normalized(value):
    return ''.join(str(value or '').split()).lower()


class QuestionAnswerService:
    @staticmethod
    async def get_detail(db, user_id, question_id):
        owned = await QuestionFavoriteRepo.get_with_question(db, user_id, question_id)
        if owned is None:
            raise HTTPException(status_code=404, detail='该收藏题目不存在或已取消收藏')
        question, favorite = owned
        return FavoriteQuestionDetail(id=question.id, question=question.question, category=question.category,
            difficulty=question.difficulty, topic=question.topic, expected_points=question.expected_points or [],
            created_at=question.created_at, is_favorited=True, reference_answer=favorite.reference_answer,
            answer_source=favorite.reference_answer_source)

    @staticmethod
    async def _find_history_answer(db, user_id, question_text):
        rows = (await db.execute(select(Message.metadata_).join(Conversation,
            Conversation.id == Message.conversation_id).where(
                Conversation.user_id == user_id, Message.role == 'assistant',
                Message.metadata_['question'].as_string() == question_text,
            ).order_by(Message.created_at.desc()).limit(20))).scalars().all()
        for row in rows:
            answer = (row or {}).get('model_answer')
            if isinstance(answer, str) and answer.strip():
                return answer.strip()
        # Older sessions may only have a report archive. Never inspect another account.
        archives = (await db.execute(select(Conversation.metadata_).where(
            Conversation.user_id == user_id, Conversation.metadata_.is_not(None),
        ).order_by(Conversation.updated_at.desc()).limit(200))).scalars().all()
        for metadata in archives:
            feedbacks = (((metadata or {}).get('interview_archive') or {}).get('result') or {}).get('feedbacks') or []
            for feedback in feedbacks:
                answer = feedback.get('model_answer')
                if _normalized(feedback.get('question')) == _normalized(question_text) and isinstance(answer, str) and answer.strip():
                    return answer.strip()
        return None

    @staticmethod
    async def ensure_answer(db, user_id, question_id):
        key = (user_id, question_id)
        lock = _locks.get(key)
        if lock is None:
            lock = asyncio.Lock()
            _locks[key] = lock
        async with lock:
            detail = await QuestionAnswerService.get_detail(db, user_id, question_id)
            if detail.reference_answer:
                return detail
            answer = await QuestionAnswerService._find_history_answer(db, user_id, detail.question)
            source = 'interview'
            if not answer:
                # Release the read transaction before a network call. A user can
                # continue interviewing or remove this favorite during generation.
                await db.commit()
                try:
                    answer = await asyncio.wait_for(generate_reference_answer(detail.question, detail.category or 'technical',
                        detail.difficulty or 'medium', detail.expected_points), timeout=90)
                except Exception as exc:
                    logger.warning('Favorite answer unavailable error=%s', type(exc).__name__)
                    raise HTTPException(status_code=503, detail='参考答案暂时无法生成，请稍后重试') from None
                source = 'generated'
            # Conditional UPDATE cannot recreate a favorite removed in the meantime,
            # or replace an interview reference saved while generation was pending.
            await QuestionFavoriteRepo.store_reference(db, user_id, question_id, answer, source)
            # Commit before releasing the per-question lock so another request sees it.
            await db.commit()
            return await QuestionAnswerService.get_detail(db, user_id, question_id)

    @staticmethod
    async def capture_interview_answer(db, user_id, feedback):
        answer = feedback.get('model_answer')
        question_text = feedback.get('question')
        if not isinstance(answer, str) or not answer.strip() or not question_text:
            return
        ids = (await db.execute(select(InterviewQuestion.id).where(
            InterviewQuestion.question == question_text,
        ))).scalars().all()
        for question_id in ids:
            await QuestionFavoriteRepo.store_reference(db, user_id, question_id, answer.strip(), 'interview')
