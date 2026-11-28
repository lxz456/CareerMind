"""Follow-up traceability and post-rewrite checks on the reported regression."""
import unittest
from unittest.mock import AsyncMock, patch

from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

from app.core.interview_followup import check_follow_up
from app.agents.state import create_interview_state
from app.agents.interview_graph import build_interview_graph
from app.llm.question_focus import ensure_single_question


BASE='在安全评估中，WAF 与数据库对 SQL 输入的解析不一致可能造成什么问题？'
ANSWER='我会检查内联注释，但没有说明适用条件。'
BASIS={'anchor_source':'answer','anchor_quote':'内联注释','gap':'没有解释适用条件'}
GOOD='你刚才提到内联注释，它的适用条件是什么？'
BAD='MySQL 内联注释的版本号机制是如何工作的？'
CARD={'question_id':'base','question':BASE,'category':'technical','difficulty':'medium','expected_points':[]}


class EvidenceTests(unittest.TestCase):
    def test_reported_mysql_specialization_is_rejected(self):
        self.assertEqual(check_follow_up(BASE,ANSWER,BAD,BASIS,6),'unconfirmed_technology:MySQL')

    def test_anchored_followup_is_accepted_without_requiring_the_base_question_wording(self):
        self.assertEqual(check_follow_up(BASE,ANSWER,GOOD,BASIS,6),'')

    def test_confirmed_position_can_supply_a_platform_context(self):
        self.assertEqual(check_follow_up(BASE,ANSWER,BAD,BASIS,6,target_position='MySQL 数据库工程师'),'')

    def test_only_answer_anchored_middle_band_followups_are_allowed(self):
        question='网络延迟不稳定时，怎样判断时间差异的测量是否可靠？'
        basis={'anchor_source':'question','anchor_quote':'时间差异','gap':'用户表示不会，需要先确认基本概念'}
        for score in (1, 2, 7, 10):
            self.assertEqual(check_follow_up(question,'我不会','时间差异测量的基本原理是什么？',basis,score),
                             'score_not_eligible')
        self.assertEqual(check_follow_up(question,'有一些测量结果','时间差异测量的基本原理是什么？',basis,3),
                         'answer_anchor_required')

    def test_fabricated_anchor_and_missing_basis_are_rejected(self):
        self.assertEqual(check_follow_up(BASE,ANSWER,GOOD,None,6),'missing_basis')
        self.assertEqual(check_follow_up(BASE,ANSWER,BAD,{**BASIS,'anchor_quote':'版本条件注释'},6),'anchor_not_in_source')

    def test_candidate_must_retain_the_selected_anchor(self):
        self.assertEqual(check_follow_up(BASE,ANSWER,'事务隔离级别是如何实现的？',BASIS,6),'anchor_not_in_follow_up')

    def test_an_invented_gap_cannot_establish_a_new_platform(self):
        self.assertEqual(check_follow_up(BASE,ANSWER,GOOD,{**BASIS,'gap':'未说明 MySQL 版本号'},6),
                         'unconfirmed_technology:MySQL')

    def test_known_language_does_not_confirm_a_specific_version(self):
        basis={'anchor_source':'answer','anchor_quote':'链表','gap':'没有说明转换条件'}
        self.assertEqual(check_follow_up('Java HashMap 如何处理冲突？','使用链表处理冲突。',
                         '链表在 JDK 1.8 中何时转为红黑树？',basis,5), 'unconfirmed_version:Java 8')

    def test_known_database_does_not_confirm_a_specific_version(self):
        basis={'anchor_source':'answer','anchor_quote':'索引','gap':'没有说明索引特点'}
        self.assertEqual(check_follow_up('MySQL 索引如何工作？','我使用索引加速查询。',
                         'MySQL8.0 中索引的特点是什么？',basis,5), 'unconfirmed_version:MySQL 8.0')

    def test_explicit_version_is_allowed_with_equivalent_java_naming(self):
        basis={'anchor_source':'answer','anchor_quote':'链表','gap':'没有说明转换条件'}
        self.assertEqual(check_follow_up('Java 8 的 HashMap 如何处理冲突？','使用链表处理冲突。',
                         '链表在 JDK 1.8 中何时转为红黑树？',basis,5), '')

    def test_empty_candidate_and_repeated_base_are_not_followups(self):
        self.assertEqual(check_follow_up(BASE,ANSWER,'',{},6),'no_candidate')
        basis={'anchor_source':'answer','anchor_quote':'数据库','gap':'需要基础澄清'}
        self.assertEqual(check_follow_up(BASE,'我了解数据库',BASE,basis,3),'repeated_base_question')


