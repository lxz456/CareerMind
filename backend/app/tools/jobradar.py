"""China job candidates obtained through job_radar's real stdio MCP tools."""
import asyncio
import json
import logging
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlsplit

from app.config import get_settings

BACKEND = Path(__file__).resolve().parents[2]
logger = logging.getLogger(__name__)


def resolve_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else BACKEND / path


def query_arguments(position: str, recruit_type: str, limit: int) -> dict:
    if recruit_type not in {'intern', 'campus', 'social'}:
        raise ValueError('求职类型必须为实习、校招或社招')
    # 类型由下拉选项决定；岗位名称中的类型词只用于清理关键词，不能覆盖用户选择。
    keyword = re.sub(r'实习生|实习|校园招聘|社会招聘|校招|社招', '', position).strip()
    if not keyword:
        raise ValueError('请输入具体目标岗位，例如 AI产品经理')
    return {'keyword': keyword, 'recruit_type': recruit_type, 'limit': limit, 'dedupe': True}


def normalize_candidates(payload: dict) -> list[dict]:
    if payload.get('error'):
        raise RuntimeError('job_radar 岗位数据查询失败：' + str(payload['error']))
    if not isinstance(payload.get('results'), list):
        raise RuntimeError('job_radar 返回的岗位列表格式无效')
    candidates = []
    seen = set()
    for row in payload.get('results', []):
        if not isinstance(row, dict):
            continue
        title = str(row.get('title') or '').strip()
        url = str(row.get('url') or '').strip()
        parsed = urlsplit(url)
        if not title or parsed.scheme not in ('http', 'https') or not parsed.netloc:
            continue
        if row.get('availability') in ('unconfirmed_disabled', 'unconfirmed_not_seen'):
            continue
        key = row.get('id') or url
        if key in seen:
            continue
        seen.add(key)
        requirements = row.get('requirements') or ''
        if isinstance(requirements, str):
            requirements = [requirements] if requirements.strip() else []
        elif isinstance(requirements, list):
            requirements = [str(value) for value in requirements if str(value).strip()]
        else:
            requirements = []
        warnings = [str(w) for w in row.get('source_warnings', []) + row.get('field_warnings', [])]
        if payload.get('snapshot_stale'):
            warnings.append('岗位快照超过更新窗口，请核实原始招聘页面')
        if row.get('job_stale') or row.get('source_stale'):
            warnings.append('该岗位或来源观测时间较早，请核实原始招聘页面')
        metadata = {
            'job_id': str(row.get('id') or url), 'title': title,
            'company': str(row.get('company') or ''),
            'location': '、'.join(row.get('cities') or []),
            'salary_range': str(row.get('salary_range') or row.get('salary') or ''),
            'requirements': requirements, 'description': str(row.get('description') or ''),
            'source_url': url, 'source_provider': 'job_radar MCP',
            'recruit_type': row.get('recruit_type'),
            'data_as_of': payload.get('data_as_of'), 'last_seen': row.get('last_seen'),
            'text_observed_at': row.get('text_observed_at'), 'apply_end': row.get('apply_end'),
            'source_kind': row.get('source_kind'), 'availability': row.get('availability'),
            'availability_label': row.get('availability_label'),
            'source_warnings': list(dict.fromkeys(warnings)),
            'snapshot_stale': bool(payload.get('snapshot_stale')),
        }
        candidates.append({'metadata': metadata, 'document': '\n'.join([
            title, metadata['company'], metadata['location'],
            '\n'.join(requirements), metadata['description'],
        ])})
    return candidates


async def fetch_jobradar_candidates(position: str, recruit_type: str = 'intern') -> list[dict]:
    settings = get_settings()
    query = query_arguments(position, recruit_type, settings.JOBRADAR_MAX_RESULTS)
    default_python = BACKEND / '.venv-jobradar' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    python = settings.JOBRADAR_PYTHON or (str(default_python) if default_python.is_file() else sys.executable)
    data_home = resolve_path(settings.JOBRADAR_HOME).resolve()
    if not (data_home / '.active.json').is_file() and not (data_home / 'jobs.db').is_file():
        raise RuntimeError('job_radar 未准备岗位快照，请先完成数据更新')
    env = {key: value for key, value in os.environ.items() if key.upper() in {
        'SYSTEMROOT', 'WINDIR', 'PATH', 'PATHEXT', 'TEMP', 'TMP', 'USERPROFILE',
        'HOME', 'LOCALAPPDATA', 'APPDATA', 'SYSTEMDRIVE', 'COMSPEC', 'LANG',
    }}
    env.update({'JOBRADAR_HOME': str(data_home), 'PYTHONUTF8': '1'})
    command = [python, str(BACKEND / 'scripts/jobradar_mcp_bridge.py'),
        '--query-json', json.dumps(query, ensure_ascii=False),
        '--timeout', str(max(2, settings.JOBRADAR_TIMEOUT_SECONDS - 5))]
    # Windows Uvicorn reload may use SelectorEventLoop, which cannot launch
    # asyncio subprocesses. Run the bounded bridge in a worker thread instead.
    try:
        process = await asyncio.to_thread(
            subprocess.run, command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            cwd=str(BACKEND), env=env, timeout=settings.JOBRADAR_TIMEOUT_SECONDS,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0,
        )
    except subprocess.TimeoutExpired as exc:
        raise TimeoutError('job_radar MCP 岗位查询超时') from exc
    try:
        payload = json.loads(process.stdout.decode('utf-8'))
    except (ValueError, UnicodeError) as exc:
        logger.warning('job_radar MCP bridge failed exit_code=%s', process.returncode)
        raise RuntimeError('job_radar MCP 未返回有效结果，请检查独立环境安装情况') from exc
    if process.returncode or payload.get('error'):
        raise RuntimeError('job_radar MCP 查询失败：' + str(payload.get('error', '工具进程异常')))
    # MCP 负责数据库筛选；再次核对原始类型，避免异常响应混入其他招聘类型。
    candidates = [candidate for candidate in normalize_candidates(payload)
                  if candidate['metadata']['recruit_type'] == recruit_type]
    logger.info('job_radar MCP completed candidates=%d duration_ms=%s data_as_of=%s',
                len(candidates), payload.get('mcp_duration_ms'), payload.get('data_as_of'))
    return candidates
