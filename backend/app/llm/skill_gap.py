# CareerMind AI Skill Gap Analysis
#
# 路径 A 的 skill_gap 节点通过 analyze_skill_gap() 调用此处唯一一份提示词。
from app.llm.llm_client import llm_json_call
from app.core.skill_coverage import normalize_skill_gap

SKILL_GAP_SYSTEM_PROMPT = """你是资深技能分析专家。将用户当前技能与多个真实岗位的综合要求对比，识别共同能力差距。

只返回一个符合以下结构的有效 JSON 对象：
{
    "current_skills": [
        {"skill": "Python", "level": 4, "matched_resume_skills": ["Python"]},
        {"skill": "PyTorch", "level": 3, "matched_resume_skills": ["PyTorch"]}
    ],
    "required_skills": [
        {"skill": "Python", "level": 5},
        {"skill": "PyTorch", "level": 4},
        {"skill": "Docker", "level": 3},
        {"skill": "Kubernetes", "level": 3}
    ],
    "gaps": [
        {
            "skill": "Docker",
            "current_level": null,
            "required_level": 3,
            "priority": "high"
        }
    ],
    "recommendation": "针对上述差距给出具体、可执行的中文改进建议"
}

规则：
- 不生成整体匹配百分比；程序根据同一组技能等级统一计算岗位技能覆盖度
- required_skills 中 level 为岗位要求等级（1–5），每个技能只出现一次
- current_skills 中技能名称必须与 required_skills 对应项完全一致，level 为当前评估等级（0–5）
- 只列出简历或输入技能中有依据的当前技能；名称不一致但含义相近时，通过 matched_resume_skills 引用输入中的原始技能名称，不编造引用
- 简历未体现、不足以判断的技能属于待确认，gaps.current_level 使用 null，不得直接填 0 当作完全不会
- 0 分仅用于输入明确给出 0 等级的技能；不要把缺少经历描述认定为能力不足
- 当前等级优先沿用输入提供的技能等级；gaps 的等级与 current_skills 保持一致
- 综合所有提供的岗位要求；多个岗位重复出现的能力应提高优先级
- 不要只分析第一条岗位，也不要编造输入中没有依据的岗位要求
- 优先级："high" 为关键/核心技能，"medium" 为重要技能，"low" 为锦上添花
- 对差距要诚实且具体
- recommendation 只给技能与验证建议，不输出整体匹配百分比
- recommendation 必须使用简体中文；技能名和技术专有名词可以保留英文"""

async def analyze_skill_gap(
    user_skills: list[str],
    skill_levels: dict | None = None,
    job_title: str = "",
    job_requirements: list[str] | None = None,
) -> dict:
    """对比用户技能与目标岗位，返回技能差距分析 JSON。"""
    skill_levels = skill_levels or {}
    job_requirements = job_requirements or []

    user_prompt = f"""对比以下内容：

用户技能：
{user_skills}
技能等级：{skill_levels}

目标岗位：{job_title}
岗位要求：
{job_requirements}

分析用户与该目标岗位之间的技能差距。"""

    result = await llm_json_call(
        system_prompt=SKILL_GAP_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        temperature=0.3,
        operation="skill_gap",
    )
    return normalize_skill_gap(result, user_skills, skill_levels)
