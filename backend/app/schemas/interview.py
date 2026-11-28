# CareerMind AI Interview Schemas
from pydantic import BaseModel, Field, field_validator, model_validator
import re
from typing import Optional, List, Literal
from datetime import datetime
from app.core.interview_types import InterviewType
from app.core.interview_scoring import interview_score

class InterviewStartRequest(BaseModel):
    interview_type: InterviewType
    job_title: str = Field(..., min_length=1, max_length=100)
    question_mode: Literal["review", "advanced"] = "review"
    difficulty_mode: Literal["fixed", "adaptive"] = "adaptive"
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    question_count: int = Field(default=5, ge=1, le=20)

    @field_validator("job_title")
    @classmethod
    def validate_job_title(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("目标岗位不能为空")
        return value

class InterviewAnswerRequest(BaseModel):
    answer: str = Field(..., min_length=1, description="Candidate's answer")
    question_id: Optional[str] = Field(default=None, min_length=1, max_length=100)

    @field_validator("answer")
    @classmethod
    def validate_answer(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("回答不能为空")
        return value

class InterviewQuestion(BaseModel):
    question_id: str
    question_number: int
    question: str
    category: Optional[str] = None  # behavioral | technical
    difficulty: Optional[str] = None
    is_follow_up: bool = False
    parent_question_id: Optional[str] = None
    knowledge_id: Optional[str] = None
    is_favorited: bool = False

class InterviewFeedback(BaseModel):
    question_id: Optional[str] = None
    question_number: Optional[int] = None
    is_follow_up: bool = False
    parent_question_id: Optional[str] = None
    difficulty: Optional[str] = None
    category: Optional[str] = None
    topic: str = ""
    expected_points: List[str] = Field(default_factory=list)
    knowledge_id: Optional[str] = None
    is_favorited: bool = False
    question: str = ""
    answer: str = ""
    score: int = Field(ge=1, le=10)
    strengths: List[str] = Field(default_factory=list)
    improvements: List[str] = Field(default_factory=list)
    model_answer: Optional[str] = None
    comments: str = ""

    @field_validator('score', mode='before')
    @classmethod
    def normalize_score(cls, value):
        return interview_score(value)

class InterviewResult(BaseModel):
    total_score: int = Field(default=1, ge=1, le=10)
    feedbacks: List[InterviewFeedback] = Field(default_factory=list)
    overall_assessment: str = ""
    strengths: List[str] = Field(default_factory=list)
    areas_to_improve: List[str] = Field(default_factory=list)
    tips: List[str] = Field(default_factory=list)

    @field_validator('total_score', mode='before')
    @classmethod
    def normalize_score(cls, value):
        return interview_score(value)

    @model_validator(mode='after')
    def normalize_assessment(self):
        self.overall_assessment = re.sub(r'\d+(?:\.\d+)?\s*/\s*10', f'{self.total_score}/10', self.overall_assessment)
        return self

class InterviewSessionResponse(BaseModel):
    session_id: str
    interview_type: str
    difficulty_mode: Literal["fixed", "adaptive"] = "adaptive"
    initial_difficulty: Literal["easy", "medium", "hard"] = "medium"
    status: str  # in_progress / completed
    current_question: Optional[InterviewQuestion] = None
    current_question_index: int = 0
    total_questions: int = 0
    result: Optional[InterviewResult] = None
    last_feedback: Optional[InterviewFeedback] = None
    answered_count: int = 0
    created_at: Optional[datetime] = None


class InterviewSessionListItem(BaseModel):
    """GET /sessions 返回的列表单项"""
    session_id: str
    title: str
    type: str
    difficulty_mode: Literal["fixed", "adaptive"] = "adaptive"
    initial_difficulty: Literal["easy", "medium", "hard"] = "medium"
    status: str = "unavailable"
    created_at: Optional[str] = None


class InterviewSessionListResponse(BaseModel):
    """GET /sessions 返回体"""
    sessions: List[InterviewSessionListItem] = Field(default_factory=list)
    total: int = 0
