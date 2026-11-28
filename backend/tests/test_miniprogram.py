"""Mobile transports exercise the real graph and SQL, with synthetic model output."""
import asyncio
import copy
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import httpx
from fastapi import FastAPI
from langgraph.checkpoint.memory import MemorySaver
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from app.agents import interview_graph as graph_module
from app.api.interview import router
from app.core.cloud_runtime import validate_cloud_runtime
from app.database import Base, get_db
from app.models.user import User
from app.models.conversation import Message
from app.services.interview_service import InterviewService, _lock_for
from app.utils.security import get_current_user_id
from app.utils.sse import encode_with_heartbeat


class MobileApiTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.engine = create_async_engine('sqlite+aiosqlite:///:memory:')
        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        self.db = async_sessionmaker(self.engine, expire_on_commit=False)()
        self.db.add(User(id='mobile', username='mobile', email='mobile@example.invalid', hashed_password='synthetic'))
        await self.db.commit()
        self.scores = iter((5, 8, 9))
        async def generate(**kwargs):
            return [{'question_id': 'base-' + str(kwargs['question_index']),
                     'question': 'HashMap 如何处理哈希冲突？', 'topic': 'HashMap',
                     'category': 'technical', 'difficulty': kwargs['difficulty'], 'expected_points': ['链表']}]
        async def evaluate(**kwargs):
            return {'score': next(self.scores), 'strengths': ['指出冲突处理结构'], 'improvements': ['补充条件'],
                    'model_answer': '可使用链表组织冲突节点。', 'comments': '合成测试反馈',
                    'follow_up_question': '你提到链表，链表如何组织冲突节点？',
                    'follow_up_context': {'anchor_source': 'answer', 'anchor_quote': '链表', 'gap': '没有说明节点组织'}}
        self.patches = [patch.object(graph_module, 'generate_questions', new=generate),
                        patch.object(graph_module, 'evaluate_answer', new=evaluate),
                        patch.object(graph_module, 'interview_graph', graph_module.build_interview_graph().compile(checkpointer=MemorySaver()))]
        for item in self.patches: item.start()
        app = FastAPI(); app.include_router(router)
        app.dependency_overrides[get_current_user_id] = lambda: 'mobile'
        async def database():
            try:
                yield self.db
                await self.db.commit()
            except BaseException:
                await self.db.rollback()
                raise
        app.dependency_overrides[get_db] = database
        self.app = app
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://synthetic')

    async def asyncTearDown(self):
        await self.client.aclose(); await self.db.close(); await self.engine.dispose()
        for item in reversed(self.patches): item.stop()

    async def start(self):
        response = await self.client.post('/api/v1/interview/start', json={ 'interview_type': 'technical', 'job_title': 'Java',
            'question_mode': 'advanced', 'difficulty_mode': 'fixed', 'difficulty': 'easy', 'question_count': 2 })
        self.assertEqual(response.status_code, 201)
        return response.json()

    async def test_sync_and_sse_share_followup_progress_restore_and_integer_report(self):
        session = await self.start(); session_id = session['session_id']; q1 = session['current_question']['question_id']
        url = f'/api/v1/interview/{session_id}'
        first = await self.client.post(url + '/answer/sync', json={'question_id': q1, 'answer': '使用链表处理冲突。'})
        self.assertEqual(first.status_code, 200)
        followup = first.json(); self.assertTrue(followup['current_question']['is_follow_up'])
        self.assertEqual(followup['last_feedback']['score'], 5)
        restored = (await self.client.get(url + '/feedback')).json()
        self.assertEqual(restored['last_feedback']['question_id'], q1)
        stale = await self.client.post(url + '/answer/sync', json={'question_id': q1, 'answer': '重复回答'})
        self.assertEqual(stale.status_code, 409)
        streamed = await self.client.post(url + '/answer', json={'question_id': followup['current_question']['question_id'], 'answer': '链表按节点连接。'})
        self.assertEqual(streamed.status_code, 200); self.assertIn(': connected', streamed.text)
        import json
        events = [json.loads(block[6:]) for block in streamed.text.split('\n\n') if block.startswith('data: ')]
        updated = events[-1]['session']; self.assertEqual(updated['current_question']['question_number'], 2)
        self.assertEqual(updated['current_question']['difficulty'], 'easy')
        completed = (await self.client.post(url + '/answer/sync', json={'question_id': updated['current_question']['question_id'], 'answer': '使用链表组织节点。'})).json()
        self.assertEqual(completed['status'], 'completed')
        self.assertEqual(completed['answered_count'], 3)
        self.assertTrue(all(isinstance(row['score'], int) for row in completed['result']['feedbacks']))
        self.assertEqual((await self.client.get(url + '/feedback')).json()['result'], completed['result'])
        self.assertEqual(await self.db.scalar(select(func.count()).select_from(Message)), 6)
        self.app.dependency_overrides[get_current_user_id] = lambda: 'another-account'
        self.assertEqual((await self.client.get(url + '/feedback')).status_code, 404)
        self.assertEqual((await self.client.post(url + '/answer/sync', json={'question_id': q1, 'answer': '越权回答'})).status_code, 404)

    async def test_history_is_committed_before_final_stream_event_and_lock_closes(self):
        session = await self.start(); sid = session['session_id']
        stream = await InterviewService.stream_answer(self.db, 'mobile', sid, '使用链表处理冲突。', session['current_question']['question_id'])
        try:
            async for event in stream:
                if event.get('session'):
                    self.assertFalse(self.db.in_transaction())
                    break
        finally:
            await stream.aclose()
        self.assertFalse(_lock_for(sid).locked())


