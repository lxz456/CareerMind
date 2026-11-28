"""知识中心刷新、Hybrid Search 和 Rerank 用例编排。"""
import asyncio
import logging
import time

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.interview_types import QUESTION_CATEGORIES
from app.core.knowledge_text import keyword_query, search_terms, term_coverage, normalize_query
from app.repositories.question_favorite_repo import QuestionFavoriteRepo
from app.llm.reranker import rerank_documents
from app.repositories import KnowledgeRepo, VectorKnowledgeRepo
from app.schemas.knowledge import (
    KnowledgeSearchRequest,
    KnowledgeSearchResponse,
    QuestionItem,
    ResourceItem,
)
logger = logging.getLogger(__name__)


class KnowledgeService:
    """知识中心本地混合检索的业务入口。"""

    @staticmethod
    async def search_knowledge(
        db: AsyncSession,
        req: KnowledgeSearchRequest,
        user_id: str,
    ) -> KnowledgeSearchResponse:
        """Exact topic lookups use SQL; semantic queries use bounded hybrid recall."""
        started = time.perf_counter()
        metrics = {'mode': 'empty', 'keyword_ms': 0, 'vector_ms': 0,
                   'hydrate_ms': 0, 'rank_ms': 0, 'keyword_hits': 0, 'vector_hits': 0,
                   'candidates': 0, 'returned': 0}
        try:
            settings = get_settings()
            candidate_limit = max(1, settings.HYBRID_CANDIDATE_LIMIT)
            final_limit = max(1, min(req.limit, settings.RERANK_FINAL_LIMIT, 20))
            favorite_ids = await QuestionFavoriteRepo.ids(db, user_id) if req.type == 'interview' else None
            if favorite_ids == [] or not search_terms(req.query):
                return KnowledgeSearchResponse(type=req.type, results=[])

            step = time.perf_counter()
            try:
                bm25_result = await KnowledgeService._bm25_recall(db, req, candidate_limit, user_id)
                bm25_available = True
            except Exception as exc:
                logger.warning('Keyword recall failed error=%s', type(exc).__name__)
                bm25_result, bm25_available = [], False
            metrics['keyword_ms'] = round((time.perf_counter() - step) * 1000)
            metrics['keyword_hits'] = len(bm25_result)

            # Every meaningful query token must match. Partial OR hits do not suppress
            # semantic recall, and question-like requests never take this shortcut.
            if keyword_query(req.query):
                exact = [KnowledgeService._to_item(req.type, hit['item']) for hit in bm25_result
                         if term_coverage(req.query, KnowledgeService._item_document(
                             KnowledgeService._to_item(req.type, hit['item']))) == 1]
                if exact:
                    if req.type == 'interview':
                        for item in exact:
                            item.is_favorited = True
                    metrics.update(mode='keyword', returned=min(len(exact), final_limit))
                    return KnowledgeSearchResponse(type=req.type, results=exact[:final_limit])

            step = time.perf_counter()
            try:
                vector_result = await asyncio.wait_for(
                    KnowledgeService._vector_recall(req, candidate_limit, favorite_ids),
                    timeout=settings.KNOWLEDGE_VECTOR_TIMEOUT_SECONDS,
                )
                vector_available = True
            except Exception as exc:
                logger.warning('Vector recall unavailable error=%s', type(exc).__name__)
                vector_result, vector_available = [], False
            metrics['vector_ms'] = round((time.perf_counter() - step) * 1000)
            metrics['vector_hits'] = len(vector_result)
            if not bm25_available and not vector_available:
                raise HTTPException(status_code=503, detail='知识库暂时不可用，请稍后重试')
            vector_result = [hit for hit in vector_result
                             if float(hit.get('score', 0)) >= settings.KNOWLEDGE_VECTOR_MIN_SCORE]
            candidates = KnowledgeService._rrf_fuse_candidates(
                req.type, bm25_result, vector_result, rrf_k=settings.HYBRID_RRF_K,
                validate_metadata=False)  # The next step validates current categories against SQL.
            if favorite_ids is not None:
                allowed = set(favorite_ids)
                candidates = [c for c in candidates if c['item'].id in allowed]
            candidates = candidates[:candidate_limit]
            step = time.perf_counter()
            candidates = await KnowledgeService._hydrate_candidates(db, req, candidates)
            metrics['hydrate_ms'] = round((time.perf_counter() - step) * 1000)
            metrics['candidates'] = len(candidates)
            metrics['mode'] = 'hybrid' if vector_available else 'keyword_fallback'
            step = time.perf_counter()
            ranked = await KnowledgeService._rerank_or_fallback(req.query, candidates, final_limit)
            metrics['rank_ms'] = round((time.perf_counter() - step) * 1000)
            metrics['returned'] = len(ranked)
            return KnowledgeSearchResponse(type=req.type, results=ranked)
        finally:
            logger.info('Knowledge search completed type=%s metrics=%s total_ms=%d',
                        req.type, metrics, round((time.perf_counter() - started) * 1000))

    @staticmethod
    async def _hydrate_candidates(db, req, candidates):
        """SQL owns current content, filter values and URLs; vector metadata is only a hint."""
        ids = [candidate['item'].id for candidate in candidates]
        rows = await (KnowledgeRepo.get_questions_by_ids(db, ids) if req.type == 'interview'
                      else KnowledgeRepo.get_resources_by_ids(db, ids))
        by_id = {row.id: row for row in rows}
        result = []
        for candidate in candidates:
            row = by_id.get(candidate['item'].id)
            if row is None:
                continue
            item = KnowledgeService._to_item(req.type, row)
            if req.type == 'interview':
                if item.category not in QUESTION_CATEGORIES or (req.category and item.category != req.category):
                    continue
                if req.difficulty and item.difficulty != req.difficulty:
                    continue
                item.is_favorited = True
            elif req.category and item.type != req.category:
                continue
            candidate['item'] = item
            candidate['document'] = KnowledgeService._item_document(item)
            result.append(candidate)
        return result

    @staticmethod
    async def _bm25_recall(
        db: AsyncSession,
        req: KnowledgeSearchRequest,
        limit: int,
        user_id: str,
    ) -> list[dict]:
        """调用关系数据库 Repository 执行 FTS5 BM25 召回。"""
        if req.type == "interview":
            return await KnowledgeRepo.search_questions_bm25(
                db,
                query=req.query,
                category=req.category,
                difficulty=req.difficulty,
                limit=limit,
                user_id=user_id,
            )
        return await KnowledgeRepo.search_resources_bm25(
            db,
            query=req.query,
            item_type=req.category,
            limit=limit,
        )

    @staticmethod
    async def _vector_recall(
        req: KnowledgeSearchRequest,
        limit: int,
        favorite_ids: list[str] | None = None,
    ) -> list[dict]:
        """调用向量 Repository 执行 Chroma 语义召回。"""
        if req.type == "interview":
            return await VectorKnowledgeRepo.search_questions(
                normalize_query(req.query),
                top_k=limit,
                category=req.category,
                difficulty=req.difficulty,
                question_ids=favorite_ids,
            )
        return await VectorKnowledgeRepo.search_resources(
            normalize_query(req.query),
            top_k=limit,
            resource_type=req.category,
        )

    @staticmethod
    def _rrf_fuse_candidates(
        content_type: str,
        bm25_hits: list[dict],
        vector_hits: list[dict],
        *,
        rrf_k: int,
        validate_metadata: bool = True,
    ) -> list[dict]:
        """按稳定 ID 合并两路排名，以 RRF 分数产生精排候选顺序。"""
        rrf_k = max(1, rrf_k)
        merged: dict[str, dict] = {}

        for source, hits in (("bm25", bm25_hits), ("vector", vector_hits)):
            seen_ids: set[str] = set()
            for rank, hit in enumerate(hits, start=1):
                item = (
                    KnowledgeService._to_item(content_type, hit["item"])
                    if source == "bm25"
                    else KnowledgeService._vector_hit_to_item(content_type, hit)
                )
                if validate_metadata and content_type == 'interview' and item.category not in QUESTION_CATEGORIES:
                    continue
                if item.id in seen_ids:
                    continue
                seen_ids.add(item.id)

                candidate = merged.get(item.id)
                if candidate is None:
                    candidate = {
                        "item": item,
                        "document": KnowledgeService._item_document(item),
                        "rrf_score": 0.0,
                        "best_rank": rank,
                        "lexical": source == 'bm25',
                    }
                    merged[item.id] = candidate
                elif source == "bm25":
                    # SQL 业务记录比向量 metadata 完整，合并时优先保留它。
                    candidate["item"] = item
                    candidate["document"] = KnowledgeService._item_document(item)

                candidate["rrf_score"] += 1.0 / (rrf_k + rank)
                candidate['lexical'] = candidate.get('lexical', False) or source == 'bm25'
                candidate["best_rank"] = min(candidate["best_rank"], rank)

        return sorted(
            merged.values(),
            key=lambda candidate: (
                -candidate["rrf_score"],
                candidate["best_rank"],
                candidate["item"].id,
            ),
        )

    @staticmethod
    async def _rerank_or_fallback(
        query: str,
        candidates: list[dict],
        final_limit: int,
    ) -> list[QuestionItem | ResourceItem]:
        """使用本地 BGE 精排；模型不可用时按 RRF 排名稳定降级。"""
        if not candidates:
            return []
        settings = get_settings()
        budget = settings.KNOWLEDGE_RERANK_CANDIDATE_LIMIT
        # Reserve up to two places for the strongest lexical evidence. Otherwise
        # weak vector matches can push a precise topic match outside a small budget.
        anchors = sorted((c for c in candidates if c.get('lexical')),
                         key=lambda c: (-term_coverage(query, c['document']), -c['rrf_score']))[:min(2, budget)]
        anchor_ids = {c['item'].id for c in anchors}
        selected = (anchors + [c for c in candidates if c['item'].id not in anchor_ids])[:budget]
        try:
            reranked = await rerank_documents(
                normalize_query(query),
                [candidate["document"] for candidate in selected],
                min(final_limit, len(selected)),
                timeout_seconds=settings.KNOWLEDGE_RERANK_TIMEOUT_SECONDS,
            )
            if reranked:
                results = []
                for rank in reranked:
                    if not 0 <= rank['index'] < len(selected) or rank['score'] < settings.KNOWLEDGE_RERANK_MIN_SCORE:
                        continue
                    item = selected[rank["index"]]["item"]
                    item.score = min(max(rank["score"], 0.0), 1.0)
                    results.append(item)
                return results
        except Exception as exc:
            logger.warning('BGE rerank unavailable error=%s candidates=%d selected=%d',
                           type(exc).__name__, len(candidates), len(selected))

        # Without a semantic judge, return actual lexical matches only. An RRF
        # winner is not necessarily relevant and must never be shown as "100%".
        lexical = sorted((candidate for candidate in candidates if candidate.get('lexical')),
                         key=lambda c: (-term_coverage(query, c['document']), -c['rrf_score']))
        if lexical:
            best_coverage = term_coverage(query, lexical[0]['document'])
            lexical = [candidate for candidate in lexical
                       if term_coverage(query, candidate['document']) == best_coverage]
        results = [candidate['item'] for candidate in lexical][:final_limit]
        if not results:
            raise HTTPException(status_code=503, detail='语义检索暂时繁忙，请稍后重试')
        for item in results:
            item.score = None
        return results

    @staticmethod
    def _item_document(item: QuestionItem | ResourceItem) -> str:
        if isinstance(item, QuestionItem):
            return "\n".join([
                item.question,
                item.topic or "",
                " ".join(item.expected_points),
            ])
        return "\n".join([
            item.name,
            item.topic or "",
            item.description or "",
            item.type or "",
        ])

    @staticmethod
    def _vector_hit_to_item(
        content_type: str,
        candidate: dict,
    ) -> QuestionItem | ResourceItem:
        metadata = candidate.get("metadata", {}) or {}
        if content_type == "interview":
            return QuestionItem(
                id=candidate["id"],
                question=metadata.get("question")
                or (candidate.get("document") or "").split("\n", 1)[0],
                category=metadata.get("category"),
                difficulty=metadata.get("difficulty"),
                topic=metadata.get("topic"),
                expected_points=[],
            )
        return ResourceItem(
            id=candidate["id"],
            name=metadata.get("name") or "",
            type=metadata.get("type"),
            url=metadata.get("url"),
            topic=metadata.get("topic"),
            description=metadata.get("description"),
        )

    @staticmethod
    def _to_item(content_type: str, obj) -> QuestionItem | ResourceItem:
        if content_type == "interview":
            return QuestionItem(
                id=obj.id,
                question=obj.question,
                category=obj.category,
                difficulty=obj.difficulty,
                topic=obj.topic,
                expected_points=obj.expected_points or [],
                created_at=obj.created_at,
            )
        return ResourceItem(
            id=obj.id,
            name=obj.name,
            type=obj.type,
            url=obj.url,
            topic=obj.topic,
            description=obj.description,
            created_at=obj.created_at,
        )
