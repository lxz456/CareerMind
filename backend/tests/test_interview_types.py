"""Regressions for the HR / technical / mixed interview contract."""
import re
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command
from pydantic import ValidationError
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from app.agents.interview_graph import build_interview_graph
from app.agents.state import create_interview_state
from app.api.interview import router
from app.database import Base, get_db
from app.llm.interview_questions import generate_questions_by_llm
from app.models.conversation import Conversation
from app.models.user import User
from app.repositories.conversation_repo import ConversationRepo
from app.schemas.interview import InterviewStartRequest
from app.schemas.knowledge import KnowledgeSearchRequest
from app.services.knowledge_service import KnowledgeService
from app.tools.interview import generate_questions
from app.utils.security import get_current_user_id


async def model_questions(**kwargs):
    count, kind = re.search(r'生成 (\d+) 道 (hr|technical)', kwargs['user_prompt']).groups()
    return {'questions': [
        {'question': f'{kind}面试问题{i}', 'category': 'system_design',
         'difficulty': 'easy', 'expected_points': ['说明原理']}
        for i in range(int(count))
    ]}


class ContractTests(unittest.TestCase):
    def test_only_three_modes_are_accepted_at_http_boundary(self):
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_current_user_id] = lambda: 'test-user'

        async def database():
            yield AsyncMock()

        app.dependency_overrides[get_db] = database
        with TestClient(app) as client, patch(
            'app.api.interview.InterviewService.start_session', new_callable=AsyncMock,
        ) as start:
            for mode in ('hr', 'technical', 'mixed'):
                start.return_value = {'session_id': 'test-session', 'interview_type': mode, 'status': 'in_progress'}
                response = client.post('/api/v1/interview/start', json={'interview_type': mode, 'job_title': 'AI产品经理'})
                self.assertEqual(response.status_code, 201)
            for mode in ('system_design', 'unknown'):
                response = client.post('/api/v1/interview/start', json={'interview_type': mode, 'job_title': 'AI产品经理'})
                self.assertEqual(response.status_code, 422)
            self.assertEqual(start.await_count, 3)

    def test_state_rejects_removed_mode_before_graph_execution(self):
        with self.assertRaises(ValueError):
            create_interview_state(session_id='test', interview_type='system_design', target_position='AI产品经理')

    def test_knowledge_categories_restrict_questions_but_allow_resource_types(self):
        for category in ('behavioral', 'technical', None):
            KnowledgeSearchRequest(type='interview', query='面试题', category=category)
        with self.assertRaises(ValidationError):
            KnowledgeSearchRequest(type='interview', query='面试题', category='system_design')
        self.assertEqual(KnowledgeSearchRequest(type='resource', query='课程', category='course').category, 'course')

    def test_knowledge_fusion_excludes_removed_category_from_both_recall_sources(self):
        old = SimpleNamespace(id='old', question='旧题目', category='system_design',
                              difficulty='medium', topic='', expected_points=[], created_at=None)
        vector = [{'id': 'old-vector', 'metadata': {'question': '旧向量题', 'category': 'system_design'}},
                  {'id': 'current', 'metadata': {'question': '请解释注意力机制', 'category': 'technical'}}]
        result = KnowledgeService._rrf_fuse_candidates('interview', [{'item': old}], vector, rrf_k=60)
        self.assertEqual([candidate['item'].id for candidate in result], ['current'])


