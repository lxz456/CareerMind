"""User-owned question collections; removing a favorite never removes another user's question."""
from sqlalchemy import delete, func, select, update, or_
from sqlalchemy.exc import IntegrityError
from app.models.knowledge import InterviewQuestion, QuestionFavorite
from app.core.interview_types import QUESTION_CATEGORIES


class QuestionFavoriteRepo:
    @staticmethod
    async def get_with_question(db, user_id: str, question_id: str):
        result = await db.execute(select(InterviewQuestion, QuestionFavorite).join(
            QuestionFavorite, QuestionFavorite.question_id == InterviewQuestion.id,
        ).where(QuestionFavorite.user_id == user_id, QuestionFavorite.question_id == question_id,
                InterviewQuestion.category.in_(QUESTION_CATEGORIES)).execution_options(populate_existing=True))
        return result.one_or_none()

    @staticmethod
    async def store_reference(db, user_id, question_id, answer, source):
        missing = or_(QuestionFavorite.reference_answer.is_(None), QuestionFavorite.reference_answer == '')
        if source == 'interview':
            missing = or_(missing, QuestionFavorite.reference_answer_source != 'interview',
                          QuestionFavorite.reference_answer_source.is_(None))
        result = await db.execute(update(QuestionFavorite).where(
            QuestionFavorite.user_id == user_id, QuestionFavorite.question_id == question_id, missing,
        ).values(reference_answer=answer, reference_answer_source=source, reference_answer_updated_at=func.now()))
        return result.rowcount

    @staticmethod
    async def ids(db, user_id: str, question_ids: list[str] | None = None) -> list[str]:
        statement = select(QuestionFavorite.question_id).where(QuestionFavorite.user_id == user_id)
        if question_ids is not None:
            if not question_ids:
                return []
            statement = statement.where(QuestionFavorite.question_id.in_(question_ids))
        return list((await db.execute(statement)).scalars().all())

    @staticmethod
    async def add(db, user_id: str, question_id: str) -> None:
        if await db.get(QuestionFavorite, (user_id, question_id)):
            return
        try:
            async with db.begin_nested():
                db.add(QuestionFavorite(user_id=user_id, question_id=question_id))
                await db.flush()
        except IntegrityError:
            if not await db.get(QuestionFavorite, (user_id, question_id)):
                raise

    @staticmethod
    async def remove(db, user_id: str, question_id: str) -> None:
        await db.execute(delete(QuestionFavorite).where(
            QuestionFavorite.user_id == user_id, QuestionFavorite.question_id == question_id,
        ))

    @staticmethod
    async def list(db, user_id: str, category=None, difficulty=None, limit=20, offset=0):
        statement = select(InterviewQuestion, QuestionFavorite.created_at).join(
            QuestionFavorite, QuestionFavorite.question_id == InterviewQuestion.id,
        ).where(QuestionFavorite.user_id == user_id, InterviewQuestion.category.in_(QUESTION_CATEGORIES))
        if category:
            statement = statement.where(InterviewQuestion.category == category)
        if difficulty:
            statement = statement.where(InterviewQuestion.difficulty == difficulty)
        total = await db.scalar(select(func.count()).select_from(statement.subquery()))
        rows = (await db.execute(statement.order_by(
            QuestionFavorite.created_at.desc(), InterviewQuestion.id,
        ).limit(limit).offset(offset))).all()
        return rows, total or 0
