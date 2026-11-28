"""Routing, arithmetic boundaries and focus changes under the 1–2/3–6/7–10 policy."""
import copy
import unittest
from unittest.mock import AsyncMock, patch

from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

from app.agents.interview_graph import (
    _current_turn_score, adjust_difficulty, build_interview_graph, decide_follow_up_node,
)
from app.agents.state import create_interview_state
from app.llm.interview_questions import generate_questions_by_llm
from app.tools.interview import generate_questions


BASE = {'question_id': 'base-0', 'question': 'HashMap 如何处理哈希冲突？',
        'category': 'technical', 'difficulty': 'medium', 'topic': 'HashMap', 'expected_points': ['链表']}
OTHER = {'question_id': 'base-1', 'question': '线程池的任务队列有什么作用？',
         'category': 'technical', 'difficulty': 'medium', 'topic': '线程池', 'expected_points': ['任务队列']}
ANSWER = '我会用链表处理冲突。'
CANDIDATE = '你提到链表，链表如何组织冲突节点？'
BASIS = {'anchor_source': 'answer', 'anchor_quote': '链表', 'gap': '没有说明节点如何组织'}


class DifficultyTests(unittest.TestCase):
    def test_continuous_average_boundaries_without_rounding(self):
        for score, expected in ((1, 'easy'), (2, 'easy'), (2.5, 'easy'), (2.99, 'easy'),
                                (3, 'medium'), (6, 'medium'), (6.5, 'medium'), (6.99, 'medium'),
                                (7, 'hard'), (8, 'hard'), (10, 'hard')):
            with self.subTest(score=score):
                self.assertEqual(adjust_difficulty('medium', score), expected)

    def test_difficulty_is_clamped_and_moves_at_most_one_level(self):
        for current, score, expected in (('easy', 1, 'easy'), ('hard', 10, 'hard'),
                                         ('hard', 1, 'medium'), ('easy', 10, 'medium'),
                                         ('invalid', 5, 'medium')):
            with self.subTest(current=current, score=score):
                self.assertEqual(adjust_difficulty(current, score), expected)

    def test_average_uses_only_current_base_and_followup(self):
        state = {'current_index': 1, 'feedbacks': [
            {'question_number': 1, 'score': 1},
            {'question_number': 2, 'score': 6},
            {'question_number': 2, 'is_follow_up': True, 'score': 7},
        ]}
        self.assertEqual(_current_turn_score(state), 6.5)
        state['feedbacks'].pop()
        self.assertEqual(_current_turn_score(state), 6)


class AdaptiveGraphTests(unittest.IsolatedAsyncioTestCase):
    async def run_interview(self, scores, *, candidate=CANDIDATE):
        scores = iter(scores)
        generation = []
        snapshots = []

        async def generate(**kwargs):
            generation.append(copy.deepcopy(kwargs))
            card = copy.deepcopy(BASE if kwargs['question_index'] == 0 else OTHER)
            card['difficulty'] = kwargs['difficulty']
            return [card]

        async def evaluate(**kwargs):
            return {'score': next(scores), 'follow_up_question': candidate,
                    'follow_up_context': copy.deepcopy(BASIS)}

        with patch('app.agents.interview_graph.generate_questions', new=generate), \
             patch('app.agents.interview_graph.evaluate_answer', new=evaluate), \
             patch('app.llm.question_focus.llm_json_call', new_callable=AsyncMock) as rewrite:
            graph = build_interview_graph().compile(checkpointer=MemorySaver())
            config = {'configurable': {'thread_id': 'adaptive-policy'}}
            await graph.ainvoke(create_interview_state(
                session_id='adaptive-policy', interview_type='technical', target_position='Java 开发工程师',
                question_mode='advanced', total_questions=2,
            ), config)
            for _ in range(5):
                state = (await graph.aget_state(config)).values
                if state['status'] == 'completed':
                    break
                await graph.ainvoke(Command(resume={'answer': ANSWER}), config)
                snapshots.append(copy.deepcopy((await graph.aget_state(config)).values))
            final = (await graph.aget_state(config)).values
        self.assertEqual(final['status'], 'completed')
        self.assertEqual(len(final['questions']), 2)
        self.assertEqual(len(generation), 2)  # No replacement question beyond the configured count.
        self.assertTrue(all(isinstance(f['score'], int) for f in final['feedbacks']))
        rewrite.assert_not_called()
        return final, generation, snapshots

    async def test_low_base_moves_to_new_focus_at_lower_difficulty(self):
        final, generation, snapshots = await self.run_interview([2, 7])
        self.assertEqual(generation[1]['difficulty'], 'easy')
        self.assertEqual(generation[1]['avoid_focus'], {'question': BASE['question'], 'topic': 'HashMap'})
        self.assertNotIn('answer', generation[1]['avoid_focus'])
        self.assertEqual(generation[1]['exclude_questions'], [BASE['question']])
        self.assertEqual(snapshots[0]['current_index'], 1)
        self.assertFalse(snapshots[0]['is_follow_up'])
        self.assertEqual(len(final['feedbacks']), 2)

    async def test_average_six_point_five_keeps_difficulty(self):
        final, generation, snapshots = await self.run_interview([6, 7, 7])
        self.assertTrue(snapshots[0]['is_follow_up'])
        self.assertEqual(snapshots[0]['current_index'], 0)
        self.assertEqual(snapshots[0]['current_question']['parent_question_id'], 'base-0')
        self.assertEqual(generation[1]['difficulty'], 'medium')
        self.assertIsNone(generation[1]['avoid_focus'])
        self.assertEqual(len(final['feedbacks']), 3)

    async def test_average_seven_raises_difficulty(self):
        _, generation, _ = await self.run_interview([6, 8, 7])
        self.assertEqual(generation[1]['difficulty'], 'hard')

    async def test_average_two_point_five_lowers_difficulty_after_followup(self):
        _, generation, _ = await self.run_interview([3, 2, 7])
        self.assertEqual(generation[1]['difficulty'], 'easy')

    async def test_high_base_ignores_candidate_and_raises_difficulty(self):
        final, generation, _ = await self.run_interview([7, 10])
        self.assertEqual(generation[1]['difficulty'], 'hard')
        self.assertTrue(all(not f['is_follow_up'] for f in final['feedbacks']))

    async def test_missing_candidate_moves_on_without_changing_mid_band_difficulty(self):
        final, generation, _ = await self.run_interview([5, 7], candidate='')
        self.assertEqual(generation[1]['difficulty'], 'medium')
        self.assertEqual(len(final['feedbacks']), 2)

    async def test_followup_cannot_recur_even_with_a_legacy_zero_counter(self):
        state = create_interview_state(session_id='legacy', interview_type='technical',
                                       target_position='Java', total_questions=1)
        state.update(is_follow_up=True, follow_up_count=0, suggested_follow_up=CANDIDATE,
                     feedbacks=[{'score': 4}])
        result = await decide_follow_up_node(state)
        self.assertEqual(result, {'next_action': 'finish', 'suggested_follow_up': None})


