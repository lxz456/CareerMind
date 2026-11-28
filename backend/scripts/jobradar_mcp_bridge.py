"""JSON subprocess bridge to a real stdio MCP server, isolated from app packages."""
import argparse
import asyncio
import json
import os
from pathlib import Path
import sys
import time


def unpack(result):
    payload = getattr(result, 'structured_content', None)
    if payload is None:
        for block in result.content:
            if block.type == 'text':
                try:
                    payload = json.loads(block.text)
                    break
                except (ValueError, TypeError):
                    pass
    if not isinstance(payload, dict):
        raise RuntimeError('job_radar MCP 返回非结构化结果')
    if getattr(result, 'is_error', False) or payload.get('error'):
        raise RuntimeError(payload.get('error', 'job_radar MCP 返回错误'))
    return payload


async def run(arguments):
    from mcp import Client
    from mcp.client.stdio import StdioServerParameters

    server = StdioServerParameters(
        command=sys.executable, args=['-m', 'jobradar.mcp_server'],
        env={'JOBRADAR_HOME': os.environ['JOBRADAR_HOME'], 'PYTHONUTF8': '1'},
    )
    async with Client(server, read_timeout_seconds=60) as client:
        listing = await client.list_tools()
        if arguments.probe:
            return {'tools': [t.name for t in listing.tools]}
        query = json.loads(arguments.query_json)
        started = time.perf_counter()
        payload = unpack(await client.call_tool('search_jobs', query))
        rows = payload.get('results', [])
        for index, row in enumerate(rows):
            if not row.get('id'):
                continue
            detail = unpack(await client.call_tool('get_job', {'job_id': row['id']}))
            details = detail.get('results') or []
            if details:
                rows[index] = {**row, **details[0]}
        payload['results'] = rows
        payload['mcp_duration_ms'] = round((time.perf_counter() - started) * 1000)
        return payload


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--query-json', default='{}')
    parser.add_argument('--probe', action='store_true')
    parser.add_argument('--timeout', type=float, default=75)
    arguments = parser.parse_args()
    os.environ.setdefault('JOBRADAR_HOME', str(Path(__file__).resolve().parents[1] / 'data/jobradar'))
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        async def bounded_run():
            return await asyncio.wait_for(run(arguments), arguments.timeout)
        payload = asyncio.run(bounded_run())
    except Exception as exc:
        print(json.dumps({'error': str(exc), 'error_type': type(exc).__name__}, ensure_ascii=False))
        return 1
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
