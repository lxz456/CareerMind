"""国内真实岗位候选集排序；名称、招聘类型和链接始终取自数据源。"""
from app.llm.llm_client import llm_json_call
from app.core.job_diversity import job_score, select_company_jobs


JOB_RANK_SYSTEM_PROMPT = """你是岗位检索结果筛选专家。给定真实职位列表和用户条件，按相关性对它们排序。

只返回一个有效的 JSON 对象：
{
    "jobs": [
        {
            "candidate_index": 0,
            "score": 0.85,
            "reason": "该岗位与用户目标相符的中文理由"
        }
    ]
}

规则：
- score 0-1，越高匹配越好
- candidate_index 必须来自提供的候选编号，不得编造或重复
- 按 score 降序排列
- 对所有提供的候选逐一评分，不只返回前几条；程序会按企业去重，每家仅保留相关度最高的一条
- 有用户技能时，reason 应引用真实技能；没有用户技能时，按目标岗位、求职类型和岗位要求说明相关性
- reason 必须使用简体中文；技术名词、公司名和职位名可以保留原文
- 招聘类型结合候选字段和任职要求判断；不能仅因标题未出现“实习”就将实习来源岗位判为非实习。如证据冲突，明确待核实
- 国内岗位不限城市，不因工作城市不同或同时列出多个城市而降低相关度
- 求职类型以独立选项为准，目标职位中的招聘类型词不覆盖该选项
- 招聘类型和快照状态不代表用户一定满足资格，也不保证岗位当前仍可投递"""


async def rank_jobs(
    candidates: list[dict],
    target_position: str,
    user_skills: list[str],
    top_k: int,
    recruit_type: str = "intern",
) -> dict:
    """使用 LLM 对工具层提供的真实岗位候选进行相关性排序。"""
    skills = ", ".join(user_skills) if user_skills else "Not specified"
    recruit_label = {"intern": "实习", "campus": "校招", "social": "社招"}.get(recruit_type, "未提供")

    candidate_lines = []
    for index, candidate in enumerate(candidates):
        metadata = candidate.get("metadata", {})
        candidate_lines.append(
            f"- 候选编号 {index}: {metadata.get('title', '')} @ {metadata.get('company', '')} "
            f"({metadata.get('location', '')}) | 薪资: {metadata.get('salary_range', '')}\n"
            f"  招聘类型: {metadata.get('recruit_type') or '未提供'} "
            f"(intern=实习/campus=校招/social=社招)\n"
            f"  描述: {candidate.get('document', '')[:500]}"
        )

    user_prompt = f"""请对以下真实岗位进行相关性排序：

目标职位：{target_position}
用户技能：{skills}
求职类型：{recruit_label}（{recruit_type}）
查询范围：国内岗位，不限城市
最终展示：最多 {top_k} 家不同企业，每家一个岗位

候选岗位：
{chr(10).join(candidate_lines)}

请对全部候选岗位给出 0 到 1 的分数，按分数降序返回。"""

    result = await llm_json_call(
        system_prompt=JOB_RANK_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        temperature=0.3,
        operation="job_rank",
    )

    def build_job(candidate: dict, score: float, reason: str) -> dict:
        """把候选索引对应的真实字段组装成稳定岗位结构。"""
        metadata = candidate.get("metadata", {})
        return {
            "job_id": metadata.get("job_id", ""),
            "title": metadata.get("title", ""),
            "company": metadata.get("company", ""),
            "location": metadata.get("location", ""),
            "salary_range": metadata.get("salary_range", ""),
            "requirements": metadata.get("requirements", []) or [],
            "description": metadata.get("description", ""),
            "source_url": metadata.get("source_url", ""),
            "score": score,
            "reason": reason,
            **{key: metadata[key] for key in (
                "source_provider", "data_as_of", "last_seen", "text_observed_at",
                "apply_end", "source_kind", "availability", "availability_label",
                "source_warnings", "snapshot_stale", "recruit_type",
            ) if key in metadata},
        }

    def job_key(candidate: dict) -> tuple[str, str, str]:
        metadata = candidate.get("metadata", {})
        return tuple(
            str(metadata.get(field, "")).strip().casefold()
            for field in ("job_id", "title", "source_url")
        )

    jobs = []
    seen_indexes = set()
    seen_jobs: set[tuple[str, str, str]] = set()
    for ranked in result.get("jobs", []):
        try:
            index = int(ranked.get("candidate_index"))
        except (TypeError, ValueError):
            continue
        if index < 0 or index >= len(candidates) or index in seen_indexes:
            continue
        seen_indexes.add(index)
        candidate = candidates[index]
        key = job_key(candidate)
        if not key[0] or key in seen_jobs:
            continue
        seen_jobs.add(key)
        score = job_score(ranked)
        job = build_job(
            candidate,
            score,
            str(ranked.get("reason", "")).strip(),
        )
        job['score_evaluated'] = True
        jobs.append(job)

    # 模型偶尔少返回或返回无效 candidate_index。此时仅按数据源原始顺序
    # 补充未选中的真实岗位，避免真实候选充足却只向前端返回一条。
    if len(select_company_jobs(jobs)) < max(top_k, 1):
        for index, candidate in enumerate(candidates):
            if index in seen_indexes:
                continue
            key = job_key(candidate)
            if not key[0] or key in seen_jobs:
                continue
            seen_indexes.add(index)
            seen_jobs.add(key)
            job = build_job(
                candidate,
                0.0,
                "数据源真实岗位补充结果，模型未返回该候选的相关性评分。",
            )
            job['score_evaluated'] = False
            jobs.append(job)

    return {"jobs": select_company_jobs(jobs, max(top_k, 1))}
