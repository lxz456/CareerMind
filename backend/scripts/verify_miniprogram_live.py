"""Opt-in real-model smoke test using synthetic content in isolated local DBs.

Run from backend/: venv/Scripts/python.exe scripts/verify_miniprogram_live.py
Never reads historical answers or sends existing user records to a model.
Only the public test result is printed; passwords/tokens/env values stay private.
"""
import asyncio
import json
import os
from pathlib import Path
import secrets
import sys
import time


ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS = ROOT / 'tmp' / 'miniprogram_20261128'
ARTIFACTS.mkdir(parents=True, exist_ok=True)
run_id = secrets.token_hex(5)
os.environ['DATABASE_URL'] = 'sqlite+aiosqlite:///' + (ARTIFACTS / f'live-{run_id}.db').as_posix()
os.environ['CHECKPOINT_DB_PATH'] = str(ARTIFACTS / f'checkpoint-{run_id}.db')
os.environ['CHECKPOINT_DATABASE_URL'] = ''
os.environ['CLOUD_RUN_MODE'] = 'false'
os.environ['INTERVIEW_VECTOR_SEARCH_ENABLED'] = 'false'
os.environ['KNOWLEDGE_STARTUP_PRELOAD'] = 'false'
sys.path.insert(0, str(ROOT / 'backend'))

import httpx
from app.interview_app import app


async def main():
    started = time.perf_counter()
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://synthetic', timeout=300) as client:
            auth = await client.post('/api/v1/auth/register', json={
                'username': 'mini_smoke_' + run_id, 'email': f'mini-{run_id}@example.invalid',
                'password': secrets.token_urlsafe(24)})
            auth.raise_for_status()
            client.headers['Authorization'] = 'Bearer ' + auth.json()['access_token']
            response = await client.post('/api/v1/interview/start', json={
                'interview_type': 'hr', 'job_title': 'AI 产品经理实习生', 'question_mode': 'advanced',
                'difficulty_mode': 'fixed', 'difficulty': 'easy', 'question_count': 1})
            response.raise_for_status(); session = response.json(); sid = session['session_id']
            answers = [
                '这是合成练习案例。我设计过一个 AI 面试练习产品，先把高校求职者缺少陪练、难以发现回答缺口作为需求假设。首期优先做岗位配置、逐题回答、结构化反馈和报告复盘，再用少量任务测试观察用户能否完成练习。评分方面先定义标准，人工给样本判档，再对比模型评分，记录误判原因，用留出样本验证修改效果。这个案例没有真实商业数据，我不会把模型自评当成真实用户效果。',
                '针对刚才的项目，我会先确定一项核心任务是否完成，再把失败定位到生成内容、交互流程或接口异常。以评分为例，我会整理不同质量的合成回答，人工依据同一标准标注，再记录模型高估或低估的具体依据。修改后用没有参与调试的样本复测，并在报告中分别说明规则校验结果与语义评估结果。'
            ]
            rounds = []
            for answer in answers:
                question = session['current_question']
                saved = await client.put(f'/api/v1/interview/{sid}/questions/{question["question_id"]}/favorite')
                saved.raise_for_status()
                response = await client.post(f'/api/v1/interview/{sid}/answer/sync', json={
                    'question_id': question['question_id'], 'answer': answer})
                response.raise_for_status(); session = response.json()
                feedback = session.get('last_feedback') or {}
                rounds.append({'question': question['question'], 'follow_up': question['is_follow_up'],
                               'score': feedback.get('score'), 'status': session['status']})
                if session['status'] == 'completed': break
            if session['status'] != 'completed': raise RuntimeError('The one-question interview did not complete')
            restored = await client.get(f'/api/v1/interview/{sid}/feedback'); restored.raise_for_status()
            favorites = await client.get('/api/v1/knowledge/favorites'); favorites.raise_for_status()
            own_id = favorites.json()['questions'][0]['id']
            detail = await client.get('/api/v1/knowledge/favorites/' + own_id); detail.raise_for_status()
            history = await client.get('/api/v1/interview/sessions'); history.raise_for_status()
            assert restored.json()['result'] == session['result']
            assert detail.json()['reference_answer']
            assert history.json()['total'] == 1
            result = {'content': 'synthetic_only', 'transport': 'in_process_HTTP_sync', 'status': session['status'],
                      'rounds': rounds, 'total_score': session['result']['total_score'],
                      'favorites': favorites.json()['total'], 'reference_answer_saved': True,
                      'history_restored': True, 'elapsed_seconds': round(time.perf_counter() - started, 2)}
            (ARTIFACTS / 'live-result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
            print(json.dumps({key: value for key, value in result.items() if key != 'rounds'}, ensure_ascii=True))


if __name__ == '__main__':
    asyncio.run(main())
