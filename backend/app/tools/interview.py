"""Reusable interview tools for deterministic graphs and future agents."""
import logging
import re
import uuid
import unicodedata
from difflib import SequenceMatcher

from app.config import get_settings
from app.core.interview_types import INTERVIEW_TYPES, MIXED_INTERVIEW_TYPES, QUESTION_CATEGORIES, TYPE_TO_CATEGORY
from app.llm.interview_questions import generate_questions_by_llm
from app.repositories.vector_knowledge_repo import VectorKnowledgeRepo
from app.repositories.question_favorite_repo import QuestionFavoriteRepo
from app.repositories.knowledge_repo import KnowledgeRepo
from app.core.knowledge_text import term_coverage
from app.database import async_session
from app.llm.question_focus import is_single_question


logger = logging.getLogger(__name__)
_CJK_PATTERN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")


async def _favorite_question_ids(user_id: str) -> list[str]:
    async with async_session() as db:
        return await QuestionFavoriteRepo.ids(db, user_id)


def _normalize_question(value: str) -> str:
    return ''.join(c for c in unicodedata.normalize('NFKC', str(value)).casefold()
                   if c.isalnum())


def _is_excluded(candidate: str, excluded_questions: list[str]) -> bool:
    normalized = _normalize_question(candidate.split("\n", 1)[0])
    return any(
        normalized == _normalize_question(question)
        or SequenceMatcher(None, normalized, _normalize_question(question)).ratio() >= .92
        for question in excluded_questions
        if question
    )


def _assign_runtime_ids(questions: list[dict]) -> list[dict]:
    for index, question in enumerate(questions, start=1):
        question["question_id"] = str(uuid.uuid4())
        question["question_number"] = index
    return questions


def _question_from_candidate(candidate: dict) -> dict:
    """把最高分 Chroma 命中项转换为运行时题目，不再调用 LLM 二次选择。"""
    metadata = candidate.get("metadata") or {}
    document = str(candidate.get("document", ""))
    lines = [line.strip() for line in document.splitlines() if line.strip()]
    question = str(metadata.get("question") or (lines[0] if lines else "")).strip()

    expected_points: list[str] = []
    for line in lines[1:]:
        if line.startswith("考察点:") or line.startswith("考察点："):
            value = re.sub(r"^考察点[:：]\s*", "", line)
            expected_points = [
                point.strip()
                for point in re.split(r"[,，;；]", value)
                if point.strip()
            ]
            break

    return {
        "question": question,
        "category": metadata.get("category") or "general",
        "difficulty": metadata.get("difficulty") or "medium",
        "topic": metadata.get("topic") or "",
        "expected_points": expected_points,
    }


