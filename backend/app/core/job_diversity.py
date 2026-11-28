"""Keep the highest-ranked real job per normalized company name."""
import math
import re
import unicodedata


def company_key(value: str) -> str:
    name = re.sub(r'[\W_]+', '', unicodedata.normalize('NFKC', str(value or '')).casefold())
    for suffix in ('有限责任公司', '股份有限公司', '有限公司', '股份公司'):
        if name.endswith(suffix) and len(name) > len(suffix):
            name = name[:-len(suffix)]
            break
    return name if name not in ('未知', '未提供', '暂无', '公司信息未提供') else ''


def job_score(job: dict) -> float:
    try:
        score = float(job.get('score', 0))
        return min(1.0, max(0.0, score)) if math.isfinite(score) else 0.0
    except (TypeError, ValueError):
        return 0.0


def select_company_jobs(jobs: list[dict], limit: int | None = None) -> list[dict]:
    """Stable by score; unknown company names form one unverified group.

    Only whitespace/punctuation/case/legal suffixes are normalized. We do not
    guess parent companies or equate brands with different named employers.
    """
    if limit is not None and limit <= 0:
        return []
    selected, seen = [], set()
    for job in sorted(jobs, key=job_score, reverse=True):
        key = company_key(job.get('company', ''))
        if key in seen:
            continue
        seen.add(key)
        selected.append(job)
        if limit is not None and len(selected) >= limit:
            break
    return selected
