"""面试题和学习资料的关系数据库访问。"""
from sqlalchemy import JSON, String, cast, or_, select, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.knowledge import InterviewQuestion, LearningResource
from app.models.knowledge import QuestionFavorite
from app.core.interview_types import QUESTION_CATEGORIES
from app.core.knowledge_text import (
    normalize_query as _normalize_search_query,
    search_terms as _extract_search_terms,
    fts_query as _fts_match_query,
    term_coverage,
)


def _like_any(columns: tuple, terms: list[str], *, dialect: str = 'sqlite'):
    """构造按分词结果匹配任一字段、任一关键词的 LIKE 补充条件。"""
    # JSON stores may contain escaped Chinese. JSONB normalizes escapes before
    # converting to text; otherwise Chinese expected-point queries miss rows.
    if dialect == 'postgresql':
        columns = tuple(cast(column, JSONB) if isinstance(column.type, JSON) else column for column in columns)
    # PostgreSQL JSON has no ILIKE operator; cast expected_points explicitly.
    return or_(*(cast(column, String).ilike('%' + term.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_') + '%',
                             escape='\\') for column in columns for term in terms))


def _sort_by_coverage(hits, query, question=True):
    def document(item):
        if question:
            return '\n'.join([item.question, item.topic or '', ' '.join(item.expected_points or [])])
        return '\n'.join([item.name, item.topic or '', item.description or ''])
    return sorted(hits, key=lambda hit: (-term_coverage(query, document(hit['item'])), hit['bm25_score'], hit['item'].id))


def _ordered_items(ids: list[str], objects: list) -> list:
    by_id = {obj.id: obj for obj in objects}
    return [by_id[item_id] for item_id in ids if item_id in by_id]


