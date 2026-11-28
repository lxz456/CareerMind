"""Fixed/adaptive mode contracts, graph behavior and persisted history."""
import copy
import unittest
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.agents.interview_graph import build_interview_graph, next_question_node
from app.agents.state import create_interview_state
from app.api.interview import router
from app.database import Base, get_db
from app.models.user import User
from app.repositories.conversation_repo import ConversationRepo
from app.schemas.interview import InterviewSessionResponse, InterviewStartRequest
from app.services.interview_service import InterviewService, _persist_answer_result, _session_response
from app.utils.security import get_current_user_id


CARD = {'question_id': 'base', 'question': 'HashMap 如何处理哈希冲突？',
        'category': 'technical', 'topic': 'HashMap', 'difficulty': 'medium', 'expected_points': ['链表']}
ANSWER = '我会使用链表处理冲突。'
BASIS = {'anchor_source': 'answer', 'anchor_quote': '链表', 'gap': '没有说明节点如何组织'}


class ModeContractTests(unittest.TestCase):
    def test_api_accepts_both_modes_and_all_fixed_levels_and_rejects_invalid_values(self):
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_current_user_id] = lambda: 'test'
        async def database():
            yield AsyncMock()
        app.dependency_overrides[get_db] = database
        with TestClient(app) as client, patch('app.api.interview.InterviewService.start_session',
                                               new_callable=AsyncMock) as start:
            start.return_value = {'session_id': 'test', 'interview_type': 'technical', 'status': 'in_progress'}
            for mode in ('fixed', 'adaptive'):
                for level in ('easy', 'medium', 'hard'):
                    response = client.post('/api/v1/interview/start', json={
                        'interview_type': 'technical', 'job_title': 'Java',
                        'difficulty_mode': mode, 'difficulty': level,
                    })
                    self.assertEqual(response.status_code, 201)
                    self.assertEqual(start.call_args.args[2].difficulty_mode, mode)
                    self.assertEqual(start.call_args.args[2].difficulty, level)
            for extra in ({'difficulty_mode': 'random'}, {'difficulty': 'expert'}):
                response = client.post('/api/v1/interview/start', json={
                    'interview_type': 'technical', 'job_title': 'Java', **extra,
                })
                self.assertEqual(response.status_code, 422)
            self.assertEqual(start.await_count, 6)

    def test_legacy_requests_and_archives_default_to_adaptive(self):
        request = InterviewStartRequest(interview_type='hr', job_title='产品经理')
        self.assertEqual(request.difficulty_mode, 'adaptive')
        archive = InterviewSessionResponse.model_validate({
            'session_id': 'old', 'interview_type': 'hr', 'status': 'completed',
        })
        self.assertEqual(archive.difficulty_mode, 'adaptive')
        with self.assertRaises(ValueError):
            create_interview_state(session_id='bad', interview_type='hr', target_position='产品经理', difficulty_mode='random')


class ModeGraphTests(unittest.IsolatedAsyncioTestCase):
    async def test_fixed_levels_survive_low_scores_followups_and_graph_recreation(self):
        for level in ('easy', 'medium', 'hard'):
            with self.subTest(level=level):
                generated, evaluations = [], iter((2, 5, 8, 9))
                async def generate(**kwargs):
                    generated.append(kwargs)
                    return [{**CARD, 'question_id': f"base-{kwargs['question_index']}", 'difficulty': kwargs['difficulty']}]
                async def evaluate(**kwargs):
                    return {'score': next(evaluations), 'follow_up_question': '你提到链表，链表如何组织冲突节点？',
                            'follow_up_context': copy.deepcopy(BASIS)}
                with patch('app.agents.interview_graph.generate_questions', new=generate), \
                     patch('app.agents.interview_graph.evaluate_answer', new=evaluate):
                    checkpoint = MemorySaver()
                    graph = build_interview_graph().compile(checkpointer=checkpoint)
                    config = {'configurable': {'thread_id': level}}
                    await graph.ainvoke(create_interview_state(
                        session_id=level, interview_type='technical', target_position='Java',
                        difficulty=level, difficulty_mode='fixed', total_questions=3,
                    ), config)
                    await graph.ainvoke(Command(resume={'answer': ANSWER}), config)
                    first = (await graph.aget_state(config)).values
                    self.assertEqual(first['current_index'], 1)
                    self.assertEqual(first['difficulty'], level)
                    # A fresh runtime can restore the saved mode and original level.
                    graph = build_interview_graph().compile(checkpointer=checkpoint)
                    await graph.ainvoke(Command(resume={'answer': ANSWER}), config)
                    followup = (await graph.aget_state(config)).values
                    self.assertTrue(followup['is_follow_up'])
                    self.assertEqual(followup['current_question']['difficulty'], level)
                    self.assertEqual(followup['current_question']['parent_question_id'], 'base-1')
                    await graph.ainvoke(Command(resume={'answer': ANSWER}), config)
                    await graph.ainvoke(Command(resume={'answer': ANSWER}), config)
                    final = (await graph.aget_state(config)).values
                self.assertEqual(final['status'], 'completed')
                self.assertEqual(final['initial_difficulty'], level)
                self.assertEqual(final['difficulty_mode'], 'fixed')
                self.assertEqual([item['difficulty'] for item in generated], [level] * 3)
                self.assertEqual(len(final['feedbacks']), 4)
                self.assertEqual(_session_response(final).difficulty_mode, 'fixed')

    async def test_legacy_checkpoint_without_mode_keeps_adaptive_behavior(self):
        state = create_interview_state(session_id='old', interview_type='technical', target_position='Java', total_questions=2)
        state.pop('difficulty_mode')
        state.pop('initial_difficulty')
        state.update(questions=[copy.deepcopy(CARD)], current_question=copy.deepcopy(CARD),
                     feedbacks=[{'question_number': 1, 'score': 7}])
        with patch('app.agents.interview_graph.get_stream_writer', return_value=lambda _: None), \
             patch('app.agents.interview_graph.generate_questions', new_callable=AsyncMock,
                   return_value=[copy.deepcopy(CARD)]):
            result = await next_question_node(state)
        self.assertEqual(result['difficulty'], 'hard')
        self.assertEqual(_session_response(state).initial_difficulty, 'medium')


