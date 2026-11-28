"""Private reference-answer ownership, persistence, races and interview reuse."""
import asyncio
from pathlib import Path
import tempfile
import unittest
from unittest.mock import AsyncMock, patch

import httpx
from fastapi import FastAPI
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from app.api.knowledge import router
from app.database import Base, get_db, _init_knowledge_fts
from app.models.user import User
from app.models.knowledge import InterviewQuestion, QuestionFavorite
from app.models.conversation import Conversation, Message
from app.repositories.vector_knowledge_repo import VectorKnowledgeRepo
from app.repositories.question_favorite_repo import QuestionFavoriteRepo
from app.services.question_answer_service import QuestionAnswerService
from app.services.question_favorite_service import QuestionFavoriteService
from app.utils.security import get_current_user_id


QUESTION='HashMap 如何处理哈希冲突？'
QID=VectorKnowledgeRepo.question_id({'category':'technical','question':QUESTION})


class AnswerTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.directory=tempfile.TemporaryDirectory(prefix='careermind-answer-tests-')
        self.path=Path(self.directory.name).resolve()
        self.assertEqual(self.path.parent,Path(tempfile.gettempdir()).resolve())
        self.engine=create_async_engine('sqlite+aiosqlite:///'+(self.path/'test.db').as_posix())
        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
            await _init_knowledge_fts(connection)
        self.sessions=async_sessionmaker(self.engine,expire_on_commit=False)
        async with self.sessions() as db:
            db.add_all([User(id=u,username=u,email=u+'@example.test',hashed_password='unused') for u in ('alice','bob')])
            db.add_all([InterviewQuestion(id=QID,question=QUESTION,category='technical',difficulty='medium',expected_points=['链表']),
                        InterviewQuestion(id='bob-only',question='另一道题',category='technical',expected_points=[])])
            db.add_all([Conversation(id=u+'-conversation',user_id=u,thread_id=u+'-session',agent_type='technical',title='test') for u in ('alice','bob')])
            await db.flush()
            db.add_all([QuestionFavorite(user_id='alice',question_id=QID),QuestionFavorite(user_id='bob',question_id=QID),
                        QuestionFavorite(user_id='bob',question_id='bob-only')])
            await db.commit()
        self.actor='alice'
        self.app=FastAPI()
        self.app.include_router(router)
        async def database():
            async with self.sessions() as db:
                try:
                    yield db
                    await db.commit()
                except Exception:
                    await db.rollback()
                    raise
        self.app.dependency_overrides[get_db]=database
        self.app.dependency_overrides[get_current_user_id]=lambda:self.actor
        self.client=httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app),base_url='http://test')

    async def asyncTearDown(self):
        await self.client.aclose()
        await self.engine.dispose()
        self.directory.cleanup()

    async def detail(self):
        return await self.client.get('/api/v1/knowledge/favorites/'+QID)

    async def generate(self):
        return await self.client.post('/api/v1/knowledge/favorites/'+QID+'/answer')

    async def add_message(self,user,answer):
        async with self.sessions() as db:
            db.add(Message(conversation_id=user+'-conversation',role='assistant',content='feedback',
                           metadata_={'question':QUESTION,'model_answer':answer,'answer':'private user answer'}))
            await db.commit()

    async def test_detail_is_read_only_and_unknown_favorites_do_not_trigger_generation(self):
        with patch('app.services.question_answer_service.generate_reference_answer',new_callable=AsyncMock) as generate:
            response=await self.detail()
            self.assertIsNone(response.json()['reference_answer'])
            self.assertEqual((await self.client.get('/api/v1/knowledge/favorites/bob-only')).status_code,404)
            self.assertEqual((await self.client.post('/api/v1/knowledge/favorites/bob-only/answer')).status_code,404)
        generate.assert_not_called()

    async def test_generated_answer_is_persisted_and_not_shared_between_accounts(self):
        with patch('app.services.question_answer_service.generate_reference_answer',new_callable=AsyncMock,return_value='Alice reference') as generate:
            first=await self.generate()
            second=await self.generate()
        self.assertEqual(first.json()['reference_answer'],'Alice reference')
        self.assertEqual(second.json()['answer_source'],'generated')
        self.assertEqual(generate.await_count,1)
        self.actor='bob'
        self.assertIsNone((await self.detail()).json()['reference_answer'])

    async def test_reuse_own_interview_answer_without_copying_another_users_reference(self):
        await self.add_message('bob','Bob private reference')
        with patch('app.services.question_answer_service.generate_reference_answer',new_callable=AsyncMock,return_value='Independent reference') as generate:
            self.assertEqual((await self.generate()).json()['reference_answer'],'Independent reference')
        self.assertEqual(generate.await_count,1)
        self.actor='bob'
        with patch('app.services.question_answer_service.generate_reference_answer',new_callable=AsyncMock) as generate:
            result=await self.generate()
        self.assertEqual(result.json()['reference_answer'],'Bob private reference')
        self.assertEqual(result.json()['answer_source'],'interview')
        generate.assert_not_called()

    async def test_archived_reference_can_be_restored_when_message_history_is_missing(self):
        async with self.sessions() as db:
            conversation=await db.get(Conversation,'alice-conversation')
            conversation.metadata_={'interview_archive':{'result':{'feedbacks':[{'question':QUESTION,'model_answer':'Archived reference'}]}}}
            await db.commit()
        with patch('app.services.question_answer_service.generate_reference_answer',new_callable=AsyncMock) as generate:
            result=await self.generate()
        self.assertEqual(result.json()['reference_answer'],'Archived reference')
        generate.assert_not_called()

    async def test_two_concurrent_requests_generate_once(self):
        async def answer(*args):
            await asyncio.sleep(.03)
            return 'Single generated reference'
        with patch('app.services.question_answer_service.generate_reference_answer',side_effect=answer) as generate:
            results=await asyncio.gather(self.generate(),self.generate())
        self.assertTrue(all(result.status_code==200 for result in results))
        self.assertEqual(generate.await_count,1)

    async def test_removal_while_generation_runs_does_not_recreate_a_favorite(self):
        async def answer(*args):
            async with self.sessions() as db:
                await db.execute(delete(QuestionFavorite).where(QuestionFavorite.user_id=='alice',QuestionFavorite.question_id==QID))
                await db.commit()
            return 'Late reference'
        with patch('app.services.question_answer_service.generate_reference_answer',side_effect=answer):
            self.assertEqual((await self.generate()).status_code,404)
        self.assertEqual((await self.detail()).status_code,404)
        self.actor='bob'
        self.assertEqual((await self.detail()).status_code,200)

    async def test_interview_reference_saved_during_generation_is_not_overwritten(self):
        async def answer(*args):
            async with self.sessions() as db:
                await QuestionFavoriteRepo.store_reference(db,'alice',QID,'Interview reference','interview')
                await db.commit()
            return 'Late generated reference'
        with patch('app.services.question_answer_service.generate_reference_answer',side_effect=answer):
            response=await self.generate()
        self.assertEqual(response.json()['reference_answer'],'Interview reference')
        self.assertEqual(response.json()['answer_source'],'interview')

    async def test_failure_can_be_retried_without_saving_placeholder_content(self):
        with patch('app.services.question_answer_service.generate_reference_answer',new_callable=AsyncMock,side_effect=ValueError('invalid')):
            self.assertEqual((await self.generate()).status_code,503)
        self.assertIsNone((await self.detail()).json()['reference_answer'])
        with patch('app.services.question_answer_service.generate_reference_answer',new_callable=AsyncMock,return_value='Recovered reference'):
            self.assertEqual((await self.generate()).json()['reference_answer'],'Recovered reference')

    async def test_answering_only_updates_already_favorited_questions(self):
        async with self.sessions() as db:
            await QuestionAnswerService.capture_interview_answer(db,'alice',{'question':QUESTION,'model_answer':'From interview'})
            await QuestionAnswerService.capture_interview_answer(db,'alice',{'question':'另一道题','model_answer':'Do not auto favorite'})
            await db.commit()
            total=await db.scalar(select(func.count()).select_from(QuestionFavorite).where(QuestionFavorite.user_id=='alice'))
        self.assertEqual(total,1)
        self.assertEqual((await self.detail()).json()['reference_answer'],'From interview')

    async def test_favoriting_after_answer_uses_feedback_even_when_question_card_comes_first(self):
        card={'question_id':'runtime','question':QUESTION,'category':'technical','difficulty':'medium','expected_points':['链表']}
        state={'questions':[card],'feedbacks':[{**card,'model_answer':'Feedback reference'}],'current_question':card}
        async with self.sessions() as db:
            with patch('app.services.question_favorite_service.get_interview_state',new_callable=AsyncMock,return_value=state):
                await QuestionFavoriteService.set_for_session(db,'alice','alice-session','runtime',True)
            await db.commit()
        self.assertEqual((await self.detail()).json()['reference_answer'],'Feedback reference')


class GeneratorTests(unittest.IsolatedAsyncioTestCase):
    async def test_plain_text_answer_with_code_does_not_require_json_escaping(self):
        from app.llm.question_answer import generate_reference_answer
        text='使用参数化查询，例如：\nSELECT * FROM users WHERE name = ?\n不要拼接用户输入。'
        with patch('app.llm.question_answer.llm_text_call',new_callable=AsyncMock,return_value=text):
            self.assertEqual(await generate_reference_answer('如何防御 SQL 注入？','technical','medium',[]),text)
        with patch('app.llm.question_answer.llm_text_call',new_callable=AsyncMock,return_value='  '):
            with self.assertRaises(ValueError):
                await generate_reference_answer('测试题','technical','medium',[])


if __name__=='__main__':
    unittest.main()