class HeartbeatTests(unittest.IsolatedAsyncioTestCase):
    async def test_slow_model_sends_keepalive_and_iterator_is_closed_on_disconnect(self):
        closed = asyncio.Event()
        async def slow():
            try:
                await asyncio.sleep(20)
                yield {'type': 'progress'}
            finally:
                closed.set()
        stream = encode_with_heartbeat(slow(), interval=.005)
        self.assertEqual(await anext(stream), ': connected\n\n')
        self.assertEqual(await anext(stream), ': ping\n\n')
        await stream.aclose()
        self.assertTrue(closed.is_set())


class CloudGuardTests(unittest.TestCase):
    def test_ephemeral_storage_and_placeholder_secrets_are_rejected(self):
        good = dict(CLOUD_RUN_MODE=True, DATABASE_URL='postgresql+psycopg://user:pass@database.invalid/careermind',
                    CHECKPOINT_DATABASE_URL='postgresql://user:pass@database.invalid/careermind',
                    JWT_SECRET_KEY='a' * 40, DASHSCOPE_API_KEY='synthetic-key', INTERVIEW_VECTOR_SEARCH_ENABLED=False)
        validate_cloud_runtime(SimpleNamespace(**good))
        for bad in ({'DATABASE_URL': 'sqlite+aiosqlite:///tmp/volatile.db'}, {'CHECKPOINT_DATABASE_URL': ''},
                    {'JWT_SECRET_KEY': 'careermind-dev-secret'}, {'INTERVIEW_VECTOR_SEARCH_ENABLED': True}):
            with self.subTest(bad=list(bad)), self.assertRaises(ValueError):
                validate_cloud_runtime(SimpleNamespace(**{**good, **bad}))

    def test_interview_entrypoint_imports_without_loading_heavy_features(self):
        import subprocess, sys
        source = '''import builtins
original = builtins.__import__
def guarded(name, *args, **kwargs):
    if name.split('.')[0] in ('chromadb', 'torch', 'transformers', 'fitz', 'docx', 'job_radar'):
        raise ImportError('Heavy dependency imported: ' + name)
    return original(name, *args, **kwargs)
builtins.__import__ = guarded
import app.interview_app
print('interview profile imported')
'''
        result = subprocess.run([sys.executable, '-c', source], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])
