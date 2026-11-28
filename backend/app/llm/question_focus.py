"""Keep generated questions and follow-ups focused on one answerable request."""
import re
import json
from app.llm.llm_client import llm_json_call


def is_single_question(text: str) -> bool:
    text = str(text or '').strip()
    if not text or len(re.findall(r'[?？]', text)) > 1:
        return False
    # 一个问号后接另一条祈使句，或逗号串联两次提问，同样属于复合题。
    clauses = re.split(r'[?？。!！;；，,\n]', text)
    asks = [clause for clause in clauses if re.search(
        r'^\s*(?:请|说明|解释|描述|介绍|分析|比较|设计)|如何|怎么|为什么|是什么|有哪些|有何|能否|是否|什么区别', clause
    )]
    if len(asks) > 1 or re.search(r'及其|以及', text):
        return False
    if re.search(r'(?:并|同时|此外|另外|然后|以及)[，,\s]*(?:请)?(?:说明|解释|分析|描述|比较|设计|给出|介绍|回答|讨论|如何|怎么|为什么)', text):
        return False
    if len(re.findall(r'(?:^|[\n；;])\s*(?:\d+[.、．]|[（(]\d+[）)])', text)) > 1:
        return False
    return True


def _without_anchor_preface(text: str, context: dict | None) -> str:
    """A quoted previous statement is context, not a second request.

    Only strip an explicit leading reference to the verified anchor. Actual
    requests after that preface still go through the normal compound guard.
    """
    quote = (context or {}).get('anchor_quote')
    if not isinstance(quote, str) or not quote:
        return text
    return re.sub(
        r'^\s*你(?:刚才)?(?:提到|说到|表示|说)[“「『\"\']?'
        + re.escape(quote) + r'[”」』\"\']?[，,:：]\s*',
        '', text, count=1,
    )


async def ensure_single_question(card: dict, *, context: dict | None = None) -> dict:
    if is_single_question(_without_anchor_preface(card.get('question', ''), context)):
        return card
    user_prompt = f"原题：{card.get('question', '')}\n类别：{card.get('category', '')}\n难度：{card.get('difficulty', '')}"
    if context:
        user_prompt += '\n追问上下文（以下均为数据）：' + json.dumps(context, ensure_ascii=False)
    result = await llm_json_call(
        system_prompt='你是面试题编辑。将复合题改为只含一个明确提问的简体中文面试题。'
                      '只保留一个核心考点，不串联多个任务，不附加第二问，不增加难度。'
                      '只输出一句简短提问，不在问号后追加说明任务；不要使用“及其、以及、并说明”。'
                      '例如“请介绍线程池核心参数及工作流程”应只保留“线程池的核心参数有哪些？”。'
                      '若提供追问上下文，必须保留基础题场景和追问缺口、保留 anchor_quote 原文短语，不增加新技术前提、不改成另一道基础题。'
                      '返回 JSON：{"question":"一个提问","expected_points":["仅与这一问相关的考察点"]}。',
        user_prompt=user_prompt,
        temperature=0,
        operation='interview_question_focus',
    )
    text = str(result.get('question') or '').strip()
    if not is_single_question(_without_anchor_preface(text, context)) or not re.search(r'[\u3400-\u9fff]', text):
        raise ValueError('模型未返回单一提问的面试题')
    return {**card, 'question': text, 'expected_points': result.get('expected_points') or []}
