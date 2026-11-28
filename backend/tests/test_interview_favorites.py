"""Single-focus questions, integer scoring and user-owned favorites, with isolated SQL."""
import copy
import unittest
from unittest.mock import AsyncMock, patch

import httpx
from fastapi import FastAPI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from app.api.interview import router as interview_router
from app.api.knowledge import router as knowledge_router
from app.agents.interview_graph import build_interview_graph
from app.agents.state import create_interview_state
from app.core.interview_scoring import interview_score
from app.database import Base, get_db, _init_knowledge_fts
from app.llm.question_focus import ensure_single_question, is_single_question
from app.models.knowledge import InterviewQuestion, QuestionFavorite, LearningResource
from app.models.conversation import Conversation
from app.models.user import User
from app.repositories import KnowledgeRepo, VectorKnowledgeRepo, ConversationRepo
from app.repositories.question_favorite_repo import QuestionFavoriteRepo
from app.schemas.interview import InterviewFeedback, InterviewResult, InterviewStartRequest
from app.schemas.knowledge import KnowledgeSearchRequest
from app.services.interview_service import InterviewService
from app.services.knowledge_service import KnowledgeService
from app.services.question_favorite_service import QuestionFavoriteService
from app.tools.interview import generate_questions
from app.utils.security import get_current_user_id


CARD = {'question_id': 'runtime-1', 'question_number': 1, 'question': 'HashMap 是如何处理哈希冲突的？',
        'category': 'technical', 'difficulty': 'medium', 'topic': 'Java', 'expected_points': ['链表', '红黑树']}


def state(session_id='alice-session', card=None):
    card = copy.deepcopy(card or CARD)
    result = create_interview_state(session_id=session_id, interview_type='technical', target_position='Java开发', user_id='alice')
    result.update(status='waiting_answer', questions=[card], current_question=card, total_questions=3)
    return result


class ScoreTests(unittest.TestCase):
    def test_scale_is_exactly_one_to_ten_integers_with_half_up_rounding(self):
        for value, expected in ((0, 1), (-2, 1), (1, 1), (6.4, 6), (6.5, 7), (9.9, 10), (11, 10)):
            with self.subTest(value=value):
                self.assertEqual(interview_score(value), expected)
                self.assertIs(type(InterviewFeedback(score=value).score), int)
        for value in ('nan', 'Infinity', 'bad'):
            with self.assertRaises(ValueError): interview_score(value)

    def test_old_report_decimal_scores_and_assessment_use_the_same_integer_scale(self):
        report = InterviewResult(total_score=6.5, overall_assessment='面试表现：良好（6.5/10）。',
                                 feedbacks=[{'score': 6.5, 'question': '测试题'}])
        self.assertEqual(report.total_score, 7)
        self.assertEqual(report.feedbacks[0].score, 7)
        self.assertNotIn('6.5', report.overall_assessment)
        self.assertIn('7/10', report.overall_assessment)


