"""Company diversity and explainable skill coverage, including old result views."""
import copy
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch

from app.core.job_diversity import company_key, select_company_jobs
from app.core.skill_coverage import normalize_skill_gap
from app.llm.job_search import rank_jobs
from app.llm.skill_gap import analyze_skill_gap
from app.llm.career_plan import generate_career_plan
from app.services.workflow_service import WorkflowService
from app.agents.supervisor import supervisor_summary_node


def candidate(company, index):
    return {'metadata': {'job_id': str(index), 'title': f'Agent开发岗位{index}', 'company': company,
                         'source_url': f'https://example.com/{index}', 'requirements': ['Agent开发'],
                         'recruit_type': 'intern'}, 'document': 'Agent开发、工具调用'}


class CompanyTests(unittest.TestCase):
    def test_normalizes_name_variants_without_guessing_parent_companies(self):
        self.assertEqual(company_key(' 字节跳动 '), company_key('字节跳动有限公司'))
        self.assertEqual(company_key('ＡＣＭＥ'), company_key('acme'))
        self.assertNotEqual(company_key('腾讯'), company_key('腾讯音乐'))

    def test_legacy_jobs_choose_highest_score_and_keep_original_fields(self):
        source = [{'company':'字节跳动','score':.7,'source_url':'https://example.com/1'},
                  {'company':' 字节跳动有限公司 ','score':.96,'source_url':'https://example.com/2'},
                  {'company':'滴滴','score':.88,'source_url':'https://example.com/3'}]
        original = copy.deepcopy(source)
        result = select_company_jobs(source)
        self.assertEqual([job['source_url'] for job in result], ['https://example.com/2','https://example.com/3'])
        self.assertEqual(source, original)


class RankingTests(unittest.IsolatedAsyncioTestCase):
    async def test_rank_all_then_dedupe_even_when_model_order_is_wrong(self):
        candidates = [candidate(name,i) for i,name in enumerate(['字节跳动','字节跳动','滴滴','腾讯','阿里巴巴','美团'])]
        with patch('app.llm.job_search.llm_json_call',new_callable=AsyncMock,return_value={'jobs':[
            {'candidate_index':0,'score':.7,'reason':'普通匹配'},
            {'candidate_index':2,'score':.88,'reason':'符合岗位'},
            {'candidate_index':1,'score':.96,'reason':'该企业最相关的岗位'},
            {'candidate_index':3,'score':.86}, {'candidate_index':4,'score':.84}, {'candidate_index':5,'score':.82},
        ]}) as model:
            result = await rank_jobs(candidates,'Agent开发',[],5)
        jobs = result['jobs']
        self.assertEqual(len(jobs),5)
        self.assertEqual(len({company_key(job['company']) for job in jobs}),5)
        self.assertEqual(jobs[0]['job_id'],'1')
        self.assertEqual(jobs[0]['source_url'],'https://example.com/1')
        self.assertEqual(jobs[0]['requirements'],['Agent开发'])
        self.assertIn('全部候选',model.call_args.kwargs['user_prompt'])

    async def test_fallback_does_not_reintroduce_same_company_or_invent_more_employers(self):
        candidates = [candidate(name,i) for i,name in enumerate(['字节跳动','字节跳动','字节跳动','滴滴'])]
        with patch('app.llm.job_search.llm_json_call',new_callable=AsyncMock,
                   return_value={'jobs':[{'candidate_index':0,'score':.9}]}):
            jobs = (await rank_jobs(candidates,'Agent开发',[],5))['jobs']
        self.assertEqual([job['company'] for job in jobs],['字节跳动','滴滴'])
        self.assertFalse(jobs[1]['score_evaluated'])