class FocusChangeTests(unittest.IsolatedAsyncioTestCase):
    async def test_other_favorite_focus_is_preferred_to_the_low_scoring_topic(self):
        candidates = [{'id': str(i), 'score': .9, 'document': card['question'], 'metadata': card}
                      for i, card in enumerate((BASE, OTHER))]
        with patch('app.tools.interview._favorite_question_ids', new_callable=AsyncMock, return_value=['0', '1']), \
             patch('app.tools.interview.VectorKnowledgeRepo.search_questions', new_callable=AsyncMock, return_value=candidates), \
             patch('app.tools.interview.generate_questions_by_llm', new_callable=AsyncMock) as model:
            result = await generate_questions('technical', 'Java', question_count=1, user_id='test',
                                              avoid_focus={'question': BASE['question'], 'topic': 'HashMap'})
        self.assertEqual(result[0]['topic'], '线程池')
        model.assert_not_called()

    async def test_low_score_generation_keeps_position_and_difficulty_but_changes_focus(self):
        focus = {'question': BASE['question'], 'topic': 'HashMap'}
        with patch('app.llm.interview_questions.llm_json_call', new_callable=AsyncMock,
                   return_value={'questions': [copy.deepcopy(OTHER)]}) as model:
            result = await generate_questions_by_llm('technical', 'Java 开发工程师', [], 1,
                                                      difficulty='easy', avoid_focus=focus)
        prompt = model.call_args.kwargs['system_prompt']
        self.assertIn(BASE['question'], prompt)
        self.assertIn('另一个核心考点', prompt)
        self.assertIn('Java 开发工程师', prompt)
        self.assertEqual(result[0]['difficulty'], 'easy')

    async def test_unknown_favorite_topic_falls_back_to_contextual_generation(self):
        candidate = {'id': '0', 'score': .9, 'document': OTHER['question'],
                     'metadata': {**OTHER, 'topic': ''}}
        focus = {'question': BASE['question'], 'topic': 'HashMap'}
        with patch('app.tools.interview._favorite_question_ids', new_callable=AsyncMock, return_value=['0']), \
             patch('app.tools.interview.VectorKnowledgeRepo.search_questions', new_callable=AsyncMock, return_value=[candidate]), \
             patch('app.tools.interview.generate_questions_by_llm', new_callable=AsyncMock,
                   return_value=[copy.deepcopy(OTHER)]) as model:
            await generate_questions('technical', 'Java', question_count=1, user_id='test',
                                     avoid_focus=focus, difficulty='easy')
        self.assertEqual(model.call_args.kwargs['avoid_focus'], focus)
        self.assertEqual(model.call_args.kwargs['difficulty'], 'easy')


if __name__ == '__main__':
    unittest.main()
