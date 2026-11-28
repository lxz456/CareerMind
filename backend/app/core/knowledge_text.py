"""Shared, deterministic tokenization for index writes and search queries."""
from functools import lru_cache
import json
import hashlib
import re
import unicodedata

import jieba


STOP_WORDS = frozenset({
    '如何', '怎么', '怎样', '请问', '帮我', '给我', '一下', '关于', '有关',
    '想要', '请', '我', '想', '的', '了', '吗', '呢', '和', '与', '及', '以及',
    '什么', '为什么', '是否', '哪些', '一个', '一些',
})
TOKEN_RE = re.compile(r'[\u4e00-\u9fff]+|[a-z0-9][a-z0-9+#.\-]*')
ALIASES = (
    (r'检索增强生成|检索增强|(?<![a-z0-9])retrieval[ -]augmented generation(?![a-z0-9])', ' rag '),
    (r'大语言模型|大型语言模型|大模型|(?<![a-z0-9])large language models?(?![a-z0-9])', ' llm '),
    (r'提示词工程|提示工程|提示词|(?<![a-z0-9])prompt engineering(?![a-z0-9])', ' prompt '),
    (r'胡编乱造|编造事实|幻觉|(?<![a-z0-9])hallucinations?(?![a-z0-9])', ' hallucination '),
    (r'(?<![a-z0-9])c\+\+(?![a-z0-9])', ' cpp '),
    (r'(?<![a-z0-9])c#(?![a-z0-9])', ' csharp '),
)
QUESTION_RE = re.compile(r'[?？]|如何|怎么|怎样|为什么|请问|能否|是什么|有哪些|帮我|给我|推荐')
INDEX_SIGNATURE = hashlib.sha256(json.dumps(
    {'logic_version': 1, 'stop_words': sorted(STOP_WORDS), 'aliases': ALIASES},
    ensure_ascii=False, sort_keys=True).encode('utf-8')).hexdigest()[:16]


def normalize_query(value: str) -> str:
    normalized = unicodedata.normalize('NFKC', value or '').lower()
    for pattern, canonical in ALIASES:
        normalized = re.sub(pattern, canonical, normalized)
    return ' '.join(normalized.split())


@lru_cache(maxsize=4096)
def _tokens(value: str) -> tuple[str, ...]:
    normalized = normalize_query(value)
    result = []
    seen = set()
    for segment in jieba.lcut_for_search(normalized):
        for token in TOKEN_RE.findall(segment):
            token = token.strip('.-')
            if not token or token in STOP_WORDS or (len(token) == 1 and '\u4e00' <= token <= '\u9fff'):
                continue
            if token not in seen:
                result.append(token)
                seen.add(token)
    return tuple(result)


def search_terms(value: str) -> list[str]:
    return list(_tokens(value or ''))


def index_text(value) -> str:
    """SQLite UDF: JSON punctuation is discarded, keeping expected-point text."""
    if isinstance(value, str) and value.lstrip().startswith('['):
        try:
            parsed = json.loads(value)
            if isinstance(parsed, list):
                value = ' '.join(str(item) for item in parsed)
        except (ValueError, TypeError):
            pass
    return ' '.join(_tokens(str(value or '')))


def keyword_query(value: str) -> bool:
    """Only short topic lookups qualify for the exact keyword fast path."""
    return len(value.strip()) <= 48 and not QUESTION_RE.search(value) and 0 < len(search_terms(value)) <= 4


def term_coverage(query: str, document: str) -> float:
    terms = set(search_terms(query))
    return len(terms.intersection(_tokens(document))) / len(terms) if terms else 0.0


def fts_query(terms: list[str]) -> str:
    return ' OR '.join('"' + term.replace('"', '""') + '"' for term in terms)