async def generate_questions(
    interview_type: str,
    target_position: str,
    difficulty: str = "medium",
    question_count: int = 5,
    skills: list[str] | None = None,
    question_mode: str = "review",
    question_index: int = 0,
    exclude_questions: list[str] | None = None,
    user_id: str | None = None,
    avoid_focus: dict | None = None,
) -> list[dict]:
    """复习模式只检索当前用户的收藏；没有合适收藏时通过模型出题。"""
    if interview_type not in INTERVIEW_TYPES:
        raise ValueError("仅支持 HR、技术和混合面试")
    skills = skills or []
    exclude_questions = exclude_questions or []
    generation_type = interview_type
    if interview_type == "mixed" and question_count == 1:
        generation_type = MIXED_INTERVIEW_TYPES[question_index % len(MIXED_INTERVIEW_TYPES)]

    selected = []
    favorite_ids = []
    if question_mode == 'review' and user_id:
        try:
            favorite_ids = await _favorite_question_ids(user_id)
        except Exception:
            logger.warning('Personal question collection unavailable; generating a new question')
    if question_mode == "review" and favorite_ids:
        query = " ".join([
            target_position,
            generation_type,
            difficulty,
            "interview questions",
            " ".join(skills),
        ]).strip()
        try:
            if get_settings().INTERVIEW_VECTOR_SEARCH_ENABLED:
                candidates = await VectorKnowledgeRepo.search_questions(
                    query,
                    top_k=max(question_count * 3, question_count),
                    category=TYPE_TO_CATEGORY.get(generation_type),
                    difficulty=difficulty,
                    question_ids=favorite_ids,
                )
            else:
                # The small-program image reuses owned SQL favorites without
                # loading Chroma/BGE. Unrelated favorites still fall back to LLM.
                async with async_session() as db:
                    rows = await KnowledgeRepo.get_questions_by_ids(db, favorite_ids)
                candidates = []
                for row in rows:
                    if row.difficulty != difficulty:
                        continue
                    if generation_type != 'mixed' and row.category != TYPE_TO_CATEGORY[generation_type]:
                        continue
                    score = term_coverage(target_position, f'{row.question} {row.topic or ""}')
                    candidates.append({'id': row.id, 'score': score, 'document': row.question,
                        'metadata': {'question': row.question, 'category': row.category,
                                     'difficulty': row.difficulty, 'topic': row.topic or ''}})
                candidates.sort(key=lambda item: (-item['score'], item['id']))
            candidates = [
                candidate
                for candidate in candidates
                if float(candidate.get("score", 0))
                >= get_settings().INTERVIEW_RAG_MIN_SCORE
                and candidate.get('id') in favorite_ids
                and is_single_question((candidate.get('metadata') or {}).get('question') or candidate.get('document', '').split('\n', 1)[0])
                and (candidate.get("metadata") or {}).get("category") in (
                    QUESTION_CATEGORIES if generation_type == "mixed"
                    else (TYPE_TO_CATEGORY[generation_type],)
                )
                and _CJK_PATTERN.search(
                    str((candidate.get("metadata") or {}).get("question") or candidate.get("document", ""))
                )
                and not _is_excluded(
                    (candidate.get('metadata') or {}).get('question') or candidate.get("document", ""), exclude_questions
                )
            ]
        except Exception as exc:
            candidates = []
            logger.warning("Interview question cache search failed: %s", exc)

        if candidates and avoid_focus:
            # 优先取已知的其他主题；没有主题标签时无法确认是否换了考点，走模型生成。
            previous_topic = _normalize_question(avoid_focus.get('topic') or '')
            candidates = [candidate for candidate in candidates
                          if previous_topic
                          and (candidate.get('metadata') or {}).get('topic')
                          and _normalize_question(candidate['metadata']['topic']) != previous_topic]

        if candidates:
            # Chroma 已按语义相似度降序返回；命中阈值后直接采用 Top-N，
            # 避免再调用一次 LLM 做候选选择。旧英文题会被过滤并走中文生成兜底。
            selected = [
                _question_from_candidate(candidate)
                for candidate in candidates[:question_count]
            ]

    selected = selected[:question_count]
    missing = question_count - len(selected)
    if missing:
        for attempt in range(3):
            generated = await generate_questions_by_llm(
                generation_type, target_position, skills, missing,
                difficulty=difficulty,
                exclude_questions=exclude_questions + [item.get('question', '') for item in selected],
                avoid_focus=avoid_focus,
            )
            for item in generated:
                if not _is_excluded(item.get('question', ''), exclude_questions + [q['question'] for q in selected]):
                    selected.append(item)
            missing = question_count - len(selected)
            if missing <= 0:
                break
        if missing > 0:
            raise ValueError('生成的题目与已问题目重复，请重试生成新题')

    if not selected:
        raise ValueError("大模型未能生成可用的面试题")
    questions = selected[:question_count]
    for question in questions:
        # The graph's adaptive decision is authoritative, even if an older RAG
        # item or an LLM response contains a different difficulty label.
        question["difficulty"] = difficulty
    return _assign_runtime_ids(questions)
