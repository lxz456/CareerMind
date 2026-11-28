"""Path A regression: recruitment choice, graph completion and saved job provenance."""
import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from langgraph.checkpoint.memory import MemorySaver

from app.agents.graph import build_career_planning_graph
from app.agents.state import create_career_planning_state
from app.agents.supervisor import supervisor_summary_node
from app.schemas.workflow import CareerPlanningRequest
from app.services.workflow_service import WorkflowService, _workflow_error_code
from app.tools.jobradar import normalize_candidates


def close_unscheduled(run_id, coroutine):
    coroutine.close()
    return None, True


class PlanningTests(unittest.IsolatedAsyncioTestCase):
    async def test_all_types_complete_real_graph_and_preserve_all_job_sources(self):
        # Only external I/O is mocked: all graph nodes, joins, routing and summary run.
        for kind, label in (('intern', '实习'), ('campus', '校招'), ('social', '社招')):
            with self.subTest(kind=kind):
                rows = [{'id': str(i), 'title': f'AI产品经理{i}', 'company': f'示例公司{i}',
                         'cities': ['北京', '上海'], 'recruit_type': kind,
                         'url': f'https://example.com/jobs/{i}',
                         'requirements': '需求分析、SQL、用户研究'} for i in range(5)]
                candidates = normalize_candidates({'results': rows})
                with patch('app.agents.resume_agent.parse_resume_text', new_callable=AsyncMock,
                           return_value={'name': '测试用户', 'skills': ['SQL'], 'skill_levels': {'SQL': 3}}), \
                     patch('app.tools.jobs.fetch_jobradar_candidates', new_callable=AsyncMock,
                           return_value=candidates) as provider, \
                     patch('app.llm.job_search.llm_json_call', new_callable=AsyncMock,
                           return_value={'jobs': [{'candidate_index': i, 'score': .9, 'reason': '符合目标'} for i in range(5)]}), \
                     patch('app.agents.skill_gap_agent.analyze_skill_gap', new_callable=AsyncMock,
                           return_value={'match_percentage': 60, 'required_skills': [{'skill': 'SQL'}], 'gaps': []}) as gap, \
                     patch('app.agents.career_planner_agent.generate_career_plan', new_callable=AsyncMock,
                           return_value={'target_position': 'AI产品经理', 'overview': '提升需求分析能力', 'plan': []}) as plan:
                    graph = build_career_planning_graph().compile(checkpointer=MemorySaver())
                    config = {'configurable': {'thread_id': f'test-{kind}'}}
                    result = await graph.ainvoke(create_career_planning_state(
                        resume_text='测试简历', target_position='AI产品经理', recruit_type=kind,
                    ), config)
                    checkpoint = await graph.aget_state(config)
                provider.assert_awaited_once_with('AI产品经理', kind)
                self.assertIn(label, gap.call_args.kwargs['job_title'])
                self.assertEqual(plan.call_args.kwargs['recruit_type'], kind)
                self.assertEqual(checkpoint.values['recruit_type'], kind)
                self.assertEqual(set(result['completed_steps']),
                                 {'resume_analysis', 'job_search', 'skill_gap', 'career_plan', 'summary'})
                self.assertFalse(result['error_message'])
                for i, job in enumerate(result['job_results']):
                    self.assertEqual(job['recruit_type'], kind)
                    self.assertEqual(job['source_url'], rows[i]['url'])
                    self.assertIn(rows[i]['title'], result['final_summary'])
                    self.assertIn(rows[i]['url'], result['final_summary'])
                self.assertEqual(result['final_summary'].count(f'求职类型: {label}'), 5)

    async def test_start_saves_selection_and_schedules_the_same_type(self):
        db = AsyncMock()
        run = SimpleNamespace(id='run-1', created_at=datetime.now(timezone.utc), thread_id=None)
        request = CareerPlanningRequest(resume_text='测试简历', target_position='AI产品经理', recruit_type='social')
        with patch('app.services.workflow_service.WorkflowRepo.create', new_callable=AsyncMock, return_value=run) as create, \
             patch.object(WorkflowService, '_run_pipeline', new_callable=AsyncMock) as pipeline, \
             patch('app.services.workflow_service._track_pipeline', side_effect=close_unscheduled):
            response = await WorkflowService.start_career_planning(db, 'user-1', request)
        self.assertEqual(response.run_id, 'run-1')
        self.assertEqual(create.call_args.kwargs['input_data']['recruit_type'], 'social')
        self.assertNotIn('target_location', create.call_args.kwargs['input_data'])
        self.assertEqual(pipeline.call_args.kwargs['recruit_type'], 'social')
        db.commit.assert_awaited_once()

    async def test_result_and_history_return_saved_type_and_original_jobs(self):
        job = {'title': 'AI产品经理', 'recruit_type': 'campus', 'source_url': 'https://example.com/jobs/1'}
        run = SimpleNamespace(id='run-1', status='completed', progress=100,
                              input_data={'target_position': 'AI产品经理', 'recruit_type': 'campus'},
                              resume_result={}, job_result={'jobs': [job]}, skill_gap_result={},
                              career_plan_result={}, summary='规划总结', completed_steps=['summary'],
                              created_at=None, completed_at=None, error_code=None)
        with patch('app.services.workflow_service.WorkflowRepo.get_by_id_and_user', new_callable=AsyncMock, return_value=run), \
             patch('app.services.workflow_service.WorkflowRepo.list_career_plans', new_callable=AsyncMock, return_value=[run]):
            result = await WorkflowService.get_career_planning_result(AsyncMock(), 'user-1', 'run-1')
            history = await WorkflowService.list_plans(AsyncMock(), 'user-1')
        self.assertEqual(result.recruit_type, 'campus')
        self.assertEqual(result.target_position, 'AI产品经理')
        self.assertEqual(result.job_result['jobs'][0], job)
        self.assertEqual(history.plans[0].recruit_type, 'campus')

    async def test_resume_keeps_saved_type(self):
        run = SimpleNamespace(id='run-1', user_id='user-1', status='interrupted',
                              input_data={'target_position': 'AI产品经理', 'recruit_type': 'social', 'resume_text': '测试简历'},
                              thread_id='thread-1', error_code=None, error_message=None, completed_at=None)
        with patch('app.services.workflow_service.WorkflowRepo.get_plan_by_id_and_user', new_callable=AsyncMock, return_value=run), \
             patch('app.services.workflow_service.get_checkpoint_state', new_callable=AsyncMock, return_value={'recruit_type': 'social'}), \
             patch.object(WorkflowService, '_run_pipeline', new_callable=AsyncMock) as pipeline, \
             patch('app.services.workflow_service._track_pipeline', side_effect=close_unscheduled), \
             patch.object(WorkflowService, 'get_status', new_callable=AsyncMock):
            await WorkflowService.resume_career_planning(AsyncMock(), 'user-1', 'run-1')
        self.assertEqual(pipeline.call_args.kwargs['recruit_type'], 'social')
        self.assertTrue(pipeline.call_args.kwargs['resume_from_checkpoint'])

    async def test_summary_does_not_invent_missing_type_or_unsafe_link(self):
        result = await supervisor_summary_node({'job_results': [{'title': '历史岗位', 'source_url': 'javascript:alert(1)'}]})
        self.assertIn('求职类型: 未提供', result['final_summary'])
        self.assertNotIn('javascript:', result['final_summary'])


class ErrorTests(unittest.TestCase):
    def test_job_timeout_is_not_reported_as_model_timeout(self):
        self.assertEqual(_workflow_error_code('Job search failed: job_radar MCP timeout'), 'JOB_SEARCH_FAILED')
        self.assertEqual(_workflow_error_code('No matching jobs found'), 'JOB_SEARCH_NO_RESULTS')


if __name__ == '__main__':
    unittest.main()
