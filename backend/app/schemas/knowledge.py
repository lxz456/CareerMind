# CareerMind AI Knowledge Schemas
from pydantic import BaseModel, Field, field_validator, model_validator
from typing import Optional, List, Union, Literal
from datetime import datetime
from app.core.interview_types import QUESTION_CATEGORIES


# ---- 面试题 ----
class QuestionItem(BaseModel):
    id: str
    question: str
    category: Optional[str] = None
    difficulty: Optional[str] = None
    topic: Optional[str] = None
    expected_points: List[str] = Field(default_factory=list)
    score: Optional[float] = None       # Raw reranker score; not a calibrated probability. None for keyword/fallback.
    created_at: Optional[datetime] = None
    is_favorited: bool = False


# ---- 学习资源 ----
class ResourceItem(BaseModel):
    id: str
    name: str
    type: Optional[str] = None
    url: Optional[str] = None
    topic: Optional[str] = None
    description: Optional[str] = None
    score: Optional[float] = None
    created_at: Optional[datetime] = None


class KnowledgeSearchRequest(BaseModel):
    type: Literal["interview", "resource"] = Field(..., description="interview | resource")
    query: str = Field(..., min_length=1, description="查询问题")
    category: Optional[str] = Field(None, description="面试题分类 / 资源类型过滤")
    difficulty: Optional[Literal["easy", "medium", "hard"]] = Field(None, description="难度过滤（仅面试题）")
    limit: int = Field(default=10, ge=1, le=20)

    model_config = {"extra": "forbid"}

    @model_validator(mode="after")
    def validate_interview_category(self):
        if self.type == "interview" and self.category is not None and self.category not in QUESTION_CATEGORIES:
            raise ValueError("面试题分类仅支持行为题和技术题")
        return self

    @field_validator("query")
    @classmethod
    def validate_query(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("查询内容不能为空")
        return value


class KnowledgeSearchResponse(BaseModel):
    type: str
    results: List[Union[QuestionItem, ResourceItem]] = Field(default_factory=list)


class FavoriteStateResponse(BaseModel):
    question_id: str
    knowledge_id: str
    is_favorited: bool


class FavoriteQuestionListResponse(BaseModel):
    questions: List[QuestionItem] = Field(default_factory=list)
    total: int = 0


class FavoriteQuestionDetail(QuestionItem):
    reference_answer: Optional[str] = None
    answer_source: Optional[Literal['interview', 'generated']] = None
