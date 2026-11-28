"""Prepare shared search resources before accepting application requests."""
import asyncio
import logging
import time

from app.config import get_settings
from app.core.knowledge_text import search_terms
from app.llm.embedding import _get_embedding_client
from app.llm.reranker import warmup_reranker
from app.vector_store import get_vector_store


logger = logging.getLogger(__name__)


def _prepare_sync() -> dict:
    started = time.perf_counter()
    result = {'status': 'ready', 'stages': {}}
    steps = (
        ('tokenizer', lambda: bool(search_terms('缓存检索'))),
        ('vector_store', lambda: bool(get_vector_store())),
        # Construct a pooled client only. Startup must not send a dummy paid request.
        ('embedding_client', lambda: bool(_get_embedding_client())),
        ('reranker', warmup_reranker),
    )
    for name, prepare in steps:
        step = time.perf_counter()
        try:
            prepared = prepare()
            ready = bool(prepared.get('loaded')) if isinstance(prepared, dict) else bool(prepared)
            result['stages'][name] = {'ready': ready, 'duration_ms': round((time.perf_counter()-step)*1000)}
            if isinstance(prepared, dict):
                result['reranker'] = prepared
            if not ready:
                result['status'] = 'partial'
        except Exception as exc:
            result['status'] = 'partial'
            result['stages'][name] = {'ready': False, 'error': type(exc).__name__}
            logger.warning('Search preload unavailable stage=%s error=%s', name, type(exc).__name__)
    result['duration_ms'] = round((time.perf_counter()-started)*1000)
    return result


async def prepare_search_runtime() -> dict:
    if not get_settings().KNOWLEDGE_STARTUP_PRELOAD:
        return {'status': 'disabled'}
    logger.info('Search preload starting; local model loading and warmup run before startup completes')
    # Tokenization, Chroma initialization and PyTorch work must not block the loop.
    result = await asyncio.to_thread(_prepare_sync)
    logger.info('Search preload completed result=%s', result)
    return result
