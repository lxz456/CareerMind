"""Search regressions: Chinese indexing, ownership, latency budgets and ranking."""
import asyncio
import threading
import time
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from sqlalchemy import delete, text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from app.config import get_settings
from app.core.knowledge_text import search_terms, index_text
from app.database import Base, _init_knowledge_fts
from app.models.user import User
from app.models.knowledge import InterviewQuestion, LearningResource, QuestionFavorite
from app.repositories.knowledge_repo import KnowledgeRepo
from app.schemas.knowledge import KnowledgeSearchRequest, QuestionItem
from app.services.knowledge_service import KnowledgeService


class SearchTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.engine = create_async_engine('sqlite+aiosqlite:///:memory:')
        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
            await _init_knowledge_fts(connection)
        self.db = async_sessionmaker(self.engine, expire_on_commit=False)()
        self.db.add_all([User(id='alice', username='alice', email='a@example.test', hashed_password='unused'),
                         User(id='bob', username='bob', email='b@example.test', hashed_password='unused')])
        self.db.add_all([
            InterviewQuestion(id='cache', question='缓存穿透如何防止？', topic='性能优化', category='technical',
                              difficulty='medium', expected_points=['布隆过滤器', '空值缓存']),
            InterviewQuestion(id='rag', question='检索增强生成如何降低幻觉？', topic='大语言模型', category='technical',
                              difficulty='easy', expected_points=['知识检索', '证据引用']),
            InterviewQuestion(id='private', question='缓存私有题目', category='technical', expected_points=[]),
            InterviewQuestion(id='unfavorited', question='缓存旧自动入库题', category='technical', expected_points=[]),
        ])
        await self.db.flush()
        self.db.add_all([QuestionFavorite(user_id='alice', question_id='cache'),
                         QuestionFavorite(user_id='alice', question_id='rag'),
                         QuestionFavorite(user_id='bob', question_id='private'),
                         LearningResource(id='resource', name='RAG 实战教程', topic='检索增强生成',
                                          type='tutorial', url='https://example.test/trusted', description='索引与召回实践')])
        await self.db.commit()

    async def asyncTearDown(self):
        await self.db.close()
        await self.engine.dispose()

    async def questions(self, query):
        return await KnowledgeRepo.search_questions_bm25(self.db, query=query, category=None,
            difficulty=None, limit=20, user_id='alice')

    async def search(self, query, kind='interview'):
        return await KnowledgeService.search_knowledge(self.db, KnowledgeSearchRequest(type=kind, query=query), 'alice')

    async def test_two_character_keywords_use_bm25_and_remain_user_scoped(self):
        rows = await self.questions('缓存')
        self.assertEqual([row['item'].id for row in rows], ['cache'])
        self.assertLess(rows[0]['bm25_score'], 0)

    async def test_expected_points_are_searchable(self):
        rows = await self.questions('布隆过滤器')
        self.assertEqual([row['item'].id for row in rows], ['cache'])

    async def test_synonyms_use_the_same_tokens_on_both_sides(self):
        self.assertEqual(search_terms('RAG'), search_terms('检索增强生成'))
        rows = await self.questions('RAG')
        self.assertEqual([row['item'].id for row in rows], ['rag'])
        rows = await self.questions('大模型')
        self.assertEqual([row['item'].id for row in rows], ['rag'])
        self.assertNotEqual(index_text('C++'), index_text('C#'))

    async def test_index_triggers_follow_update_and_delete_and_initialization_is_idempotent(self):
        question = await self.db.get(InterviewQuestion, 'cache')
        question.question = '消息队列如何保证顺序？'
        question.expected_points = ['分区键', '顺序消费']
        await self.db.commit()
        self.assertEqual(await self.questions('布隆过滤器'), [])
        self.assertEqual([r['item'].id for r in await self.questions('顺序消费')], ['cache'])
        async with self.engine.begin() as connection:
            await _init_knowledge_fts(connection)
        self.assertEqual([r['item'].id for r in await self.questions('顺序消费')], ['cache'])
        await self.db.execute(delete(InterviewQuestion).where(InterviewQuestion.id == 'cache'))
        await self.db.commit()
        self.assertEqual(await self.questions('顺序消费'), [])

    async def test_tokenizer_version_change_rebuilds_derived_indexes(self):
        await self.db.execute(text("UPDATE knowledge_search_index_meta SET value='old' WHERE key='tokenizer_signature'"))
        await self.db.execute(text('DELETE FROM interview_questions_fts'))
        await self.db.commit()
        async with self.engine.begin() as connection:
            await _init_knowledge_fts(connection)
        self.assertEqual([row['item'].id for row in await self.questions('布隆过滤器')], ['cache'])

    async def test_precise_keyword_search_avoids_both_external_embedding_and_reranking(self):
        with patch.object(KnowledgeService, '_vector_recall', new_callable=AsyncMock) as vector, \
             patch('app.services.knowledge_service.rerank_documents', new_callable=AsyncMock) as rerank:
            result = await self.search('缓存')
        self.assertEqual([item.id for item in result.results], ['cache'])
        self.assertIsNone(result.results[0].score)
        self.assertTrue(result.results[0].is_favorited)
        vector.assert_not_called()
        rerank.assert_not_called()

    async def test_vector_only_hits_are_hydrated_from_sql_and_other_users_are_excluded(self):
        hits = [{'id': identifier, 'score': .9, 'metadata': {'category': 'technical', 'question': '过时标题'}}
                for identifier in ('cache', 'private', 'unfavorited', 'missing')]
        async def rerank(query, documents, top_n, **kwargs):
            self.assertIn('布隆过滤器', documents[0])
            return [{'index': 0, 'score': .9}]
        with patch.object(KnowledgeService, '_vector_recall', new_callable=AsyncMock, return_value=hits), \
             patch('app.services.knowledge_service.rerank_documents', side_effect=rerank):
            result = await self.search('为什么会出现过时读取？')
        self.assertEqual([item.id for item in result.results], ['cache'])
        self.assertEqual(result.results[0].question, '缓存穿透如何防止？')
        self.assertIn('布隆过滤器', result.results[0].expected_points)

    async def test_vector_resource_url_and_description_come_from_sql(self):
        hits = [{'id': 'resource', 'score': .9, 'metadata': {'name': '过时资源', 'url': 'https://invalid.test'}}]
        with patch.object(KnowledgeService, '_vector_recall', new_callable=AsyncMock, return_value=hits), \
             patch('app.services.knowledge_service.rerank_documents', new_callable=AsyncMock,
                   return_value=[{'index': 0, 'score': .9}]):
            result = await self.search('怎样组织外部知识？', 'resource')
        self.assertEqual(result.results[0].url, 'https://example.test/trusted')
        self.assertEqual(result.results[0].description, '索引与召回实践')

    async def test_vector_timeout_returns_lexical_results_without_fake_percentages(self):
        async def slow(*args):
            await asyncio.sleep(10)
        settings = get_settings()
        with patch.object(settings, 'KNOWLEDGE_VECTOR_TIMEOUT_SECONDS', .02), \
             patch.object(KnowledgeService, '_vector_recall', side_effect=slow), \
             patch('app.services.knowledge_service.rerank_documents', new_callable=AsyncMock, side_effect=RuntimeError('busy')):
            start = time.perf_counter()
            result = await self.search('请解释缓存')
        self.assertLess(time.perf_counter() - start, .5)
        self.assertEqual([item.id for item in result.results], ['cache'])
        self.assertIsNone(result.results[0].score)

    async def test_low_relevance_is_empty_instead_of_filling_with_rrf_results(self):
        hits = [{'id': 'cache', 'score': .9, 'metadata': {'category': 'technical'}}]
        with patch.object(KnowledgeService, '_vector_recall', new_callable=AsyncMock, return_value=hits), \
             patch('app.services.knowledge_service.rerank_documents', new_callable=AsyncMock,
                   return_value=[{'index': 0, 'score': .001}]):
            result = await self.search('海底珊瑚养殖许可证')
        self.assertEqual(result.results, [])

    async def test_empty_meaningful_query_does_not_call_models(self):
        with patch.object(KnowledgeService, '_vector_recall', new_callable=AsyncMock) as vector:
            result = await self.search('的 和 与')
        self.assertEqual(result.results, [])
        vector.assert_not_called()

    async def test_cancelling_search_does_not_turn_into_a_successful_fallback(self):
        async def cancelled(*args):
            raise asyncio.CancelledError()
        with patch.object(KnowledgeService, '_vector_recall', side_effect=cancelled):
            with self.assertRaises(asyncio.CancelledError):
                await self.search('为什么会出现过时读取？')

    async def test_reranking_has_a_separate_candidate_budget(self):
        candidates = [{'item': QuestionItem(id=str(i), question='缓存'), 'document': '缓存',
                       'rrf_score': 1/(60+i), 'lexical': False, 'vector_score': .8}
                      for i in range(35)]
        async def rank(query, documents, top_n, **kwargs):
            self.assertEqual(len(documents), 6)
            return [{'index': index, 'score': .9} for index in range(top_n)]
        with patch('app.services.knowledge_service.rerank_documents', side_effect=rank):
            result = await KnowledgeService._rerank_or_fallback('缓存', candidates, 10)
        self.assertEqual(len(result), 6)

    async def test_small_rerank_budget_keeps_strong_lexical_evidence(self):
        candidates = [{'item': QuestionItem(id=str(i), question='游戏'), 'document': '游戏',
                       'rrf_score': .1, 'lexical': False} for i in range(20)]
        candidates.append({'item': QuestionItem(id='relevant', question='幻觉缓解'),
                           'document': 'LLM 幻觉 缓解', 'rrf_score': .01, 'lexical': True})
        async def rank(query, documents, top_n, **kwargs):
            self.assertIn('LLM 幻觉 缓解', documents)
            return [{'index': documents.index('LLM 幻觉 缓解'), 'score': .9}]
        with patch('app.services.knowledge_service.rerank_documents', side_effect=rank):
            result = await KnowledgeService._rerank_or_fallback('如何减少大模型胡编乱造？', candidates, 20)
        self.assertEqual([item.id for item in result], ['relevant'])

    async def test_busy_reranker_keeps_best_lexical_matches_instead_of_filling_with_weak_hits(self):
        candidates = [
            {'item': QuestionItem(id='weak', question='LLM 成本'), 'document': 'LLM 成本', 'rrf_score': .1, 'lexical': True},
            {'item': QuestionItem(id='good', question='LLM 幻觉'), 'document': 'LLM 幻觉', 'rrf_score': .01, 'lexical': True},
        ]
        with patch('app.services.knowledge_service.rerank_documents', new_callable=AsyncMock, side_effect=RuntimeError('busy')):
            result = await KnowledgeService._rerank_or_fallback('如何减少大模型胡编乱造？', candidates, 20)
        self.assertEqual([item.id for item in result], ['good'])


class IndexMigrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_old_trigram_index_is_rebuilt_without_losing_business_rows(self):
        engine = create_async_engine('sqlite+aiosqlite:///:memory:')
        try:
            async with engine.begin() as connection:
                await connection.run_sync(Base.metadata.create_all)
                await connection.exec_driver_sql("INSERT INTO interview_questions(id,question,category,expected_points) VALUES ('q','缓存如何淘汰？','technical','[\"最近最少使用\"]')")
                await connection.exec_driver_sql("CREATE VIRTUAL TABLE interview_questions_fts USING fts5(id UNINDEXED,question,topic,category UNINDEXED,difficulty UNINDEXED,tokenize='trigram')")
                await _init_knowledge_fts(connection)
                await _init_knowledge_fts(connection)
                count = (await connection.exec_driver_sql('SELECT count(*) FROM interview_questions')).scalar()
                hits = (await connection.exec_driver_sql("SELECT id FROM interview_questions_fts WHERE interview_questions_fts MATCH '缓存'")).scalars().all()
                self.assertEqual(count, 1)
                self.assertEqual(hits, ['q'])
        finally:
            await engine.dispose()


class EmbeddingCacheTests(unittest.TestCase):
    def test_repeated_query_reuses_embedding_and_callers_cannot_mutate_cache(self):
        from app.llm import embedding
        embedding._cached_query_embedding.cache_clear()
        response = SimpleNamespace(data=[SimpleNamespace(index=0, embedding=[.1, .2])])
        client = Mock()
        client.with_options.return_value = client
        client.embeddings.create.return_value = response
        try:
            with patch.object(embedding, '_get_embedding_client', return_value=client):
                first = embedding.embed_query('缓存')
                first[0] = 100
                self.assertEqual(embedding.embed_query('缓存'), [.1, .2])
                self.assertEqual(client.embeddings.create.call_count, 1)
                with patch.object(embedding.settings, 'EMBEDDING_MODEL', 'another-model'):
                    embedding.embed_query('缓存')
                self.assertEqual(client.embeddings.create.call_count, 2)
        finally:
            embedding._cached_query_embedding.cache_clear()


