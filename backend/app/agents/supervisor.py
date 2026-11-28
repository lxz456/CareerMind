"""路径 A 的确定性汇总节点，不调用 LLM，也不负责自主调度其他节点。"""
from app.agents.state import CareerPlanningState
from urllib.parse import urlsplit


async def supervisor_summary_node(state: CareerPlanningState) -> dict:
    """汇总并行简历/岗位节点及后续差距、规划节点的已有结果。"""
    resume = state.get("resume_data") or {}
    jobs = state.get("job_results") or []
    gaps = state.get("skill_gap_data") or {}
    plan = state.get("career_plan_data") or {}

    summary_parts = []

    # ---- Part 1: Resume Analysis ----
    if resume:
        name = resume.get("name") or "候选人"
        skills = resume.get("skills", [])
        summary_parts.append(f"## 简历分析\n- 姓名: {name}\n- 技能: {', '.join(skills[:15])}")
        if resume.get("overall_assessment"):
            summary_parts.append(f"- 评估: {resume['overall_assessment']}")
        if state.get("target_position"):
            summary_parts.append(f"- 目标岗位: {state['target_position']}")

    # ---- Part 2: Job Matches ----
    if jobs:
        summary_parts.append(f"\n## 岗位搜索结果（{len(jobs)} 个）")
        for job in jobs:
            score_text = f"{round(job.get('score', 0) * 100)}%" if job.get('score_evaluated') is not False else '待评估'
            recruit_label = {"intern": "实习", "campus": "校招", "social": "社招"}.get(
                job.get("recruit_type"), "未提供"
            )
            summary_parts.append(
                f"- **{job.get('title', 'N/A')}** @ {job.get('company', 'N/A')} "
                f"(相关度: {score_text})\n  求职类型: {recruit_label}"
            )
            source_url = str(job.get("source_url") or "").strip()
            parsed = urlsplit(source_url)
            if parsed.scheme in {"http", "https"} and parsed.netloc:
                summary_parts.append(f"  原始链接: {source_url}")
            summary_parts.append(f"  推荐理由: {job.get('reason', '')}")

    # ---- Part 3: Skill Gaps ----
    if gaps:
        pct = gaps.get("match_percentage")
        coverage = f'{pct:.0f}%' if pct is not None else '待确认'
        summary_parts.append(f"\n## 技能差距分析\n- 岗位技能覆盖度: {coverage}")
        for g in gaps.get("gaps", [])[:5]:
            summary_parts.append(
                f"- **{g.get('skill')}**: 当前 {g.get('current_level') if g.get('current_level') is not None else '待确认'} → "
                f"要求 {g.get('required_level') if g.get('required_level') is not None else '待确认'} (优先级: {g.get('priority', '中')})"
            )
        if gaps.get("recommendation"):
            summary_parts.append(f"- 建议: {gaps['recommendation']}")

    # ---- Part 4: Career Plan ----
    if plan:
        summary_parts.append(f"\n## 学习规划\n- 总时长: {plan.get('total_months', 0)} 个月")
        summary_parts.append(f"- 概述: {plan.get('overview', '')}")
        milestones = plan.get("key_milestones", [])
        if milestones:
            summary_parts.append("- 关键节点:")
            for m in milestones[:3]:
                summary_parts.append(f"  - {m}")

    summary = "\n".join(summary_parts) if summary_parts else "暂无分析结果"

    return {
        "final_summary": summary,
        "completed_steps": ["summary"],
    }
