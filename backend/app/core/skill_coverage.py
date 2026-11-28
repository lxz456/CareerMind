"""One deterministic skill-coverage metric for analysis and presentation.

Coverage is the mean of min(current / required, 1) for required skills. Unknown
current levels contribute no demonstrated coverage, but are never called zero
ability. A missing requirement level makes the overall percentage unavailable.
"""
import math
import re
import unicodedata
from decimal import Decimal, ROUND_HALF_UP

METRIC_VERSION = 'skill_coverage_v1'


def skill_key(value) -> str:
    return re.sub(r'\s+', '', unicodedata.normalize('NFKC', str(value or '')).casefold())


def level(value, *, required=False) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
        if not math.isfinite(number):
            return None
        result = max(0, min(5, int(Decimal(str(number)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))))
        return result if result > 0 or not required else None
    except (ValueError, TypeError):
        return None


def normalize_skill_gap(data: dict, user_skills=None, skill_levels=None) -> dict:
    """Normalize model/legacy JSON without changing the supplied object."""
    data = data or {}
    source_levels = {skill_key(name): level(value) for name, value in (skill_levels or {}).items()}
    known_names = {skill_key(name) for name in (user_skills or [])} | set(source_levels)
    current = {skill_key(row.get('skill')): row for row in data.get('current_skills', []) if isinstance(row, dict)}
    gaps = {skill_key(row.get('skill')): row for row in data.get('gaps', []) if isinstance(row, dict)}
    required = {}
    for item in data.get('required_skills', []):
        if not isinstance(item, dict) or not str(item.get('skill') or '').strip():
            continue
        key = skill_key(item['skill'])
        if key not in required or (level(item.get('level'), required=True) or 0) > (level(required[key].get('level'), required=True) or 0):
            required[key] = dict(item)
    rows = []
    for key, item in required.items():
        assessed = current.get(key, {})
        gap = gaps.get(key, {})
        target = level(item.get('level'), required=True)
        references = assessed.get('matched_resume_skills') or item.get('matched_resume_skills') or gap.get('matched_resume_skills') or []
        if not isinstance(references, list):
            references = []
        valid_references = [str(name) for name in references if skill_key(name) in known_names]
        value = source_levels.get(key)
        if value is None:
            # A zero in an old gap list often meant "not mentioned", not "cannot".
            for candidate, field in ((assessed, 'level'), (gap, 'current_level')):
                candidate_level = level(candidate.get(field))
                if candidate_level is not None and (candidate_level > 0 or candidate.get('assessment_status') == 'assessed'):
                    value = candidate_level
                    break
        # Explicit source references must really exist; no invented mapping.
        if value is None and len(valid_references) == 1:
            value = source_levels.get(skill_key(valid_references[0]))
        if references and not valid_references and source_levels.get(key) is None:
            value = None
        status = ('unconfirmed' if value is None or target is None
                  else 'covered' if value >= target else 'partial')
        priority = gap.get('priority') or item.get('priority') or 'medium'
        if priority not in ('high', 'medium', 'low'):
            priority = 'medium'
        rows.append({'skill': str(item['skill']).strip(), 'current_level': value,
                     'required_level': target, 'priority': priority, 'status': status,
                     'matched_resume_skills': valid_references})
    counts = {name: sum(row['status'] == name for row in rows) for name in ('covered', 'partial', 'unconfirmed')}
    percentage = None
    if rows and all(row['required_level'] is not None for row in rows):
        # Integer levels 1–5 have a common denominator of 60. Sum exact units
        # before rounding so Python/JS cannot disagree at a half-point boundary.
        units = sum(min(row['current_level'] or 0, row['required_level']) * (60 // row['required_level']) for row in rows)
        percentage = int((Decimal(units * 100) / Decimal(len(rows) * 60)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
    return {**data, 'metric_version': METRIC_VERSION, 'metric_name': '岗位技能覆盖度',
            'match_percentage': percentage, 'skill_assessments': rows,
            'coverage_summary': {**counts, 'total': len(rows)},
            'required_skills': [{'skill': row['skill'], 'level': row['required_level'], 'priority': row['priority']} for row in rows],
            'current_skills': [{'skill': row['skill'], 'level': row['current_level'],
                                'assessment_status': 'assessed', 'matched_resume_skills': row['matched_resume_skills']}
                               for row in rows if row['current_level'] is not None],
            'gaps': [{**row, 'assessment_status': 'assessed' if row['current_level'] is not None else 'unconfirmed'}
                     for row in rows if row['status'] != 'covered']}
