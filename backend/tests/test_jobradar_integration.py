"""Contract and failure-path tests for the job_radar integration (no network)."""
import unittest
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from pydantic import ValidationError
from app.tools.jobradar import fetch_jobradar_candidates, normalize_candidates, query_arguments
from app.tools.jobs import search_jobs
from app.llm.job_search import rank_jobs
from app.schemas.workflow import CareerPlanningRequest


def payload(**row_changes):
    row = {'id': 'a', 'title': 'AI产品经理', 'company': '示例公司', 'cities': ['北京', '上海'],
           'url': 'https://example.com/job/1', 'requirements': '了解用户需求和数据分析',
           'recruit_type': 'intern', 'availability': 'observed_recently'}
    row.update(row_changes)
    return {'data_as_of': '2026-11-27T06:39:50Z', 'snapshot_stale': False, 'results': [row]}


class ContractTests(unittest.TestCase):
    def test_three_types_are_explicit_and_no_city_is_sent(self):
        for kind in ('intern', 'campus', 'social'):
            with self.subTest(kind=kind):
                self.assertEqual(query_arguments('AI产品经理', kind, 5),
                                 {'keyword': 'AI产品经理', 'limit': 5, 'dedupe': True, 'recruit_type': kind})

    def test_selected_type_overrides_type_words_in_title(self):
        self.assertEqual(query_arguments('AI产品经理实习生', 'social', 5)['recruit_type'], 'social')
        for title in ('AI产品经理实习生', '校招AI产品经理', 'AI产品经理社会招聘'):
            self.assertEqual(query_arguments(title, 'campus', 5)['keyword'], 'AI产品经理')

    def test_invalid_type_and_title_without_job_are_rejected(self):
        for title, kind in (('AI产品经理', 'all'), ('实习生', 'intern'), (' ', 'social')):
            with self.assertRaises(ValueError):
                query_arguments(title, kind, 5)

    def test_original_jd_and_provenance_are_preserved(self):
        item = normalize_candidates(payload())[0]['metadata']
        self.assertEqual(item['requirements'], ['了解用户需求和数据分析'])
        self.assertEqual(item['location'], '北京、上海')
        self.assertEqual(item['recruit_type'], 'intern')
        self.assertEqual(item['source_provider'], 'job_radar MCP')

    def test_invalid_link_and_disabled_source_are_excluded(self):
        self.assertEqual(normalize_candidates(payload(url='javascript:alert(1)')), [])
        self.assertEqual(normalize_candidates(payload(availability='unconfirmed_disabled')), [])
        self.assertEqual(normalize_candidates(payload(availability='unconfirmed_not_seen')), [])

    def test_stale_snapshot_is_disclosed(self):
        data = payload();data['snapshot_stale'] = True
        self.assertTrue(normalize_candidates(data)[0]['metadata']['source_warnings'])

    def test_duplicate_records_collapse(self):
        data=payload();data['results'] *= 2
        self.assertEqual(len(normalize_candidates(data)), 1)

    def test_errors_are_not_empty_success(self):
        for data in ({'error': '数据未准备'}, {'results': {}}, {}):
            with self.assertRaises(RuntimeError):normalize_candidates(data)

    def test_request_accepts_three_types_and_defaults_to_intern(self):
        for kind in ('intern', 'campus', 'social'):
            self.assertEqual(CareerPlanningRequest(resume_text='测试', target_position='产品经理', recruit_type=kind).recruit_type, kind)
        self.assertEqual(CareerPlanningRequest(resume_text='测试', target_position='产品经理').recruit_type, 'intern')

    def test_request_rejects_unknown_types_and_removed_location(self):
        for fields in ({'recruit_type': 'all'}, {'recruit_type': None}, {'target_location': 'us'}):
            with self.assertRaises(ValidationError):
                CareerPlanningRequest(resume_text='测试', target_position='产品经理', **fields)

    def test_resume_source_validation_is_preserved(self):
        with self.assertRaises(ValidationError):
            CareerPlanningRequest(resume_text='测试', resume_id='resume-1', target_position='产品经理')


class RoutingTests(unittest.IsolatedAsyncioTestCase):
    async def test_each_type_queries_mcp_and_reaches_ranking(self):
        candidates=normalize_candidates(payload())
        for kind in ('intern', 'campus', 'social'):
            with patch('app.tools.jobs.fetch_jobradar_candidates', new_callable=AsyncMock, return_value=candidates) as provider, \
                 patch('app.tools.jobs.rank_jobs', new_callable=AsyncMock, return_value={'jobs': []}) as rank:
                await search_jobs('AI产品经理', recruit_type=kind)
                provider.assert_awaited_once_with('AI产品经理', kind)
                self.assertEqual(rank.call_args.kwargs['recruit_type'], kind)

    async def test_failure_is_propagated(self):
        with patch('app.tools.jobs.fetch_jobradar_candidates', new_callable=AsyncMock, side_effect=RuntimeError('data unavailable')):
            with self.assertRaises(RuntimeError):await search_jobs('AI产品')

    async def test_empty_result_does_not_call_model(self):
        with patch('app.tools.jobs.fetch_jobradar_candidates', new_callable=AsyncMock, return_value=[]), \
             patch('app.tools.jobs.rank_jobs', new_callable=AsyncMock) as rank:
            self.assertEqual(await search_jobs('不存在岗位'), {'jobs': []})
            rank.assert_not_called()

    async def test_ranking_cannot_replace_source_fields(self):
        with patch('app.llm.job_search.llm_json_call', new_callable=AsyncMock,
                   return_value={'jobs': [{'candidate_index': 0, 'score': .8, 'reason': '测试',
                                          'title': '编造标题', 'recruit_type': 'social',
                                          'source_url': 'https://invented.example'}]}) as llm:
            result=await rank_jobs(normalize_candidates(payload()), 'AI产品经理', [], 5, 'intern')
            item=result['jobs'][0]
            self.assertEqual(item['title'], 'AI产品经理')
            self.assertEqual(item['source_url'], 'https://example.com/job/1')
            self.assertEqual(item['recruit_type'], 'intern')
            self.assertIn('招聘类型: intern', llm.call_args.kwargs['user_prompt'])
            self.assertIn('不限城市', llm.call_args.kwargs['user_prompt'])

    async def test_provider_excludes_mismatched_type_from_mcp_response(self):
        data = payload()
        data['results'].append({**data['results'][0], 'id': 'other', 'recruit_type': 'social'})
        process = subprocess.CompletedProcess([], 0, json.dumps(data).encode(), b'')
        with TemporaryDirectory() as folder:
            (Path(folder) / '.active.json').write_text('{}')
            settings = SimpleNamespace(JOBRADAR_PYTHON='', JOBRADAR_HOME=folder,
                                       JOBRADAR_MAX_RESULTS=10, JOBRADAR_TIMEOUT_SECONDS=90)
            with patch('app.tools.jobradar.get_settings', return_value=settings), \
                 patch('app.tools.jobradar.subprocess.run', return_value=process) as bridge:
                candidates = await fetch_jobradar_candidates('AI产品经理', 'intern')
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0]['metadata']['recruit_type'], 'intern')
        command = bridge.call_args.args[0]
        query = json.loads(command[command.index('--query-json') + 1])
        self.assertEqual(query['recruit_type'], 'intern')
        self.assertNotIn('city', query)


if __name__ == '__main__':
    unittest.main()
