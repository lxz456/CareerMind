"""Check verifiable follow-up evidence and recognizable technical assumptions.

These checks do not prove semantic relevance. The model selects a gap; code
verifies literal evidence, anchoring and a finite set of named technologies.
"""
import re
from app.core.interview_policy import is_follow_up_score


TECHNOLOGIES = (
    ('MySQL', ('mysql',)), ('PostgreSQL', ('postgresql', 'postgres', 'pgsql')),
    ('SQL Server', ('sql server', 'mssql')), ('Oracle', ('oracle',)),
    ('MariaDB', ('mariadb',)), ('SQLite', ('sqlite',)), ('Redis', ('redis',)),
    ('MongoDB', ('mongodb',)), ('Kafka', ('kafka',)), ('RabbitMQ', ('rabbitmq',)),
    ('Elasticsearch', ('elasticsearch',)), ('React', ('react',)),
    ('Vue', ('vue', 'vue2', 'vue3')), ('Angular', ('angular',)),
    ('Spring', ('spring',)), ('Django', ('django',)), ('FastAPI', ('fastapi',)),
    ('PyTorch', ('pytorch', 'torch')), ('TensorFlow', ('tensorflow',)),
    ('LangChain', ('langchain',)), ('LangGraph', ('langgraph',)),
    ('Kubernetes', ('kubernetes', 'k8s')), ('Docker', ('docker',)),
    ('AWS', ('aws',)), ('Azure', ('azure',)),
    ('Java', ('java',)), ('Python', ('python',)), ('JavaScript', ('javascript',)),
)

_TECHNOLOGY_NAMES = {alias: name for name, aliases in TECHNOLOGIES for alias in aliases}
_TECHNOLOGY_NAMES['jdk'] = 'Java'
_VERSION_PATTERN = re.compile(
    r'(?<![a-z0-9_])(?P<technology>'
    + '|'.join(re.escape(alias) for alias in sorted(_TECHNOLOGY_NAMES, key=len, reverse=True))
    + r')\s*(?:版本\s*|v(?:ersion)?\s*)?(?P<version>\d+(?:\.\d+){0,3})(?![a-z0-9_.])',
    re.I,
)


def _version_references(text: str) -> set[str]:
    references = set()
    for match in _VERSION_PATTERN.finditer(text):
        name = _TECHNOLOGY_NAMES[match['technology'].lower()]
        version = match['version']
        # Java 8 and the legacy JDK 1.8 naming refer to the same major version.
        if name == 'Java' and version.startswith('1.'):
            version = version[2:]
        references.add(name + ' ' + version)
    return references


def _mentions(text, aliases):
    return any(re.search(r'(?<![a-z0-9_])' + re.escape(alias) + r'(?![a-z0-9_])', text, re.I) for alias in aliases)


def check_follow_up(question: str, answer: str, candidate: str, basis, score: int, *, target_position: str = '') -> str:
    """Empty string means accepted; otherwise return an auditable rejection code."""
    if not is_follow_up_score(score):
        return 'score_not_eligible'
    if not candidate:
        return 'no_candidate'
    if not isinstance(basis, dict):
        return 'missing_basis'
    source, quote, gap = basis.get('anchor_source'), basis.get('anchor_quote'), basis.get('gap')
    if source not in ('question', 'answer') or not isinstance(quote, str) or not 2 <= len(quote.strip()) <= 40:
        return 'invalid_anchor'
    if not isinstance(gap, str) or not gap.strip():
        return 'missing_gap'
    if source != 'answer':
        return 'answer_anchor_required'
    original = question if source == 'question' else answer
    if quote not in original:
        return 'anchor_not_in_source'
    if quote.casefold() not in candidate.casefold():
        return 'anchor_not_in_follow_up'
    confirmed_context = '\n'.join((question, answer, target_position))
    for name, aliases in TECHNOLOGIES:
        if _mentions(candidate + '\n' + gap, aliases) and not _mentions(confirmed_context, aliases):
            return 'unconfirmed_technology:' + name
    new_versions = _version_references(candidate + '\n' + gap) - _version_references(confirmed_context)
    if new_versions:
        return 'unconfirmed_version:' + sorted(new_versions)[0]
    if candidate.strip().rstrip('？?。.!！') == question.strip().rstrip('？?。.!！'):
        return 'repeated_base_question'
    return ''