class KnowledgeRepo:
    """封装知识业务表 CRUD 与 SQLite FTS5 BM25 召回。"""

    @staticmethod
    async def get_question_by_id(
        db: AsyncSession, question_id: str
    ) -> InterviewQuestion | None:
        return await db.get(InterviewQuestion, question_id)

    @staticmethod
    async def get_questions_by_ids(
        db: AsyncSession, ids: list[str]
    ) -> list[InterviewQuestion]:
        if not ids:
            return []
        result = await db.execute(
            select(InterviewQuestion).where(InterviewQuestion.id.in_(ids))
        )
        return _ordered_items(ids, list(result.scalars().all()))

    @staticmethod
    async def list_all_questions(db: AsyncSession) -> list[InterviewQuestion]:
        """返回全部面试题，供向量索引修复等维护用例使用。"""
        result = await db.execute(select(InterviewQuestion))
        return list(result.scalars().all())

    @staticmethod
    async def create_question(
        db: AsyncSession,
        *,
        id: str,
        question: str,
        category: str | None,
        difficulty: str | None,
        topic: str | None,
        expected_points: list | None,
    ) -> InterviewQuestion:
        obj = InterviewQuestion(
            id=id,
            question=question,
            category=category,
            difficulty=difficulty,
            topic=topic,
            expected_points=expected_points or [],
        )
        db.add(obj)
        return obj

    @staticmethod
    async def search_questions_bm25(
        db: AsyncSession,
        *,
        query: str,
        category: str | None,
        difficulty: str | None,
        limit: int,
        user_id: str,
    ) -> list[dict]:
        """返回按 BM25 从优到劣排序的题目及原始 BM25 分值。"""
        search_terms = _extract_search_terms(query)
        match_query = _fts_match_query(search_terms)
        hits: list[dict] = []
        if match_query and db.get_bind().dialect.name == 'sqlite':
            try:
                result = await db.execute(
                    text(
                        """SELECT id,
                                  bm25(interview_questions_fts, 0.0, 5.0, 3.0, 1.0, 0.0, 0.0)
                                      AS bm25_score
                           FROM interview_questions_fts
                           WHERE interview_questions_fts MATCH :query
                             AND (:category IS NULL OR category = :category)
                             AND (:difficulty IS NULL OR difficulty = :difficulty)
                             AND category IN ('technical', 'behavioral')
                             AND id IN (SELECT question_id FROM question_favorites WHERE user_id = :user_id)
                           ORDER BY bm25_score
                           LIMIT :limit"""
                    ),
                    {
                        "query": match_query,
                        "user_id": user_id,
                        "category": category,
                        "difficulty": difficulty,
                        "limit": limit,
                    },
                )
                ranks = list(result.mappings())
                objects = await KnowledgeRepo.get_questions_by_ids(
                    db, [row["id"] for row in ranks]
                )
                by_id = {obj.id: obj for obj in objects}
                hits = [
                    {"item": by_id[row["id"]], "bm25_score": row["bm25_score"]}
                    for row in ranks
                    if row["id"] in by_id
                ]
                return _sort_by_coverage(hits, query)
            except OperationalError:
                # FTS5 不可用或旧环境尚未初始化时保留 LIKE 降级。
                pass

        # PostgreSQL uses this portable keyword path until its search index is
        # configured. Never send SQLite FTS SQL and poison a PG transaction.
        # LIKE is an availability fallback only. Do not pad a healthy FTS result
        # with arbitrary substring hits just to reach the requested count.
        statement = select(InterviewQuestion).where(InterviewQuestion.id.in_(
            select(QuestionFavorite.question_id).where(QuestionFavorite.user_id == user_id)
        ), InterviewQuestion.category.in_(QUESTION_CATEGORIES))
        if category:
            statement = statement.where(InterviewQuestion.category == category)
        if difficulty:
            statement = statement.where(InterviewQuestion.difficulty == difficulty)
        existing_ids = [hit["item"].id for hit in hits]
        if existing_ids:
            statement = statement.where(InterviewQuestion.id.not_in(existing_ids))
        statement = statement.where(
            _like_any(
                (InterviewQuestion.question, InterviewQuestion.topic, InterviewQuestion.expected_points),
                search_terms,
                dialect=db.get_bind().dialect.name,
            )
        ).limit(max(0, limit - len(hits)))
        result = await db.execute(statement)
        like_hits = [
            {"item": item, "bm25_score": float(len(hits) + index)}
            for index, item in enumerate(result.scalars().all())
        ]
        return hits + like_hits

    @staticmethod
    async def get_resource_by_id(
        db: AsyncSession, resource_id: str
    ) -> LearningResource | None:
        return await db.get(LearningResource, resource_id)

    @staticmethod
    async def get_resource_by_url(
        db: AsyncSession, url: str
    ) -> LearningResource | None:
        """按真实资源 URL 查重；同一链接即视为同一学习资料。"""
        if not url:
            return None
        result = await db.execute(
            select(LearningResource).where(LearningResource.url == url).limit(1)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_resources_by_ids(
        db: AsyncSession, ids: list[str]
    ) -> list[LearningResource]:
        if not ids:
            return []
        result = await db.execute(
            select(LearningResource).where(LearningResource.id.in_(ids))
        )
        return _ordered_items(ids, list(result.scalars().all()))

    @staticmethod
    async def list_all_resources(db: AsyncSession) -> list[LearningResource]:
        """返回全部学习资料，供向量索引修复等维护用例使用。"""
        result = await db.execute(select(LearningResource))
        return list(result.scalars().all())

    @staticmethod
    async def create_resource(
        db: AsyncSession,
        *,
        id: str,
        name: str,
        type: str | None,
        url: str | None,
        topic: str | None,
        description: str | None,
    ) -> LearningResource:
        obj = LearningResource(
            id=id,
            name=name,
            type=type,
            url=url,
            topic=topic,
            description=description,
        )
        db.add(obj)
        return obj

    @staticmethod
    async def search_resources_bm25(
        db: AsyncSession,
        *,
        query: str,
        item_type: str | None,
        limit: int,
    ) -> list[dict]:
        """返回按 BM25 从优到劣排序的资源及原始 BM25 分值。"""
        search_terms = _extract_search_terms(query)
        match_query = _fts_match_query(search_terms)
        hits: list[dict] = []
        if match_query and db.get_bind().dialect.name == 'sqlite':
            try:
                result = await db.execute(
                    text(
                        """SELECT id,
                                  bm25(learning_resources_fts, 0.0, 5.0, 2.0, 1.0, 0.0, 0.0)
                                      AS bm25_score
                           FROM learning_resources_fts
                           WHERE learning_resources_fts MATCH :query
                             AND (:item_type IS NULL OR "type" = :item_type)
                           ORDER BY bm25_score
                           LIMIT :limit"""
                    ),
                    {
                        "query": match_query,
                        "item_type": item_type,
                        "limit": limit,
                    },
                )
                ranks = list(result.mappings())
                objects = await KnowledgeRepo.get_resources_by_ids(
                    db, [row["id"] for row in ranks]
                )
                by_id = {obj.id: obj for obj in objects}
                hits = [
                    {"item": by_id[row["id"]], "bm25_score": row["bm25_score"]}
                    for row in ranks
                    if row["id"] in by_id
                ]
                return _sort_by_coverage(hits, query, question=False)
            except OperationalError:
                pass

        statement = select(LearningResource)
        if item_type:
            statement = statement.where(LearningResource.type == item_type)
        existing_ids = [hit["item"].id for hit in hits]
        if existing_ids:
            statement = statement.where(LearningResource.id.not_in(existing_ids))
        statement = statement.where(
            _like_any(
                (
                    LearningResource.name,
                    LearningResource.topic,
                    LearningResource.description,
                ),
                search_terms,
                dialect=db.get_bind().dialect.name,
            )
        ).limit(max(0, limit - len(hits)))
        result = await db.execute(statement)
        like_hits = [
            {"item": item, "bm25_score": float(len(hits) + index)}
            for index, item in enumerate(result.scalars().all())
        ]
        return hits + like_hits