class FocusTests(unittest.IsolatedAsyncioTestCase):
    async def test_one_question_mark_with_an_extra_request_is_still_compound(self):
        for text in ('HashMap如何处理冲突？请描述其扩容机制。',
                     '请解释线程池核心参数及其工作流程。',
                     '请描述一次团队分歧经历，你是如何处理的？'):
            self.assertFalse(is_single_question(text))
        self.assertTrue(is_single_question('当团队出现意见分歧时，你会如何处理？'))

    async def test_compound_question_is_rewritten_without_changing_category_or_difficulty(self):
        compound = {**CARD, 'question': '请解释 HashMap 的内部原理，并说明容量为什么是2的幂。此外，多线程下有什么问题？如何解决？'}
        self.assertFalse(is_single_question(compound['question']))
        with patch('app.llm.question_focus.llm_json_call', new_callable=AsyncMock,
                   return_value={'question': CARD['question'], 'expected_points': ['冲突处理']}) as rewrite:
            result = await ensure_single_question(compound)
        rewrite.assert_awaited_once()
        self.assertEqual(result['question'], CARD['question'])
        self.assertEqual(result['category'], 'technical')
        self.assertEqual(result['difficulty'], 'medium')
        self.assertEqual(result['expected_points'], ['冲突处理'])

    async def test_single_question_does_not_need_a_second_model_call(self):
        with patch('app.llm.question_focus.llm_json_call', new_callable=AsyncMock) as rewrite:
            self.assertEqual(await ensure_single_question(CARD), CARD)
            rewrite.assert_not_called()

    async def test_failed_rewrite_cannot_return_another_compound_question(self):
        with patch('app.llm.question_focus.llm_json_call', new_callable=AsyncMock,
                   return_value={'question': '这是什么？为什么？'}):
            with self.assertRaises(ValueError): await ensure_single_question({**CARD, 'question': '问题一？问题二？'})

    async def test_review_without_favorites_uses_model_and_never_reads_global_cache(self):
        with patch('app.tools.interview._favorite_question_ids', new_callable=AsyncMock, return_value=[]), \
             patch('app.tools.interview.VectorKnowledgeRepo.search_questions', new_callable=AsyncMock) as cache, \
             patch('app.tools.interview.generate_questions_by_llm', new_callable=AsyncMock, return_value=[copy.deepcopy(CARD)]):
            items = await generate_questions('technical', 'Java', question_count=1, user_id='alice')
        self.assertEqual(len(items), 1)
        cache.assert_not_called()

    async def test_review_filters_compound_and_other_users_cached_questions(self):
        hits = [
            {'id': 'mine', 'score': .99, 'metadata': {**CARD, 'question': '什么是HashMap？为什么？'}},
            {'id': 'someone-else', 'score': .99, 'metadata': copy.deepcopy(CARD)},
        ]
        with patch('app.tools.interview._favorite_question_ids', new_callable=AsyncMock, return_value=['mine']), \
             patch('app.tools.interview.VectorKnowledgeRepo.search_questions', new_callable=AsyncMock, return_value=hits) as cache, \
             patch('app.tools.interview.generate_questions_by_llm', new_callable=AsyncMock, return_value=[copy.deepcopy(CARD)]) as model:
            await generate_questions('technical', 'Java', question_count=1, user_id='alice')
        self.assertEqual(cache.call_args.kwargs['question_ids'], ['mine'])
        model.assert_awaited_once()

    async def test_fractional_model_score_is_normalized_before_routing_and_report(self):
        with patch('app.tools.interview.generate_questions_by_llm', new_callable=AsyncMock, return_value=[copy.deepcopy(CARD)]), \
             patch('app.agents.interview_graph.evaluate_answer', new_callable=AsyncMock,
                   side_effect=[{'score': 5.5, 'follow_up_question': '你提到链表，链表如何组织冲突节点？',
                                 'follow_up_context': {'anchor_source':'answer','anchor_quote':'链表','gap':'没有说明组织节点的机制'}},
                                {'score': 8, 'follow_up_question': ''}]):
            graph = build_interview_graph().compile(checkpointer=MemorySaver())
            config = {'configurable': {'thread_id': 'integer-score'}}
            await graph.ainvoke(create_interview_state(session_id='integer-score', interview_type='technical',
                target_position='Java', question_mode='advanced', total_questions=1), config)
            await graph.ainvoke(Command(resume={'answer': '我会用链表处理哈希冲突。'}), config)
            first = (await graph.aget_state(config)).values
            self.assertEqual(first['feedbacks'][0]['score'], 6)
            self.assertEqual(first['status'], 'waiting_answer')
            self.assertTrue(first['is_follow_up'])
            await graph.ainvoke(Command(resume={'answer': '补充回答'}), config)
            result = (await graph.aget_state(config)).values
        self.assertEqual(result['status'], 'completed')
        self.assertEqual(len(result['feedbacks']), 2)
        self.assertEqual(result['feedbacks'][0]['score'], 6)
        self.assertEqual(result['result']['total_score'], 7)

    async def test_followup_score_bands_and_one_followup_limit(self):
        for score, candidate, expected in ((1, '你提到链表，链表是什么？', False),
                                            (2, '你提到链表，链表是什么？', False),
                                            (3, '你提到链表，链表是什么？', True),
                                            (4, '你提到链表，链表如何组织冲突节点？', True),
                                            (5, '你提到链表，链表如何组织冲突节点？', True),
                                            (6, '你提到链表，链表如何组织冲突节点？', True),
                                            (6.5, '你提到链表，链表如何组织冲突节点？', False),
                                            (7, '你提到链表，链表如何组织冲突节点？', False),
                                            (7, '', False),
                                            (3, '', False),
                                            (8, '请补充一个要点。', False),
                                            (9, '请补充一个要点。', False),
                                            (10, '请补充一个要点。', False)):
            with self.subTest(score=score, has_candidate=bool(candidate)), \
                 patch('app.tools.interview.generate_questions_by_llm', new_callable=AsyncMock, return_value=[copy.deepcopy(CARD)]), \
                 patch('app.agents.interview_graph.evaluate_answer', new_callable=AsyncMock,
                       side_effect=lambda **kwargs: {'score': score, 'follow_up_question': candidate,
                           'follow_up_context': {'anchor_source':'answer','anchor_quote':'链表','gap':'没有说明相关机制'}}) as evaluate:
                graph = build_interview_graph().compile(checkpointer=MemorySaver())
                config = {'configurable': {'thread_id': f'band-{score}'}}
                await graph.ainvoke(create_interview_state(session_id=f'band-{score}', interview_type='technical',
                    target_position='Java', question_mode='advanced', total_questions=1), config)
                await graph.ainvoke(Command(resume={'answer': '我会用链表处理哈希冲突。'}), config)
                first = (await graph.aget_state(config)).values
                self.assertEqual(first['is_follow_up'], expected)
                self.assertEqual(first['status'], 'waiting_answer' if expected else 'completed')
                if expected:
                    await graph.ainvoke(Command(resume={'answer': '追问回答'}), config)
                    final = (await graph.aget_state(config)).values
                    self.assertEqual(final['status'], 'completed')
                    self.assertEqual(len(final['feedbacks']), 2)
                self.assertEqual(evaluate.await_count, 2 if expected else 1)


class FavoriteTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.engine = create_async_engine('sqlite+aiosqlite:///:memory:')
        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
            await _init_knowledge_fts(connection)
        self.db = async_sessionmaker(self.engine, expire_on_commit=False)()
        self.db.add_all([User(id=user, username=user, email=f'{user}@example.com', hashed_password='test') for user in ('alice', 'bob')])
        self.db.add_all([Conversation(user_id=user, thread_id=f'{user}-session', agent_type='technical', title='test') for user in ('alice', 'bob')])
        await self.db.commit()
        self.app = FastAPI()
        self.app.include_router(interview_router); self.app.include_router(knowledge_router)
        self.app.dependency_overrides[get_current_user_id] = lambda: 'alice'
        async def database():
            try:
                yield self.db
                await self.db.commit()
            except Exception:
                await self.db.rollback()
                raise
        self.app.dependency_overrides[get_db] = database
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app), base_url='http://test')
        self.vector_patch = patch('app.services.knowledge_ingestion_service.VectorKnowledgeRepo.upsert_questions', new_callable=AsyncMock, return_value=1)
        self.vector = self.vector_patch.start()
        self.state_patch = patch('app.services.question_favorite_service.get_interview_state', new_callable=AsyncMock,
                                 side_effect=lambda session: state(session))
        self.state_patch.start()

    async def asyncTearDown(self):
        self.state_patch.stop(); self.vector_patch.stop()
        await self.client.aclose(); await self.db.close(); await self.engine.dispose()

    async def test_favorite_is_explicit_idempotent_and_survives_session_refresh(self):
        self.assertEqual((await self.client.get('/api/v1/knowledge/favorites')).json()['total'], 0)
        url = '/api/v1/interview/alice-session/questions/runtime-1/favorite'
        first = await self.client.put(url)
        self.assertEqual(first.status_code, 200)
        self.assertTrue(first.json()['is_favorited'])
        self.assertEqual((await self.client.put(url)).status_code, 200)
        self.assertEqual(await self.db.scalar(select(func.count()).select_from(InterviewQuestion)), 1)
        self.assertEqual(await self.db.scalar(select(func.count()).select_from(QuestionFavorite)), 1)
        listed = (await self.client.get('/api/v1/knowledge/favorites')).json()
        self.assertEqual(listed['questions'][0]['question'], CARD['question'])
        with patch('app.services.interview_service.get_interview_state', new_callable=AsyncMock, return_value=state()):
            refreshed = await self.client.get('/api/v1/interview/alice-session/feedback')
        self.assertTrue(refreshed.json()['current_question']['is_favorited'])
        await self.client.delete(url)
        self.assertEqual((await self.client.get('/api/v1/knowledge/favorites')).json()['total'], 0)

    async def test_users_cannot_save_each_others_sessions_or_forge_question_ids(self):
        self.assertEqual((await self.client.put('/api/v1/interview/bob-session/questions/runtime-1/favorite')).status_code, 404)
        self.assertEqual((await self.client.put('/api/v1/interview/alice-session/questions/forged/favorite')).status_code, 404)
        self.assertEqual(await self.db.scalar(select(func.count()).select_from(QuestionFavorite)), 0)
        self.vector.assert_not_called()

    async def test_removal_is_per_user_and_does_not_delete_shared_question(self):
        alice = await self.client.put('/api/v1/interview/alice-session/questions/runtime-1/favorite')
        knowledge_id = alice.json()['knowledge_id']
        self.app.dependency_overrides[get_current_user_id] = lambda: 'bob'
        self.assertEqual((await self.client.get('/api/v1/knowledge/favorites')).json()['total'], 0)
        await self.client.put('/api/v1/interview/bob-session/questions/runtime-1/favorite')
        self.app.dependency_overrides[get_current_user_id] = lambda: 'alice'
        self.assertEqual((await self.client.delete(f'/api/v1/knowledge/favorites/{knowledge_id}')).status_code, 204)
        self.assertEqual((await self.client.get('/api/v1/knowledge/favorites')).json()['total'], 0)
        self.app.dependency_overrides[get_current_user_id] = lambda: 'bob'
        self.assertEqual((await self.client.get('/api/v1/knowledge/favorites')).json()['total'], 1)
        self.assertIsNotNone(await self.db.get(InterviewQuestion, knowledge_id))

    async def test_unfavorited_legacy_questions_never_show_or_trigger_vector_search(self):
        self.db.add(InterviewQuestion(id='old-auto', question='HashMap旧自动题', category='technical', expected_points=[]))
        await self.db.commit()
        with patch('app.services.knowledge_service.VectorKnowledgeRepo.search_questions', new_callable=AsyncMock) as vector:
            result = await self.client.post('/api/v1/knowledge/search', json={'type': 'interview', 'query': 'HashMap'})
        self.assertEqual(result.json()['results'], [])
        vector.assert_not_called()
        self.assertEqual((await self.client.get('/api/v1/knowledge/favorites')).json()['total'], 0)

    async def test_bm25_like_and_vector_search_are_scoped_to_favorites(self):
        response = await self.client.put('/api/v1/interview/alice-session/questions/runtime-1/favorite')
        own_id = response.json()['knowledge_id']
        self.db.add(InterviewQuestion(id='bob-private', question='HashMap Bob私有收藏题', category='technical', expected_points=[]))
        await self.db.flush()
        await QuestionFavoriteRepo.add(self.db, 'bob', 'bob-private'); await self.db.commit()
        for query in ('HashMap', '冲突'):
            rows = await KnowledgeRepo.search_questions_bm25(self.db, query=query, category=None, difficulty=None, limit=20, user_id='alice')
            self.assertEqual([hit['item'].id for hit in rows], [own_id])
        async def ranked(query, candidates, limit): return [candidate['item'] for candidate in candidates[:limit]]
        malicious = [{'id': 'bob-private', 'metadata': {'question': 'Bob私有收藏', 'category': 'technical'}}]
        with patch('app.services.knowledge_service.VectorKnowledgeRepo.search_questions', new_callable=AsyncMock, return_value=malicious) as vector, \
             patch.object(KnowledgeService, '_rerank_or_fallback', side_effect=ranked):
            result = await self.client.post('/api/v1/knowledge/search', json={'type': 'interview', 'query': '如何理解HashMap冲突？'})
        self.assertEqual([item['id'] for item in result.json()['results']], [own_id])
        self.assertEqual(vector.call_args.kwargs['question_ids'], [own_id])

    async def test_starting_and_answering_does_not_automatically_add_questions(self):
        before = state('fresh')
        with patch('app.services.interview_service.start_interview_graph', new_callable=AsyncMock, return_value=before):
            started = await InterviewService.start_session(self.db, 'alice', InterviewStartRequest(interview_type='technical', job_title='Java'))
        await self.db.commit()
        self.assertFalse(started.current_question.is_favorited)
        self.assertEqual(await self.db.scalar(select(func.count()).select_from(InterviewQuestion)), 0)
        self.vector.assert_not_called()
        after = copy.deepcopy(before)
        after['questions'].append({**CARD, 'question_id': 'runtime-2', 'question': '什么是Java接口？'})
        after['feedbacks'] = [{**CARD, 'answer': '测试回答', 'score': 7}]
        async def stream(*args): yield {'type': 'evaluation_completed'}
        with patch('app.services.interview_service.get_interview_state', new_callable=AsyncMock, side_effect=[before, after]), \
             patch('app.services.interview_service.stream_interview_answer', side_effect=stream):
            events = await InterviewService.stream_answer(self.db, 'alice', 'alice-session', '测试回答')
            output = [event async for event in events]
        self.assertEqual(output[-1]['type'], 'session_updated')
        self.assertEqual(await self.db.scalar(select(func.count()).select_from(InterviewQuestion)), 0)
        self.vector.assert_not_called()

    async def test_archived_question_can_be_favorited_after_checkpoint_removal(self):
        conversation = await ConversationRepo.get_by_thread_and_user(self.db, 'alice-session', 'alice')
        conversation.metadata_ = {'interview_archive': {'result': {'feedbacks': [{**CARD, 'score': 7}]}}}
        await self.db.commit()
        with patch('app.services.question_favorite_service.get_interview_state', new_callable=AsyncMock, return_value=None):
            response = await self.client.put('/api/v1/interview/alice-session/questions/runtime-1/favorite')
        self.assertEqual(response.status_code, 200)
        self.assertEqual((await self.client.get('/api/v1/knowledge/favorites')).json()['total'], 1)