class RerankerConcurrencyTests(unittest.IsolatedAsyncioTestCase):
    async def test_repeated_inference_reuses_only_scores_not_personal_search_results(self):
        from app.llm import reranker
        reranker._compute_serialized.cache_clear()
        with patch.object(reranker, '_compute_scores', return_value=[.9]) as compute:
            first = await reranker.rerank_documents('缓存', ['缓存'], 1)
            second = await reranker.rerank_documents('缓存', ['缓存'], 1)
        self.assertEqual(first, second)
        self.assertEqual(compute.call_count, 1)
        reranker._compute_serialized.cache_clear()

    async def test_timeout_does_not_release_a_still_running_inference_slot(self):
        from app.llm import reranker
        reranker._compute_serialized.cache_clear()
        started, release = threading.Event(), threading.Event()
        def compute(*args):
            started.set()
            release.wait(3)
            return [.9]
        try:
            with patch.object(reranker, '_compute_scores', side_effect=compute):
                first = asyncio.create_task(reranker.rerank_documents('缓存', ['缓存'], 1, timeout_seconds=.03))
                await asyncio.to_thread(started.wait, 1)
                with self.assertRaises(asyncio.TimeoutError):
                    await first
                with self.assertRaises(reranker.RerankerBusyError):
                    await reranker.rerank_documents('缓存', ['缓存'], 1, timeout_seconds=.1)
        finally:
            release.set()
            await asyncio.sleep(.05)


if __name__ == '__main__':
    unittest.main()