class GenerationTests(unittest.IsolatedAsyncioTestCase):
    async def test_batch_mixed_generation_balances_hr_and_technical_for_odd_and_even_counts(self):
        for count in (1, 2, 3, 5, 6):
            with self.subTest(count=count), patch('app.llm.interview_questions.llm_json_call', new_callable=AsyncMock, side_effect=model_questions):
                items = await generate_questions_by_llm('mixed', 'AI产品经理', [], count, difficulty='hard')
                self.assertEqual(len(items), count)
                self.assertEqual([item['category'] for item in items],
                                 (['behavioral', 'technical'] * count)[:count])
                self.assertTrue(all(item['difficulty'] == 'hard' for item in items))

    async def test_unsupported_mode_does_not_call_model(self):
        with patch('app.llm.interview_questions.llm_json_call', new_callable=AsyncMock) as model:
            with self.assertRaises(ValueError):
                await generate_questions_by_llm('system_design', 'AI产品经理', [], 1)
            model.assert_not_called()

    async def test_sequential_mixed_generation_alternates_and_rag_uses_current_category(self):
        for question_mode in ('review', 'advanced'):
            with self.subTest(question_mode=question_mode), \
                 patch('app.tools.interview._favorite_question_ids', new_callable=AsyncMock, return_value=['favorite-1']), \
                 patch('app.tools.interview.VectorKnowledgeRepo.search_questions', new_callable=AsyncMock, return_value=[]) as search, \
                 patch('app.llm.interview_questions.llm_json_call', new_callable=AsyncMock, side_effect=model_questions):
                categories = []
                for index in range(6):
                    items = await generate_questions('mixed', 'AI产品经理', question_count=1,
                                                     question_index=index, question_mode=question_mode, user_id='test-user')
                    categories.append(items[0]['category'])
                self.assertEqual(categories, ['behavioral', 'technical'] * 3)
                self.assertEqual([call.kwargs['category'] for call in search.await_args_list],
                                 ['behavioral', 'technical'] * 3 if question_mode == 'review' else [])

    async def test_old_cached_category_is_not_selected_for_mixed_review(self):
        old = {'id': 'favorite-1', 'score': .99, 'document': '旧系统题', 'metadata': {'question': '旧系统题', 'category': 'system_design'}}
        for count in (1, 3):
            with patch('app.tools.interview.VectorKnowledgeRepo.search_questions', new_callable=AsyncMock, return_value=[old]), \
                 patch('app.tools.interview._favorite_question_ids', new_callable=AsyncMock, return_value=['favorite-1']), \
                 patch('app.llm.interview_questions.llm_json_call', new_callable=AsyncMock, side_effect=model_questions):
                items = await generate_questions('mixed', 'AI产品经理', question_count=count, user_id='test-user')
            self.assertEqual(len(items), count)
            self.assertTrue(all(item['category'] in {'behavioral', 'technical'} for item in items))
            self.assertTrue(all(item['question'] != '旧系统题' for item in items))

    async def test_three_modes_complete_graph_with_followup_and_report(self):
        for mode, expected in (('hr', ['behavioral'] * 3), ('technical', ['technical'] * 3),
                               ('mixed', ['behavioral', 'technical', 'behavioral'])):
            with self.subTest(mode=mode):
                evaluations = [{'score': 6, 'follow_up_question': '你提到关键步骤，哪一步最关键？',
                                'follow_up_context': {'anchor_source':'answer','anchor_quote':'关键步骤','gap':'没有说明具体的关键步骤'}},
                               *[{'score': 8, 'follow_up_question': ''} for _ in range(3)]]
                with patch('app.llm.interview_questions.llm_json_call', new_callable=AsyncMock, side_effect=model_questions), \
                     patch('app.agents.interview_graph.evaluate_answer', new_callable=AsyncMock,
                           side_effect=evaluations):
                    graph = build_interview_graph().compile(checkpointer=MemorySaver())
                    config = {'configurable': {'thread_id': f'mode-{mode}'}}
                    await graph.ainvoke(create_interview_state(session_id=f'mode-{mode}',
                        interview_type=mode, target_position='AI产品经理', question_mode='advanced', total_questions=3), config)
                    for _ in range(5):
                        state = (await graph.aget_state(config)).values
                        if state['status'] == 'completed':
                            break
                        await graph.ainvoke(Command(resume={'answer': '我会先明确目标，再说明关键步骤。'}), config)
                    state = (await graph.aget_state(config)).values
                self.assertEqual(state['status'], 'completed')
                self.assertEqual([item['category'] for item in state['questions']], expected)
                self.assertEqual(len(state['feedbacks']), 4)
                self.assertTrue(state['feedbacks'][1]['is_follow_up'])
                self.assertEqual(state['result']['total_score'], 8)

    async def test_history_and_session_lookup_only_include_supported_modes(self):
        # An isolated database verifies SQL filtering without touching user history.
        engine = create_async_engine('sqlite+aiosqlite:///:memory:')
        try:
            async with engine.begin() as connection:
                await connection.run_sync(Base.metadata.create_all)
            async with async_sessionmaker(engine, expire_on_commit=False)() as db:
                db.add(User(id='test-user', email='test@example.com', username='test', hashed_password='test'))
                for mode in ('hr', 'technical', 'mixed', 'system_design'):
                    db.add(Conversation(user_id='test-user', thread_id=mode, agent_type=mode, title=mode))
                await db.commit()
                rows = await ConversationRepo.list_interview_sessions(db, 'test-user')
                self.assertEqual({row.agent_type for row in rows}, {'hr', 'technical', 'mixed'})
                self.assertIsNone(await ConversationRepo.get_by_thread_and_user(db, 'system_design', 'test-user'))
                self.assertIsNotNone(await ConversationRepo.get_by_thread_and_user(db, 'technical', 'test-user'))
                self.assertEqual(await db.scalar(select(func.count()).select_from(Conversation)), 4)
        finally:
            await engine.dispose()


if __name__ == '__main__':
    unittest.main()
