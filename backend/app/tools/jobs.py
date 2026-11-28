"""Search domestic jobs through job_radar MCP, filtered by recruitment type."""
from app.tools.jobradar import fetch_jobradar_candidates
from app.llm.job_search import rank_jobs


async def search_jobs(target_position: str, user_skills: list[str] | None = None,
                      recruit_type: str = "intern", top_k: int = 5) -> dict:
    candidates = await fetch_jobradar_candidates(target_position, recruit_type)
    if not candidates:
        return {'jobs': []}
    return await rank_jobs(candidates=candidates, target_position=target_position,
                           user_skills=user_skills or [], recruit_type=recruit_type, top_k=top_k)