class CoverageTests(unittest.TestCase):
    def test_shared_frontend_backend_cases_and_idempotency(self):
        cases = json.loads((Path(__file__).parent/'fixtures/skill_coverage_cases.json').read_text(encoding='utf-8'))
        for case in cases:
            with self.subTest(case=case['name']):
                source = copy.deepcopy(case['input'])
                result = normalize_skill_gap(source)
                self.assertEqual(result['match_percentage'],case['expected']['percentage'])
                self.assertEqual(result['coverage_summary'],case['expected']['summary'])
                self.assertEqual(normalize_skill_gap(result),result)
                self.assertEqual(source,case['input'])

    def test_resume_level_is_not_overwritten_by_gap_zero(self):
        result = normalize_skill_gap({'required_skills':[{'skill':'SQL','level':4}],
                                     'gaps':[{'skill':'SQL','current_level':0}]},['SQL'],{'SQL':3})
        self.assertEqual(result['skill_assessments'][0]['current_level'],3)
        self.assertEqual(result['match_percentage'],75)

    def test_zero_without_evidence_is_unconfirmed_and_not_a_zero_ability_claim(self):
        result = normalize_skill_gap({'required_skills':[{'skill':'用户研究','level':4}],
                                     'gaps':[{'skill':'用户研究','current_level':0}]})
        self.assertIsNone(result['gaps'][0]['current_level'])
        self.assertEqual(result['gaps'][0]['status'],'unconfirmed')
        self.assertEqual(result['coverage_summary']['unconfirmed'],1)

    def test_semantic_mapping_must_reference_an_existing_input_skill(self):
        data={'required_skills':[{'skill':'AI编程工具','level':4}],
              'current_skills':[{'skill':'AI编程工具','level':3,'matched_resume_skills':['Cursor']} ]}
        valid=normalize_skill_gap(data,['Cursor'],{'Cursor':3})
        invalid=normalize_skill_gap(data,['Python'],{'Python':4})
        self.assertEqual(valid['match_percentage'],75)
        self.assertIsNone(invalid['skill_assessments'][0]['current_level'])

    def test_duplicate_skill_names_do_not_count_twice(self):
        result=normalize_skill_gap({'required_skills':[{'skill':'SQL','level':2},{'skill':' sql ','level':4}],
                                    'current_skills':[{'skill':'Sql','level':3}]})
        self.assertEqual(result['coverage_summary']['total'],1)
        self.assertEqual(result['match_percentage'],75)


class PipelineTests(unittest.IsolatedAsyncioTestCase):
    async def test_model_percentage_is_replaced_before_learning_plan_consumes_it(self):
        raw={'match_percentage':82,'required_skills':[{'skill':'SQL','level':4}],
             'current_skills':[{'skill':'SQL','level':2}]}
        with patch('app.llm.skill_gap.llm_json_call',new_callable=AsyncMock,return_value=raw):
            result=await analyze_skill_gap(['SQL'],{'SQL':2},'产品经理',['SQL'])
        self.assertEqual(result['match_percentage'],50)
        self.assertEqual(result['metric_version'],'skill_coverage_v1')

    async def test_learning_plan_and_summary_preserve_unknown_instead_of_zero(self):
        data=normalize_skill_gap({'required_skills':[{'skill':'SQL','level':3}], 'gaps':[{'skill':'SQL','current_level':0}]})
        with patch('app.llm.career_plan.llm_json_call',new_callable=AsyncMock,return_value={}) as model:
            await generate_career_plan('产品经理',data['match_percentage'],data['gaps'])
        self.assertIn('current=待确认',model.call_args.kwargs['user_prompt'])
        summary=await supervisor_summary_node({'skill_gap_data':data})
        self.assertIn('岗位技能覆盖度',summary['final_summary'])
        self.assertIn('当前 待确认',summary['final_summary'])

    async def test_history_view_normalizes_data_without_mutating_the_saved_result(self):
        raw_gap={'match_percentage':82,'required_skills':[{'skill':'SQL','level':4}],
                 'current_skills':[{'skill':'SQL','level':2}]}
        jobs={'jobs':[{'company':'字节跳动','title':'A','score':.9},{'company':'字节跳动','title':'B','score':.8}]}
        run=SimpleNamespace(id='old',status='completed',input_data={'target_position':'产品经理'},
                            resume_result={'skills':['SQL'],'skill_levels':{'SQL':2}},job_result=jobs,
                            skill_gap_result=raw_gap,career_plan_result=None,summary='旧摘要',completed_steps=[])
        with patch('app.services.workflow_service.WorkflowRepo.get_by_id_and_user',new_callable=AsyncMock,return_value=run):
            response=await WorkflowService.get_career_planning_result(AsyncMock(),'user','old')
        self.assertEqual(len(response.job_result['jobs']),1)
        self.assertEqual(response.skill_gap_result['match_percentage'],50)
        self.assertIn('50%',response.summary)
        self.assertEqual(raw_gap['match_percentage'],82)
        self.assertEqual(len(jobs['jobs']),2)


if __name__=='__main__':
    unittest.main()