class ModeHistoryTests(unittest.IsolatedAsyncioTestCase):
    async def test_mode_roundtrip_from_creation_through_archive_and_checkpoint_loss(self):
        engine = create_async_engine('sqlite+aiosqlite:///:memory:')
        factory = async_sessionmaker(engine, expire_on_commit=False)
        try:
            async with engine.begin() as connection:
                await connection.run_sync(Base.metadata.create_all)
            async with factory() as db:
                db.add(User(id='test', username='test', email='test@example.com', hashed_password='test'))
                await db.commit()
                async def start_graph(**kwargs):
                    state = create_interview_state(**kwargs)
                    state.update(status='waiting_answer', questions=[{**CARD, 'difficulty': 'hard'}],
                                 current_question={**CARD, 'difficulty': 'hard'})
                    return state
                with patch('app.services.interview_service.start_interview_graph',
                           new_callable=AsyncMock, side_effect=start_graph) as start:
                    response = await InterviewService.start_session(db, 'test', InterviewStartRequest(
                        interview_type='technical', job_title='Java', difficulty_mode='fixed', difficulty='hard', question_count=1,
                    ))
                    before = await start_graph(**start.call_args.kwargs)
                self.assertEqual(response.difficulty_mode, 'fixed')
                self.assertEqual(response.initial_difficulty, 'hard')
                session_id = response.session_id
                await db.commit()
            async with factory() as db:
                conversation = await ConversationRepo.get_by_thread_and_user(db, session_id, 'test')
                self.assertEqual(conversation.metadata_['interview_config'], {
                    'difficulty_mode': 'fixed', 'initial_difficulty': 'hard',
                })
                with patch('app.services.interview_service.get_interview_state', new_callable=AsyncMock, return_value=None):
                    unavailable = await InterviewService.list_sessions(db, 'test')
                self.assertEqual(unavailable['sessions'][0]['difficulty_mode'], 'fixed')
                after = {**before, 'status': 'completed',
                         'feedbacks': [{**CARD, 'difficulty': 'hard', 'question_number': 1, 'score': 9, 'answer': ANSWER}],
                         'result': {'total_score': 9, 'overall_assessment': '完成'}}
                await _persist_answer_result(db, conversation, before, after, ANSWER, 0)
                await db.commit()
            async with factory() as db:
                with patch('app.services.interview_service.get_interview_state', new_callable=AsyncMock) as checkpoint:
                    checkpoint.side_effect = AssertionError('Completed archives must not need a checkpoint')
                    restored = await InterviewService.get_feedback(db, 'test', session_id)
                    history = await InterviewService.list_sessions(db, 'test')
                    self.assertEqual(restored.difficulty_mode, 'fixed')
                    self.assertEqual(restored.initial_difficulty, 'hard')
                    self.assertEqual(history['sessions'][0]['initial_difficulty'], 'hard')
                    checkpoint.assert_not_called()
        finally:
            await engine.dispose()


if __name__ == '__main__':
    unittest.main()