class RewriteTests(unittest.IsolatedAsyncioTestCase):
    async def test_quoted_answer_with_whether_is_context_not_a_second_request(self):
        quote='先验证内联注释能否被识别'
        text=f'你提到“{quote}”，具体会怎样构造测试来验证当前 SQL 解析器能否识别内联注释？'
        with patch('app.llm.question_focus.llm_json_call',new_callable=AsyncMock) as rewrite:
            result=await ensure_single_question({**CARD,'question':text},context={'anchor_quote':quote})
        self.assertEqual(result['question'],text)
        rewrite.assert_not_called()

    async def test_quoted_answer_preface_does_not_hide_two_actual_requests(self):
        quote='内联注释能否被识别'
        text=f'你提到“{quote}”，如何验证？请描述测试结果。'
        with patch('app.llm.question_focus.llm_json_call',new_callable=AsyncMock,
                   return_value={'question':GOOD,'expected_points':[]}) as rewrite:
            await ensure_single_question({**CARD,'question':text},context={'anchor_quote':quote})
        rewrite.assert_awaited_once()

    async def test_rewrite_receives_base_answer_and_gap(self):
        context={'base_question':BASE,'candidate_answer':ANSWER,**BASIS}
        with patch('app.llm.question_focus.llm_json_call',new_callable=AsyncMock,
                   return_value={'question':GOOD,'expected_points':[]}) as rewrite:
            result=await ensure_single_question({**CARD,'question':'内联注释如何起作用？它适用于哪些情况？'},context=context)
        self.assertEqual(result['question'],GOOD)
        self.assertIn(BASE,rewrite.call_args.kwargs['user_prompt'])
        self.assertIn(ANSWER,rewrite.call_args.kwargs['user_prompt'])
        self.assertIn(BASIS['gap'],rewrite.call_args.kwargs['user_prompt'])

    async def _run(self,candidate,rewrite_result=None,basis=None):
        evaluation={'score':6,'follow_up_question':candidate,'follow_up_context':basis if basis is not None else BASIS}
        with patch('app.agents.interview_graph.generate_questions',new_callable=AsyncMock,return_value=[dict(CARD)]), \
             patch('app.agents.interview_graph.evaluate_answer',new_callable=AsyncMock,return_value=evaluation), \
             patch('app.llm.question_focus.llm_json_call',new_callable=AsyncMock,
                   return_value={'question':rewrite_result or GOOD,'expected_points':[]}) as rewrite:
            graph=build_interview_graph().compile(checkpointer=MemorySaver())
            config={'configurable':{'thread_id':'followup-context'}}
            await graph.ainvoke(create_interview_state(session_id='followup-context',interview_type='technical',
                target_position='安全工程师',question_mode='advanced',total_questions=1),config)
            await graph.ainvoke(Command(resume={'answer':ANSWER}),config)
            state=(await graph.aget_state(config)).values
        return state,rewrite

    async def test_invalid_assumption_skips_followup_without_another_model_call(self):
        state,rewrite=await self._run(BAD)
        self.assertEqual(state['status'],'completed')
        self.assertEqual(state['feedbacks'][0]['follow_up_review']['reason'],'unconfirmed_technology:MySQL')
        rewrite.assert_not_called()

    async def test_single_question_rewrite_is_checked_again_for_new_assumptions(self):
        state,rewrite=await self._run('内联注释如何起作用？它适用于哪些情况？',BAD)
        self.assertEqual(state['status'],'completed')
        self.assertEqual(state['feedbacks'][0]['follow_up_review']['reason'],'unconfirmed_technology:MySQL')
        rewrite.assert_awaited_once()

    async def test_valid_followup_keeps_its_parent_and_does_not_add_a_model_call(self):
        state,rewrite=await self._run(GOOD)
        self.assertTrue(state['is_follow_up'])
        self.assertEqual(state['current_question']['parent_question_id'],'base')
        self.assertEqual(state['current_question']['question'],GOOD)
        self.assertTrue(state['feedbacks'][0]['follow_up_review']['accepted'])
        rewrite.assert_not_called()


if __name__=='__main__':
    unittest.main()
